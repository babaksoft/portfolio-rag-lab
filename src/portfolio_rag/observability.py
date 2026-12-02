"""Safe structured logging shared by process adapters."""

import json
import logging
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from typing import Any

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
    }
)
_correlation_id: ContextVar[str] = ContextVar("correlation_id", default="unknown")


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
