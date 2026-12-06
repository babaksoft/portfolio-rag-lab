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

Run the Slice 6 pilot with Phoenix, Prometheus, and Grafana on one private
Ubuntu EC2 host. Terraform reuses the Compose service definitions and Grafana
dashboard and puts telemetry on a separate encrypted EBS volume. ECS sends
traces through a private, ingest-only HTTP listener. Prometheus discovers
replacement ECS tasks through Cloud Map and scrapes the API over the VPC.
Operators reach the UIs using Session Manager. Keep seven days of traces and
metrics and use snapshots if telemetry must survive teardown. The pilot has
one telemetry host and CloudWatch/SNS still covers application infrastructure.
See the [pilot deployment and recovery steps](../../../terraform/README.md#observability-pilot).
The configuration awaits live verification. At idle with sample traces
loaded, the three local services used about 800 MiB of memory combined.

The Phoenix OTLP JSON API returned about 5.1–5.3 KB per five-span trace. At a
planning assumption of 1,000 requests per day, seven days is roughly 37 MB of
serialized trace data. This estimate uses the API representation and excludes
Phoenix database overhead. Prometheus scraped 26 application samples per
10-second interval. That is about 1.6 million samples per week for one target,
or roughly 3 MB of compacted samples before the WAL, indexes, and scrape metadata.
[Prometheus storage sizing](https://prometheus.io/docs/prometheus/latest/storage/)

Budget about **$32 per month** in `us-east-1` for one on-demand `t3.medium` at
$0.0418 per hour for 730 hours and 20 GB of gp3 at $0.08 per GB-month. This
estimate covers the host and data volume. The root volume, backups, logs, network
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

## Slice 6 — Live database and index preparation

- Published and verified the Phase 1 API and UI images for revision
  `e1d7da45d6e207fa7d84f978fbe972458fa91cf6`. The one-off migration reached
  `20261201_04` on private RDS while the ECS application stayed at zero tasks.
- Loaded the reviewed showcase corpus through the existing index CLI in a
  one-off private ECS task. The task used the Phase 1 API image as its base,
  packaged the reviewed corpus and evaluation cases, and received database
  credentials and the OpenAI API key through Secrets Manager references.
- Verified `chat-context-budget` at rank 1 and
  `characters-evolution-acceptance` at rank 2 against the candidate. Activated
  `1090195faf6915729f227b41ad09b76411a1417c369675b3ac4164524076a84e`
  and confirmed a default query selected it. The build used
  `openai/text-embedding-3-small` with 1,536 dimensions.
- Activated ECS with one healthy task running both verified image digests.
  The HTTPS entry point redirected an unauthenticated request to sign-in,
  and Prometheus discovered and successfully scraped one private API target.

### Reviewer smoke and session fix

- An authenticated reviewer received cited answers and confirmed abstentions
  for both unanswerable evaluation cases. Citations show complete retrieved
  sections. For Characters evolution, the indexed lines 8–12 include the
  evaluation's expected evidence at lines 9–11.
- CloudWatch recorded six message successes and four request rejections,
  including three `401 invalid_authentication` responses on December 5, 2026.
  Prometheus showed the same counts with the API target up. Phoenix matched a
  success log to five spans and a 401 log to two spans. The two traces had no
  standard request-content or identity attributes.
- Streamlit reused the credentials from its initial WebSocket request. The
  candidate fix sends each message through the application ALB to obtain fresh
  signed credentials. The API still verifies both credentials and reviewer
  membership. The 401s were logged under a general verification failure, so
  the production logs could not identify the expired credential directly.
- The previous ECS task definition uses the Phase 0 app. Migration
  `20261129_03` adds retrieval tables and `20261201_04` adds column comments.
  The Phase 0 runtime can still use the identity schema and serves its
  placeholder response. Its migration image knows revisions only through
  `20261122_02`, so reverting that far requires restoring the task definition
  directly with the newer schema in place. This compatibility check was static.
- After capturing the reviewer evidence, verified zero ECS tasks and stopped
  states for RDS and the observability instance.
- Resumed the reviewer pilot and deployed UI image
  `phase1-alb-session-366727039117cada079a` on ECS task definition
  `portfolio-rag-production:16`, using the existing API image. Both ALB targets
  were healthy, the API reported ready, and Prometheus scraped it successfully.
  The browser entry point redirected to sign-in and an unauthenticated message
  returned 401. Task definition
  `portfolio-rag-production:15` remains active for rollback.

### Open deployment issues

- **Reviewer session regression.** In revision `:16`, a signed-in reviewer
  received the session error on every question, including after signing out
  and back in. The failed requests did not appear in the API logs. Rolled back
  to `:15`, which restores the earlier behavior with the original session
  expiration problem. The replacement sends each question from the browser
  through the authenticated listener. Local Chromium verified four same-tab
  requests with changing HttpOnly cookies and recovery after a simulated 401.
  The full local quality suite passed all 95 tests. The replacement was built
  and published as `phase1-browser-session-d1199bb22840409bd3ba` and was never
  activated. On the next live deployment, verify real reviewer sign-in and
  successful questions in one tab across the old assertion lifetime.
  [GitHub issue #43](https://github.com/babaksoft/portfolio-rag-lab/issues/43)
- **Live safe-failure verification.** The previous live check correlated an
  authentication 401 with CloudWatch, Phoenix, and Prometheus. A controlled
  provider or index failure still needs an authenticated live check. Confirm
  a safe UI error, a matching trace and request log, and the expected metrics
  during the next live deployment.
  [GitHub issue #44](https://github.com/babaksoft/portfolio-rag-lab/issues/44)

### Cold teardown

- Scaled the reviewer service to zero on revision `:15` and applied the
  production destroy plan. Verified that the remote Terraform state remained
  readable with zero managed resources and that the shared public hosted zone
  remained available.
- Verified the final RDS snapshot `portfolio-rag-production-final-20261205200444`
  reached `available`. Archived all seven ECR images and recorded their
  published digests locally in `dist/production-teardown-20261206/` before
  removing both production ECR repositories.

### Temporary reviewer session recovery

- Restored Python message submission to the task-local API and removed the
  public ALB message rule. The API still verifies both credentials and reviewer
  membership for each question. On an authentication 401, Streamlit offers a
  full-page reload so the ALB can authenticate a new WebSocket handshake.
  The existing lifetimes still apply. The original 401s did not record which
  verification check failed. Live reviewer verification is pending.
