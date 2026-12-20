# Support Desk Phoenix Traces and Operational Metrics

## Implemented

### Phoenix tracing
Opt-in local OpenTelemetry tracing links the `POST /questions` span, the agent-run span, and the reference-lookup tool span in one trace. The request span shows endpoint timing and HTTP status; the agent and tool spans show where time was spent and use bounded failure categories. In the documented rejected-lookup test, the tool span recorded `lookup_failed` and the request returned HTTP 502. With inference disabled, only the API outcome is traced. The OpenAI Agents SDK trace exporter stays disabled; Phoenix export runs in a bounded background queue and can drop spans without blocking generation or saving.

### Prometheus and Grafana
Prometheus scrapes the API's unpublished metrics listener every five seconds over the trusted Compose network. It collects aggregate HTTP request counts and latency, lookup failures, and model usage. The nine-panel **Support Desk Operations** dashboard shows request activity and latency by route template and fixed HTTP outcome, reference-lookup failures, observed model calls and token usage, runs with unknown usage, and estimated token cost. Health probes are collected but excluded from the dashboard's request panels. Counters are per API process and reset on replacement; scrape outages can leave gaps even while the API continues serving.

Usage is counted only for validated runs with usage reported for every provider response. Failed, timed-out, or incomplete runs count as unknown; saved-draft reads and idempotent replays add HTTP activity but no model usage. Cost is estimated only for `gpt-5.4-mini-2026-03-17`, using the documented rates per million tokens: USD 0.75 for uncached input, USD 0.075 for cached input, and USD 4.50 for output, including reasoning tokens. Other models can report tokens and calls without a cost series. Provider billing is the source of truth for spending.

### Telemetry exclusions
Phoenix omits question and draft text, tool arguments and results, business identifiers such as operator and submission IDs, headers, and raw exceptions. Metrics omit support content, raw paths, identifiers, headers, and raw exceptions; requests rejected before dispatch to FastAPI are not measured. Local telemetry is separate from model inference and does not make inference local.

## Planned

Slice 1.10 schedules cloud tracing and live paid-model telemetry verification, following a deferred usage fix and decisions on cloud telemetry.

## Source files

- `README.md`
- `DESIGN.md`
- `docs/plans/stage-01-report.md`
