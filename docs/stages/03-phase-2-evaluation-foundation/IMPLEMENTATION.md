# Phase 2 — Implementation

## Slice 1 — Review and pin the benchmark

- Pinned the [showcase evaluation dataset](../../../data/portfolio/releases/ec7474a512014c17d3e5a56b67573e64ba048e1788d2720169f0383313c0db8d/evaluation.json)
  for corpus `ec7474a512014c17d3e5a56b67573e64ba048e1788d2720169f0383313c0db8d`.
  The SHA-256 digest of the `evaluation.json` file bytes is
  `dff5c2260ce3ba14b2ee246f50dca14bc4e6bc7b2b1bd4c2254037a99227191b`.
- Reviewed 12 answer cases, including all 42 required facts and 15 expected
  evidence ranges, and two abstention cases against the four corpus documents.
  The existing dataset was suitable as written. Interpret the Lab cases as
  questions about the pinned snapshot, where the endpoint still uses a
  placeholder and deterministic retrieval is planned.
- The offline validator accepted all four sources and 14 cases. Both
  chunk-coverage checks passed, including the showcase release.

| Case | Expected outcome | Evidence review |
| --- | --- | --- |
| `lab-message-placeholder` | Answer | `portfolio-rag-lab-overview` line 5 supports the typed client, API validation and delegation, and the placeholder response with a correlation ID. |
| `lab-offline-validator` | Answer | `portfolio-rag-lab-overview` line 7 describes integrity, version, and citation checks and explains why factual support is reviewed separately. |
| `lab-planned-retrieval-and-evidence` | Answer | `portfolio-rag-lab-overview` line 11 orders deterministic retrieval before agentic evaluation and restricts factual evidence to the current turn. |
| `support-desk-draft-and-account-scope` | Answer | `support-desk-overview` lines 5 and 11 distinguish product guidance and its possible results from individual account verification and planned case workflows. |
| `support-desk-reference-guardrails` | Answer | `support-desk-overview` line 7 covers the read-only tool, four sources, lookup limits, draft rejection rules, and the scope of citation provenance. |
| `support-desk-refund-smoke-test` | Answer | `support-desk-overview` line 7 records the board-capacity result and the refund evidence gap after inspecting plan and upgrade documents. |
| `chat-context-budget` | Answer | `chat-buddy-chat` line 6 covers the output reserve, mandatory context, order and skipping of optional items, and handling of incomplete output and mandatory overflow. |
| `chat-summary-and-memory` | Answer | `chat-buddy-chat` lines 9 and 12 cover the summary checkpoint, memory extraction and eligibility, and isolation from Characters. |
| `chat-memory-lifecycle` | Answer | `chat-buddy-chat` line 12 covers source deletion, reversible exclusion and reactivation, and permanent purge of revisions and provenance. |
| `characters-continuity-modes` | Answer | `chat-buddy-characters` line 6 covers Ongoing summaries, Storyline forks, and Timeline day boundaries, history, and carryover. |
| `characters-evolution-acceptance` | Answer | `chat-buddy-characters` lines 9–11 cover selected-turn verification, idempotent reservation, bounded proposals, whole-proposal validation, and atomic persistence. |
| `characters-evolution-replay-and-correction` | Answer | `chat-buddy-characters` lines 12 and 17 cover evidence-dependent replay, branch switching, inspection, and corrections that preserve the original event and transcript. |
| `boardlight-refund-window` | Abstain | `support-desk-overview` line 7 reports insufficient evidence from the plan and upgrade documents. The corpus gives no refund window. |
| `characters-standalone-release-date` | Abstain | `chat-buddy-chat` line 16 records the standalone plan. The corpus gives no launch date. |

## Slice 2 — Capture evidence and usage from the answer path

- The normal answer service accepts an optional per-call capture callback. It
  receives the selected index, ranked hits, submitted excerpts in citation ID
  order, final answer and citations, or the safe execution error. It also
  receives retrieval, generation step, and whole-execution elapsed times. The
  capture stays in memory and the message API keeps its existing response shape.
- Generation records the requested and returned model and provider-reported
  token counts when available. The query embedding adapter returns only the
  vector, so its token count is unavailable. The capture distinguishes skipped
  calls, no retrieval hits, no excerpt fitting the budget, and model abstention.

## Slice 3 — Run cases and save reproducible artifacts

- Added the [local benchmark command](../../../data/portfolio/README.md#run-the-evaluation-benchmark).
  It validates the dataset and selected index against the same corpus and uses
  that index for every case. The run directory contains the exact dataset bytes,
  a versioned manifest, and ordered case captures.
- The query adapter uses the OpenAI SDK response to retain reported input tokens.
  The runner applies dated, operator-supplied rates to query embedding and
  generation usage. Skipped calls have zero cost. Missing usage leaves the
  affected component and case total unknown.
- Verified the saved artifacts with a credential-free three-case fixture.
  It checks preflight rejection of a mismatched corpus, continuation after a
  provider failure, a cited answer, an abstention, and cost arithmetic.
  The full quality suite passed with 109 tests against a disposable migrated
  pgvector database.

## Slice 4 — Score retrieval, citations, and outcomes

- Added the [offline scoring command](../../../data/portfolio/README.md#score-a-saved-benchmark-run).
  It validates the saved run and writes versioned `scores.json` with input
  digests, per-case recall, citation and outcome checks, and aggregate
  denominators.
- Verified full-range recall across overlapping chunks, rejection of a
  citation to a retrieved excerpt outside the sent context, a correct
  abstention, and an execution error. The fixture also verifies repeatable
  scores and rejection of mismatched dataset bytes and case order.
- Ran the scoring command on the saved fixture. The full quality suite passed
  with 109 tests against a disposable migrated pgvector database.

## Slice 5 — Add offline Ragas Faithfulness

- Added the [saved-run Faithfulness command](../../../data/portfolio/README.md#judge-faithfulness-on-a-saved-run).
  It validates the same inputs as deterministic scoring and writes a new
  artifact for each pass with the judge configuration and case results.
- Verified with a stub that the scorer passes the original question, saved
  answer, and ordered generation excerpts to the judge. The fixture includes a
  supported claim about provenance and an unsupported claim about passwords
  found only in an excerpt that generation never received.
- Ran the Ragas command with mocked OpenAI completions and verified the saved
  scores for supported, unsupported, and undefined cases. The full quality
  suite passed with 110 tests against a disposable migrated pgvector database.
- Attempted to calibrate `gpt-5.4-mini-2026-03-17` on those synthetic cases.
  OpenAI rejected the configured credential, so live judge agreement is still
  unverified. Run the hand-reviewed comparison before using aggregate
  Faithfulness scores to compare configurations.
