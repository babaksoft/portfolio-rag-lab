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
