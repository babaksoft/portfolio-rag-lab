# Portfolio Retrieval Lab Phoenix Traces and Service Metrics

## Implemented

### Request tracing
Streamlit and FastAPI optionally export OpenTelemetry spans over OTLP/HTTP to Phoenix. A standard UI request shares a correlation ID across the UI client and API spans, linking retrieval and generation in one trace. The API’s `request_completed` log includes the `trace_id` used to find that trace in Phoenix’s `default` project. Spans record operation names, timings, outcomes, bounded error categories, model identifiers, and generation token counts when available.

### Metrics and timeout check
Prometheus scrapes the API’s message request counter (labeled by HTTP status class), request latency metrics, and provider timeout counter. Grafana displays request rate, HTTP error share, p50 and p95 latency, and provider timeouts. A local smoke check with synthetic provider responses produced a cited HTTP 200 and a forced generation timeout returning HTTP 504. Each request produced a five-span trace that matched its API log by trace and correlation ID. In Compose, Prometheus recorded one 2xx, one 5xx, two latency samples, and one provider timeout. Stopping Phoenix did not interrupt serving or metrics collection.

### Telemetry exclusions
Telemetry excludes user prompts, generated answers, retrieved excerpts, identity attributes, credentials, and raw provider exception text.

## Planned

Repeat a controlled provider or index failure with an authenticated reviewer in the next live deployment to verify a safe UI error, a matching trace and request log, and the expected metrics. Validate Grafana alert thresholds and notifications during the pilot.

## Source files

- `README.md`
- `docs/adr/0006-instrument-rag-and-monitor-application-health.md`
- `docs/stages/02-phase-1-deterministic-baseline-rag/IMPLEMENTATION.md`
