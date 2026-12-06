"""Typed task-oriented HTTP client owned by the Streamlit adapter."""

import logging
from time import perf_counter
from typing import Literal, Self
from uuid import uuid4

import httpx
from opentelemetry.trace import Span, SpanKind, Tracer
from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    model_validator,
)

from portfolio_rag import inject_traceparent, record_span_outcome, request_span
from portfolio_rag.ui.settings import UiSettings

CORRELATION_HEADER = "X-Correlation-ID"
logger = logging.getLogger(__name__)


class _MessagePayload(BaseModel):
    """Serialized backend request payload.

    Attributes:
        message:
            User message serialized into the backend request body.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    message: str = Field(description="User message sent to the backend.")


class Citation(BaseModel):
    """Backend citation resolved to a fetched Markdown excerpt.

    Attributes:
        chunk_id:
            Request-local citation number used in the displayed answer.
        source_id:
            Stable identifier for the indexed source document.
        corpus_version:
            Indexed manifest hash.
        start_line:
            First cited line in the artifact Markdown, one-based.
        end_line:
            Last cited line in the artifact Markdown, inclusive.
        text:
            Exact retrieved excerpt.
        origin_url:
            Commit-pinned URL for upstream provenance.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    chunk_id: int = Field(ge=1, description="Request-local citation number.")
    source_id: str = Field(description="Stable identifier for the indexed document.")
    corpus_version: str = Field(description="Hash of the indexed corpus manifest.")
    start_line: int = Field(ge=1, description="One-based first Markdown line.")
    end_line: int = Field(ge=1, description="Inclusive last Markdown line.")
    text: str = Field(min_length=1, description="Exact retrieved excerpt.")
    origin_url: AnyHttpUrl = Field(description="Commit-pinned upstream provenance URL.")


class MessageResult(BaseModel):
    """Validated message result exposed to Streamlit rendering code.

    Attributes:
        status:
            Whether the assistant answered or abstained.
        answer:
            User-visible answer or abstention returned by the backend.
        citations:
            Resolved excerpts referenced by the answer.
        correlation_id:
            Opaque identifier tracing the request across processes.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["answered", "abstained"] = Field(description="Message outcome.")
    answer: str = Field(min_length=1, description="User-visible response text.")
    citations: tuple[Citation, ...] = Field(description="Resolved evidence citations.")
    correlation_id: str = Field(
        min_length=1,
        max_length=64,
        description="Opaque identifier tracing the request across processes.",
    )

    @model_validator(mode="after")
    def validate_citations(self) -> Self:
        """Check that the citation list agrees with the answer status.

        Returns:
            Validated response for rendering.

        Raises:
            ValueError:
                The response is answered without citations or abstained with citations.
        """
        if bool(self.citations) != (self.status == "answered"):
            raise ValueError("Answer status and citations disagree")
        return self


class ApiClientError(Exception):
    """Bounded backend failure safe to present in the UI.

    Attributes:
        code:
            Stable error category used to classify a backend failure.
        user_message:
            Safe text available for display in the UI.
        correlation_id:
            Client correlation ID for looking up the failed request.
    """

    def __init__(self, code: str, user_message: str, correlation_id: str) -> None:
        """Initialize an error category and its safe presentation text.

        Args:
            code:
                Stable error category for callers to inspect.
            user_message:
                Safe text for display and for the exception message.
            correlation_id:
                Client correlation ID sent to the backend.
        """
        super().__init__(user_message)
        self.code: str = code
        self.user_message: str = user_message
        self.correlation_id: str = correlation_id


class PortfolioApiClient:
    """Call typed Portfolio Retrieval Lab backend operations."""

    def __init__(
        self,
        settings: UiSettings,
        transport: httpx.BaseTransport | None = None,
        *,
        tracer: Tracer | None = None,
    ) -> None:
        """Initialize the client from process settings and an optional transport.

        Args:
            settings:
                UI configuration providing the backend URL and request timeout.
            transport:
                Optional HTTP transport override, primarily for in-process tests.
            tracer:
                Process tracer used for the backend call, if configured.
        """
        self._base_url: str = str(settings.api_base_url).rstrip("/")
        self._timeout_seconds: float = settings.api_timeout_seconds
        self._transport: httpx.BaseTransport | None = transport
        self._tracer: Tracer | None = tracer

    def answer_message(
        self,
        message: str,
        correlation_id: str | None = None,
        *,
        identity_assertion: str | None = None,
        access_token: str | None = None,
    ) -> MessageResult:
        """Ask the backend to answer one message.

        Args:
            message:
                User message to send to the backend.
            correlation_id:
                Optional caller-provided trace identifier.
            identity_assertion:
                Signed ALB user claims from the Streamlit connection, if present.
            access_token:
                Cognito access token from the Streamlit connection, if present.

        Returns:
            Validated task-oriented response.

        Raises:
            ApiClientError:
                If the backend is unavailable or violates its contract.
        """
        request_correlation_id = correlation_id or str(uuid4())
        headers = {CORRELATION_HEADER: request_correlation_id}
        if identity_assertion is not None:
            headers["X-Amzn-Oidc-Data"] = identity_assertion
        if access_token is not None:
            headers["X-Amzn-Oidc-AccessToken"] = access_token

        with request_span(
            "submit message", self._tracer, SpanKind.CLIENT, request_correlation_id
        ) as span:
            try:
                result = self._send_message(
                    message,
                    request_correlation_id,
                    headers,
                    span,
                )
            except ApiClientError as error:
                record_span_outcome(span, "failure", error_code=error.code)
                raise
            record_span_outcome(span, "success")
            return result

    def _send_message(
        self,
        message: str,
        request_correlation_id: str,
        headers: dict[str, str],
        span: Span,
    ) -> MessageResult:
        """Submit a message and validate the response before completing its span.

        Args:
            message:
                Text to submit to the API.
            request_correlation_id:
                Request identifier shared with the API.
            headers:
                Request metadata and any credentials from the authenticated edge.
            span:
                Span describing the send and response validation.

        Returns:
            Validated message result.

        Raises:
            ApiClientError:
                The backend request or response validation failed.
        """
        started_at = perf_counter()
        payload = _MessagePayload(message=message)
        inject_traceparent(headers)
        try:
            with httpx.Client(
                base_url=self._base_url,
                timeout=self._timeout_seconds,
                transport=self._transport,
                follow_redirects=False,
                trust_env="X-Amzn-Oidc-Data" not in headers
                and "X-Amzn-Oidc-AccessToken" not in headers,
            ) as client:
                response = client.post(
                    "/v1/messages",
                    json=payload.model_dump(mode="json"),
                    headers=headers,
                )
                span.set_attribute("http.response.status_code", response.status_code)
                response.raise_for_status()
        except httpx.RequestError:
            status, body = None, None
        except httpx.HTTPStatusError as error:
            status, body = error.response.status_code, None
        else:
            status = response.status_code
            try:
                body = response.json()
            except ValueError:
                body = None
        try:
            result = _resolve_reply(status, body, request_correlation_id)
        except ApiClientError as error:
            if status not in {401, 403, 422}:
                _log_failure(request_correlation_id, error.code, started_at)
            raise

        if not span.is_recording():
            logger.info(
                "backend_request_completed",
                extra={
                    "event": "backend_request_completed",
                    "correlation_id": request_correlation_id,
                    "duration_ms": round((perf_counter() - started_at) * 1000, 2),
                    "http_status": status,
                    "outcome": "success",
                },
            )
        return result


def _resolve_reply(
    status: int | None, body: object, correlation_id: str
) -> MessageResult:
    """Interpret the API response and verify its request correlation.

    Args:
        status:
            HTTP status, or None when the transport failed.
        body:
            Parsed success response from the API.
        correlation_id:
            Identifier assigned by the UI before dispatch.

    Returns:
        Validated response matching the originating request.

    Raises:
        ApiClientError:
            The request failed or the response violated the API contract.
    """
    if status is not None and 200 <= status < 300:
        try:
            result = MessageResult.model_validate(body)
            if result.correlation_id == correlation_id:
                return result
        except ValidationError:
            pass
        raise ApiClientError(
            "invalid_backend_response",
            "The assistant returned an invalid response. Please try again.",
            correlation_id,
        )

    match status:
        case None:
            code = "backend_unavailable"
            message = "The assistant is temporarily unavailable. Please try again."
        case 401:
            code = "authentication_required"
            message = "We could not verify your session."
        case 403:
            code = "access_denied"
            message = "Access denied. Your account is not authorized as a reviewer."
        case _:
            code = "invalid_request" if 400 <= status < 500 else "backend_error"
            message = "The assistant could not process that request. Please try again."
    raise ApiClientError(code, message, correlation_id)


def _log_failure(correlation_id: str, error_code: str, started_at: float) -> None:
    """Log a safe, correlated backend failure without request or credentials.

    Args:
        correlation_id:
            Identifier linking the failure with the originating request.
        error_code:
            Stable category describing the backend failure.
        started_at:
            Start reading from perf_counter, in seconds.
    """
    logger.warning(
        "backend_request_failed",
        extra={
            "event": "backend_request_failed",
            "correlation_id": correlation_id,
            "duration_ms": round((perf_counter() - started_at) * 1000, 2),
            "error_code": error_code,
            "outcome": "failure",
        },
    )
