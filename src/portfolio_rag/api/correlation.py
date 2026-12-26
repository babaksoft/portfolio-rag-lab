"""Correlation identifier handling for the HTTP boundary."""

import logging
from collections.abc import Awaitable, Callable
from time import perf_counter
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from opentelemetry.trace import SpanKind, Tracer

from portfolio_rag import (
    bind_correlation_id,
    current_correlation_id,
    record_span_outcome,
    request_span,
    reset_correlation_id,
)
from portfolio_rag.api.metrics import MessageMetrics
from portfolio_rag.domain import IdentityStoreUnavailableError

CORRELATION_HEADER = "X-Correlation-ID"
MAX_CORRELATION_ID_LENGTH = 64
_NextHandler = Callable[[Request], Awaitable[Response]]
logger = logging.getLogger(__name__)


def get_correlation_id() -> str:
    """Return the correlation identifier for the active request context.

    Returns:
        The active identifier, or "unknown" outside a bound context.
    """
    return current_correlation_id()


async def propagate_correlation_id(
    request: Request, call_next: _NextHandler
) -> Response:
    """Make one safe correlation identifier available across the request path.

    Args:
        request:
            Incoming HTTP request.
        call_next:
            Downstream handler to call with the correlation context bound.

    Returns:
        The downstream response or a generic server error, with the correlation header.
    """
    correlation_id = _resolve_correlation_id(request)
    token = bind_correlation_id(correlation_id)
    started_at = perf_counter()

    is_message = request.method == "POST" and request.scope["path"] == "/v1/messages"
    tracer: Tracer | None = request.app.state.tracer if is_message else None
    trace_id = None

    try:
        with request_span(
            "POST /v1/messages",
            tracer,
            SpanKind.SERVER,
            correlation_id,
            traceparent=request.headers.get("traceparent")
            if tracer is not None
            else None,
        ) as span:
            span_context = span.get_span_context()
            if span_context.is_valid:
                trace_id = f"{span_context.trace_id:032x}"
            request.state.trace_id = trace_id
            response = await _dispatch(request, call_next, correlation_id)
            elapsed = perf_counter() - started_at
            outcome = "success" if response.status_code < 400 else "failure"
            error_code: str | None = getattr(request.state, "message_error_code", None)
            span.set_attribute("http.response.status_code", response.status_code)
            record_span_outcome(span, outcome, error_code=error_code)
    finally:
        reset_correlation_id(token)

    metrics: MessageMetrics | None = request.app.state.message_metrics
    if is_message and metrics is not None:
        metrics.observe_request(response.status_code, elapsed)
        if error_code == "provider_timeout":
            metrics.observe_provider_timeout()

    response.headers[CORRELATION_HEADER] = correlation_id
    path = _route_path(request)
    if (
        path in {"/health/live", "/health/ready", "/metrics"}
        and 200 <= response.status_code < 300
    ):
        return response

    logger.info(
        "request_completed",
        extra={
            "event": "request_completed",
            "correlation_id": correlation_id,
            "http_method": request.method,
            "http_path": path,
            "http_status": response.status_code,
            "duration_ms": round(elapsed * 1000, 2),
            "outcome": outcome,
            "trace_id": trace_id,
        },
    )
    return response


async def _dispatch(
    request: Request, call_next: _NextHandler, correlation_id: str
) -> Response:
    """Dispatch a request and translate unexpected failures without exposing details.

    Args:
        request:
            Incoming HTTP request.
        call_next:
            Downstream handler to call.
        correlation_id:
            Identifier to return with an error response.

    Returns:
        Downstream response or the generic HTTP 500 response.
    """
    try:
        return await call_next(request)
    except Exception as error:
        code = (
            "identity_store_unavailable"
            if isinstance(error, IdentityStoreUnavailableError)
            else "internal_error"
        )
        request.state.message_error_code = code
        logger.error(
            "request_failed",
            extra={
                "event": "request_failed",
                "correlation_id": correlation_id,
                "error_code": code,
                "outcome": "failure",
            },
        )
        return JSONResponse(
            status_code=500,
            content={
                "code": "internal_error",
                "message": "The request could not be completed.",
                "correlation_id": correlation_id,
            },
        )


def _resolve_correlation_id(request: Request) -> str:
    """Return a bounded incoming correlation identifier or create one.

    Args:
        request:
            Request whose correlation header is inspected.

    Returns:
        The validated header value or a newly generated UUID string.
    """
    candidate = request.headers.get(CORRELATION_HEADER, "").strip()
    if (
        candidate
        and len(candidate) <= MAX_CORRELATION_ID_LENGTH
        and candidate.isascii()
        and all(character.isalnum() or character in "._:-" for character in candidate)
    ):
        return candidate

    return str(uuid4())


def _route_path(request: Request) -> str:
    """Return the trusted route template without logging attacker-chosen paths.

    Args:
        request:
            Request after route matching has been attempted.

    Returns:
        The registered route template, or "unmatched" when none is available.
    """
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return path if isinstance(path, str) else "unmatched"
