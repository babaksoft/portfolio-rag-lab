"""Prometheus measurements for the message-serving HTTP boundary."""

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)
from starlette.responses import Response


class MessageMetrics:
    """Collect per-process request activity by HTTP status class."""

    def __init__(self) -> None:
        """Create a registry isolated to one API application instance."""
        self._registry: CollectorRegistry = CollectorRegistry()
        self._requests: Counter = Counter(
            "portfolio_rag_message_requests_total",
            "Completed message requests by HTTP status class.",
            ("status_class",),
            registry=self._registry,
        )
        for status_class in ("2xx", "3xx", "4xx", "5xx"):
            self._requests.labels(status_class=status_class)
        self._latency: Histogram = Histogram(
            "portfolio_rag_message_request_duration_seconds",
            "End-to-end API message request duration in seconds.",
            buckets=(0.005, 0.025, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 15, 20, 25),
            registry=self._registry,
        )
        self._provider_timeouts: Counter = Counter(
            "portfolio_rag_provider_timeouts_total",
            "Message requests that failed with a provider timeout.",
            registry=self._registry,
        )

    def observe_request(self, status_code: int, duration_seconds: float) -> None:
        """Record one completed message request.

        Args:
            status_code:
                HTTP status code of the response.
            duration_seconds:
                Elapsed server time in seconds.
        """
        self._requests.labels(status_class=f"{status_code // 100}xx").inc()
        self._latency.observe(duration_seconds)

    def observe_provider_timeout(self) -> None:
        """Count a provider timeout that affected a message request."""
        self._provider_timeouts.inc()

    def scrape(self) -> Response:
        """Return the registry in Prometheus text format.

        Returns:
            HTTP response containing the current metrics snapshot.
        """
        return Response(
            generate_latest(self._registry),
            headers={"Content-Type": CONTENT_TYPE_LATEST},
        )
