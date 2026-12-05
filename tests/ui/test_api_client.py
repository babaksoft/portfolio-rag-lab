"""Test the UI's typed HTTP client and its user-facing error mapping."""

from unittest.mock import Mock

import httpx
import pytest

from portfolio_rag.ui import ApiClientError, PortfolioApiClient, UiSettings


def _fail_request(_request: httpx.Request) -> httpx.Response:
    """Simulate a transport failure with a private diagnostic.

    Args:
        _request:
            Outgoing request accepted by the mock transport and ignored.

    Raises:
        httpx.ConnectError:
            Always raised to simulate an unavailable backend.
    """
    raise httpx.ConnectError("private diagnostic detail")


def test_api_client_sends_and_returns_typed_message() -> None:
    """Verify the local client sends a correlated message and validates the reply."""
    handle_request = Mock(
        return_value=httpx.Response(
            200,
            json={
                "answer": "The evidence is insufficient.",
                "status": "abstained",
                "citations": [],
                "correlation_id": "ui-correlation",
            },
        )
    )
    client = PortfolioApiClient(
        UiSettings(),
        transport=httpx.MockTransport(handle_request),
    )

    result = client.answer_message(
        "Hello",
        correlation_id="ui-correlation",
    )

    assert handle_request.call_count == 1
    (request,) = handle_request.call_args.args
    assert str(request.url) == "http://127.0.0.1:8000/v1/messages"
    assert request.headers["X-Correlation-ID"] == "ui-correlation"
    assert "Cookie" not in request.headers
    assert "X-Amzn-Oidc-Data" not in request.headers
    assert "X-Amzn-Oidc-AccessToken" not in request.headers
    assert request.content == b'{"message":"Hello"}'
    assert result.answer == "The evidence is insufficient."
    assert result.status == "abstained"
    assert result.citations == ()
    assert result.correlation_id == "ui-correlation"


def test_api_client_rejects_a_reply_for_another_request() -> None:
    """Prevent a reply with a different correlation ID from reaching the UI."""
    handle_request = Mock(
        return_value=httpx.Response(
            200,
            json={
                "answer": "The evidence is insufficient.",
                "status": "abstained",
                "citations": [],
                "correlation_id": "different-request",
            },
        )
    )
    client = PortfolioApiClient(
        UiSettings(), transport=httpx.MockTransport(handle_request)
    )

    with pytest.raises(ApiClientError) as captured:
        client.answer_message("Hello", correlation_id="ui-correlation")

    assert captured.value.code == "invalid_backend_response"


def test_api_client_translates_unavailable_backend() -> None:
    """Verify that a connection failure yields a generic availability message."""
    client = PortfolioApiClient(
        UiSettings(), transport=httpx.MockTransport(_fail_request)
    )

    with pytest.raises(ApiClientError) as captured:
        client.answer_message("Hello")

    assert captured.value.code == "backend_unavailable"
    assert captured.value.user_message == (
        "The assistant is temporarily unavailable. Please try again."
    )
    assert "private diagnostic detail" not in captured.value.user_message
    assert captured.value.correlation_id


def test_api_client_rejects_invalid_backend_contract() -> None:
    """Verify that a success response missing required fields is rejected."""
    transport = httpx.MockTransport(
        Mock(return_value=httpx.Response(200, json={"answer": "untyped"}))
    )
    client = PortfolioApiClient(UiSettings(), transport=transport)

    with pytest.raises(ApiClientError) as captured:
        client.answer_message("Hello")

    assert captured.value.code == "invalid_backend_response"


@pytest.mark.parametrize(
    ("status", "code", "message"),
    [
        (401, "authentication_required", "could not verify your session"),
        (403, "access_denied", "not authorized as a reviewer"),
        (500, "backend_error", "Please try again"),
    ],
)
def test_api_client_distinguishes_authentication_and_backend_failures(
    status: int, code: str, message: str
) -> None:
    """Verify distinct user-facing errors for authentication, authorization, and server failures.

    Args:
        status:
            HTTP status supplied by the mock backend.
        code:
            Expected stable API client error code.
        message:
            Expected substring of the user-facing error message.
    """
    handle_request = Mock(return_value=httpx.Response(status))
    client = PortfolioApiClient(
        UiSettings(), transport=httpx.MockTransport(handle_request)
    )

    with pytest.raises(ApiClientError) as captured:
        client.answer_message("Hello")

    assert captured.value.code == code
    assert message in captured.value.user_message
