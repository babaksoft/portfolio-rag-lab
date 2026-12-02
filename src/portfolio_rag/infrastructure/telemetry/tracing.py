"""Configure background OpenTelemetry export for the application processes."""

from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from pydantic import AnyHttpUrl, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class TraceSettings(BaseSettings):
    """Configure the optional Phoenix trace exporter.

    Attributes:
        trace_endpoint:
            Full OTLP/HTTP trace ingestion URL. Omit to disable export.
    """

    model_config = SettingsConfigDict(
        env_prefix="PORTFOLIO_RAG_",
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
    )

    trace_endpoint: AnyHttpUrl | None = Field(
        default=None,
        description="Full OTLP/HTTP trace ingestion URL ending in /v1/traces.",
    )


def create_trace_provider(
    endpoint: str, service_name: str, *, shutdown_on_exit: bool = True
) -> TracerProvider:
    """Create a tracer provider with bounded, asynchronous OTLP delivery.

    Args:
        endpoint:
            Full OTLP/HTTP trace endpoint.
        service_name:
            Process name to attach to exported spans.
        shutdown_on_exit:
            Register SDK shutdown with the process exit hook if True.

    Returns:
        Process-owned provider. When exit shutdown is disabled, the caller owns it.
    """
    provider = TracerProvider(
        resource=Resource({"service.name": service_name}),
        shutdown_on_exit=shutdown_on_exit,
    )
    provider.add_span_processor(
        BatchSpanProcessor(
            OTLPSpanExporter(endpoint=endpoint, timeout=1),
            max_queue_size=512,
            max_export_batch_size=64,
            schedule_delay_millis=1000,
        )
    )
    return provider
