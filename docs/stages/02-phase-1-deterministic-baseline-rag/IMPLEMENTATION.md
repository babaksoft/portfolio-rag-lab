# Phase 1 — Implementation

## Slice 1 — Corpus and initial evaluation cases

- The [seed corpus](../../../data/portfolio/README.md) contains two verbatim
  donor ADRs from commit `da75642211959a54e6c26b6df71d459ae0f14f26`.
  Each source has an ID, a commit-pinned public origin, and a content hash.
- Adapted the donor's flat manifest layout and content verification. The
  evaluation dataset pins the manifest hash and cites Markdown line ranges
  within that version.
- Checked both answerable cases against the cited lines. Reviewed the retention
  question for abstention because neither selected source gives a retention
  period.
- The offline validator verified both documents and all three cases. Tests
  cover modified and extra files, mismatched versions, invalid citation ranges,
  and inconsistent answer or abstention expectations.

## Slice 2 — Offline corpus generation

- Added an offline LlamaIndex Workflows command for committed source selection,
  candidate generation, and separate reviewed promotion. It reuses the existing
  corpus and evaluation validators. The default selection reads all four units
  from the intended public Git revisions.
- Added the OpenAI Responses adapter with model-specific reasoning, input and
  output limits, and a durable local spend ledger. The seed-and-fake workflow
  and mocked provider tests exercise staging, rejected output, preservation of
  an approved release, and budget behavior across retries.
- The command loads its OpenAI key from the checkout's ignored `.env` or the
  process environment. Credential loading was verified with synthetic values.
- Compared Mini and Sol on the same pinned Characters files, then generated all
  four showcase units with `gpt-6.2-sol` at medium reasoning and reviewed them
  against their pinned sources.
- Promoted the [showcase release](../../../data/portfolio/releases/ec7474a512014c17d3e5a56b67573e64ba048e1788d2720169f0383313c0db8d)
  with its run record and 14 validated evaluation cases. Twelve answerable cases
  cover all four units, and two cases test abstention when the evidence does not
  establish a Boardlight refund window or a standalone Characters launch date.
  The release's `corpus/` directory is the input to Slice 3 ingestion.

## Slice 3 — Index the corpus and retrieve evidence

- Added a local [index command](../../../data/portfolio/README.md#build-verify-and-activate-a-retrieval-index)
  to build and query a candidate by ID, then activate it explicitly. PostgreSQL
  publishes each complete build in one transaction and keeps older builds
  available for rollback by ID.
- Used LlamaIndex Markdown heading sections and OpenAI
  `text-embedding-3-small` at 1,536 dimensions. Exact pgvector cosine search
  returns up to five results by default and records retrieval timing and
  outcome. Evidence carries the versioned artifact line range and the
  commit-pinned origin URL.
- Verified concurrent and repeated builds, ranked evidence, a failed database
  write, activation, and restoration against migrated local PostgreSQL using
  fake embeddings. A separate OpenAI smoke check against the approved showcase
  found the expected evidence at rank 1 for `chat-context-budget` and rank 2
  for `characters-evolution-acceptance`.

### Deferred review findings

- **Integration-test activation.** The retrieval test leaves its `test/seed`
  build active. The [local setup](../../../README.md#containerized-runtime) now
  directs both PostgreSQL integration tests to a dedicated migrated database
  via `PORTFOLIO_RAG_TEST_DATABASE_URL`. This keeps fixture activation out of
  the application database when using the documented setup.
- **Deferred: split oversized Markdown sections.** Each section and its parent
  heading path form one embedding input. A section over the model's limit can
  block the entire build. The largest input in the promoted corpus is 2,403
  UTF-8 bytes, below the 8,192-token limit even at one token per byte. Before
  indexing additional projects, split oversized sections by token count and
  preserve their citation line ranges.
- **Deferred: preserve evidence inside tilde fences.** The Markdown parser can
  mistake consecutive shell comments inside a tilde-fenced block for headings
  and silently drop a comment. The promoted corpus has no tilde fences. Before
  indexing additional projects, keep tilde-fenced content out of heading
  detection and verify that the comment lines remain citable.

## Slice 4 — Generate cited answers through the API and UI

- Connected authenticated messages to the active pgvector index and OpenAI
  Responses. The API resolves each proposed passage's citations against the
  excerpts sent to generation. Streamlit shows the cited Markdown and labels its
  commit-pinned origin as upstream provenance.
- Ran the reviewed-corpus smoke cases with `gpt-5.4-mini-2026-03-17` on an isolated
  local index. The Characters evolution answer cited evidence covering all
  three main steps and correctly described the atomic persistence step. It
  omitted the whole-proposal rejection and valid-empty-proposal outcomes from
  the required facts. The standalone Characters release-date case abstained
  with no citations.
- The API recorded 1,304 input and 411 output tokens for the answer and 1,090
  input and 43 output tokens for the abstention. The run made five OpenAI
  calls, including one batch to build the isolated index.

## Slice 5 — Verify request traces and service metrics

- Added optional OTLP/HTTP export from the UI and API to local Phoenix and a
  Compose profile for Phoenix, Prometheus, and Grafana. The API
  `request_completed` event carries the trace ID. The UI client and retrieval
  completion events remain available for runs with tracing disabled, including
  the retrieval CLI. See the [local setup and sample queries](../../../README.md#containerized-observability).
- The native smoke used a synthetic embedding and a cited answer, then forced a
  generation timeout. Phoenix received a five-span trace for each request.
  The traces matched the API's 200 and 504 log records by trace and correlation
  ID. Span attributes contain operation names, outcomes, bounded error
  categories, model identifiers, and generation token counts. Prometheus
  labels requests by HTTP status class.
- Repeated the success and controlled timeout in Compose with the cached
  images. Prometheus observed one 2xx, one 5xx, two latency samples, and one
  provider timeout. All four dashboard panels queried the provisioned
  datasource successfully. Exported spans and metrics excluded the synthetic
  prompts, answers, excerpts, credentials, and provider exception text.
- Stopped Phoenix and confirmed that the UI still received a cited answer,
  API readiness stayed healthy, and the message counter advanced. The exporter
  reported the delivery failure in the background. The smoke used synthetic
  provider responses throughout.

### Live hosting and retention

Start the Slice 6 pilot with Phoenix, Prometheus, and Grafana on one private
Linux EC2 host. Restrict collector ingress to the application, operator access
to the telemetry interfaces, and scraping to a private API endpoint. Use
seven days of retention for traces and metrics, and review disk use and
availability during the pilot. At idle with sample traces loaded, the three
local services used about 800 MiB of memory combined.

The Phoenix OTLP JSON API returned about 5.1–5.3 KB per five-span trace. At a
planning assumption of 1,000 requests per day, seven days is roughly 37 MB of
serialized trace data. This estimate uses the API representation and excludes
Phoenix database overhead. Prometheus scraped 26 application samples per
10-second interval. That is about 1.6 million samples per week for one target,
or roughly 3 MB of compacted samples before the WAL, indexes, and scrape metadata.
[Prometheus storage sizing](https://prometheus.io/docs/prometheus/latest/storage/)

Budget about **$32 per month** in `us-east-1` for one on-demand `t3.medium` at
$0.0418 per hour for 730 hours and 20 GB of gp3 at $0.08 per GB-month. This
estimate covers the host and provisioned volume. Access, backups, logs, network
traffic, and surplus CPU credits are separate charges. Recheck utilization and
pricing before enabling the pilot. [EC2 T3 pricing](https://aws.amazon.com/ec2/instance-types/t3/)
[EBS gp3 pricing](https://aws.amazon.com/ebs/pricing/)

### Initial alert plan

- Alert if the API scrape is unavailable for two minutes. This distinguishes
  missing telemetry from zero traffic.
- Alert on two or more provider timeouts in 15 minutes. A single controlled
  timeout contributed one counter increment and one HTTP 504.
- Alert on repeated HTTP 5xx responses. Start with at least two failures and a
  5xx share above 10% in 15 minutes, with at least ten requests in that window.
  Review these provisional thresholds during the pilot.
- Verify Grafana test and firing notifications when the pilot contact point is
  configured. The existing CloudWatch and SNS infrastructure alarms remain in
  service.
