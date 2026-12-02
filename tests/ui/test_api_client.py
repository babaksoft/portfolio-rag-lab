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
    """Verify the outbound payload and headers and the parsed answer fields."""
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
        UiSettings(), transport=httpx.MockTransport(handle_request)
    )

    result = client.answer_message(
        "Hello",
        correlation_id="ui-correlation",
        identity_assertion="edge-assertion",
        access_token="access-token",
    )

    assert handle_request.call_count == 1
    (request,) = handle_request.call_args.args
    assert request.headers["X-Correlation-ID"] == "ui-correlation"
    assert request.headers["X-Amzn-Oidc-Data"] == "edge-assertion"
    assert request.headers["X-Amzn-Oidc-AccessToken"] == "access-token"
    assert request.content == b'{"message":"Hello"}'
    assert result.answer == "The evidence is insufficient."
    assert result.status == "abstained"
    assert result.citations == ()
    assert result.correlation_id == "ui-correlation"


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
        (401, "authentication_required", "Please sign out, then sign in again"),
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
    client = PortfolioApiClient(
        UiSettings(),
        transport=httpx.MockTransport(Mock(return_value=httpx.Response(status))),
    )

    with pytest.raises(ApiClientError) as captured:
        client.answer_message("Hello")

    assert captured.value.code == code
    assert message in captured.value.user_message
