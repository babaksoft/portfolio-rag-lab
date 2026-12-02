"""Safe structured logging shared by process adapters."""

import json
import logging
from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from opentelemetry.context import Context
from opentelemetry.trace import INVALID_SPAN, Span, SpanKind, Status, StatusCode, Tracer
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

_STANDARD_RECORD_FIELDS = frozenset(logging.makeLogRecord({}).__dict__)
_SAFE_CONTEXT_FIELDS = frozenset(
    {
        "correlation_id",
        "duration_ms",
        "error_code",
        "event",
        "http_method",
        "http_path",
        "http_status",
        "input_tokens",
        "outcome",
        "output_tokens",
        "requested_model",
        "returned_model",
        "service",
        "trace_id",
    }
)
_correlation_id: ContextVar[str] = ContextVar("correlation_id", default="unknown")
_active_tracer: ContextVar[Tracer | None] = ContextVar("active_tracer", default=None)
_trace_context = TraceContextTextMapPropagator()


@contextmanager
def request_span(
    name: str,
    tracer: Tracer | None,
    kind: SpanKind,
    correlation_id: str,
    *,
    traceparent: str | None = None,
) -> Generator[Span]:
    """Start a boundary span and select its tracer for nested work.

    Args:
        name:
            Fixed name of the request operation.
        tracer:
            Process tracer, or None when tracing is disabled.
        kind:
            Whether the boundary sends or receives the request.
        correlation_id:
            Request identifier, exported only when it is a canonical UUID4.
        traceparent:
            Optional W3C parent header from the caller.

    Yields:
        The active span for the operation.
    """
    token = _active_tracer.set(tracer)
    try:
        if tracer is None:
            yield INVALID_SPAN
            return
        parent = _trace_context.extract(
            {"traceparent": traceparent or ""}, context=Context()
        )
        with operation_span(name, kind=kind, parent=parent) as span:
            try:
                identifier = UUID(correlation_id)
            except ValueError:
                pass
            else:
                if identifier.version == 4 and str(identifier) == correlation_id:
                    span.set_attribute("correlation_id", correlation_id)
            yield span
    finally:
        _active_tracer.reset(token)


@contextmanager
def operation_span(
    name: str,
    *,
    inference_kind: str | None = None,
    kind: SpanKind = SpanKind.INTERNAL,
    parent: Context | None = None,
) -> Generator[Span]:
    """Record an operation without exporting exception messages or stack traces.

    Args:
        name:
            Fixed name of the operation.
        inference_kind:
            Optional OpenInference span kind.
        kind:
            OpenTelemetry span kind.
        parent:
            Explicit parent context for a request boundary, if supplied.

    Yields:
        The active span, or a no-op span when tracing is disabled.
    """
    tracer = _active_tracer.get()
    if tracer is None:
        yield INVALID_SPAN
        return
    with tracer.start_as_current_span(
        name,
        context=parent,
        kind=kind,
        record_exception=False,
        set_status_on_exception=False,
    ) as span:
        if inference_kind is not None:
            span.set_attribute("openinference.span.kind", inference_kind)
        yield span


def inject_traceparent(headers: dict[str, str]) -> None:
    """Add the active span's W3C trace context to the backend request.

    Args:
        headers:
            Outbound request headers to update.
    """
    if _active_tracer.get() is not None:
        _trace_context.inject(headers)


def record_span_outcome(
    span: Span, outcome: str, *, error_code: str | None = None
) -> None:
    """Record an application-defined outcome and optional bounded failure category.

    Args:
        span:
            Span describing the operation.
        outcome:
            Fixed application outcome.
        error_code:
            Fixed error category, if one is available.
    """
    span.set_attribute("outcome", outcome)
    if error_code is not None:
        span.set_attribute("error.type", error_code)
    if outcome in {"failure", "timeout"}:
        span.set_status(Status(StatusCode.ERROR))


def bind_correlation_id(value: str) -> Token[str]:
    """Bind a correlation identifier to the current execution context.

    Args:
        value:
            Identifier to bind to subsequent work in the current context.

    Returns:
        A token that restores the previous value when reset in the same context.
    """
    return _correlation_id.set(value)


def current_correlation_id() -> str:
    """Return the correlation identifier bound to the current context.

    Returns:
        The bound identifier, or "unknown" if none has been set.
    """
    return _correlation_id.get()


def reset_correlation_id(token: Token[str]) -> None:
    """Restore the correlation context represented by a previous token.

    Args:
        token:
            Token returned when the identifier was bound in this context.
    """
    _correlation_id.reset(token)


class JsonLogFormatter(logging.Formatter):
    """Serialize a bounded set of operational fields as one JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        """Return a JSON log line without exception or request payload details.

        Args:
            record:
                Log record supplying metadata and allowed operational fields.

        Returns:
            One serialized JSON object with no trailing newline.
        """
        fields: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "event": getattr(record, "event", "unclassified_log"),
        }

        for name in _SAFE_CONTEXT_FIELDS:
            if name in _STANDARD_RECORD_FIELDS or name == "event":
                continue
            value = getattr(record, name, None)
            if value is not None:
                fields[name] = value

        return json.dumps(fields, separators=(",", ":"), sort_keys=True)


def configure_structured_logging(*, service: str, level: str = "INFO") -> None:
    """Configure the root logger for safe container-standard-output logs.

    Args:
        service:
            Stable process identity attached to every subsequently emitted record.
        level:
            Standard Python logging level name.
    """
    handler = logging.StreamHandler()
    handler.setFormatter(JsonLogFormatter())
    handler.addFilter(_ServiceFilter(service))

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(level)


class _ServiceFilter(logging.Filter):
    """Attach the configured process identity to every root-handler record."""

    def __init__(self, service: str) -> None:
        """Initialize the filter with a process identity.

        Args:
            service:
                Stable service name to attach to each record.
        """
        super().__init__()
        self._service = service

    def filter(self, record: logging.LogRecord) -> bool:
        """Attach the service and supply a missing correlation ID.

        Args:
            record:
                Log record to enrich with the service and available context.

        Returns:
            True to allow the enriched record to be emitted.
        """
        record.service = self._service
        if not hasattr(record, "correlation_id"):
            correlation_id = current_correlation_id()
            if correlation_id != "unknown":
                record.correlation_id = correlation_id
        return True
