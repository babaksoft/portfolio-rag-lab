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
- The first live calibration attempt hit a credential rejection on Chat
  Completions. The judge now uses the OpenAI Responses API for both claim
  extraction and evidence checks. An HTTP transport test exercises both
  requests through the pinned SDK and checks refusal, incomplete response,
  invalid output, and provider error handling. The full quality suite passed
  with 116 tests against a disposable migrated pgvector database.

### Live judge calibration

Ran the saved-run scoring command on the synthetic cases from the
[Faithfulness fixture](../../../tests/composition/test_faithfulness.py) with
`gpt-5.4-mini-2026-03-17`, Ragas `0.4.4`, and `4096` output tokens per request.
The OpenAI Responses calls completed without judge errors.

| Case | Hand review | Live result |
| --- | --- | --- |
| `supported` | The sent excerpts support the provenance claim. Score `1.0`. | `1.0` |
| `unsupported` | The password claim appears only in a retrieved excerpt that generation never received. Score `0.0`. | `0.0` |
| `undefined` | “Thank you.” makes no factual claim. Leave the score undefined. | `0.0` |
| `judge-error` | This case repeats the supported answer. The offline fixture injects a judge error to test failure handling. The live answer should score `1.0`. | `1.0` |

The abstention, execution error, and missing-context cases were skipped as
expected. The claim-free answer was the only disagreement. Its zero entered
the aggregate, yielding `0.5` over four scores. The three factual cases alone
averaged `0.667`. Keep the calibrated judge configuration and inspect low
scores on claim-free answers alongside the aggregate. If the behavior recurs
on representative benchmark cases, test a claim-extraction prompt that
explicitly calls for zero claims on non-factual text.

The score artifact has SHA-256 digest
`fa684ef7251d584d5b8d2845c5d018bcabb84843b03ac9b737bb178f2b8afe2f`.

## Slice 6 — Add required-fact review and reporting

- Added the [offline reporting and review command](../../../data/portfolio/README.md#review-required-facts-and-generate-a-report).
  It combines saved answers, deterministic scores, an optional Faithfulness
  pass, and any human judgments in a Markdown report.
- The report includes a review template tied to the manifest, dataset, and
  case-record digests. Reviewers enter a judgment by case ID and fact number.
  The report shows review progress alongside the judged coverage and identifies
  facts that could not be reviewed because no answer was returned.
- Verified report generation and regeneration on a saved fixture using a stub
  judge. The fixture covers partial coverage, missing judgments, execution
  and judge failures, and rejection of mismatched inputs. The full quality
  suite passed with 118 tests against a disposable migrated pgvector database.

## Slice 7 — Run and record the baseline

- The [reference run](../../../data/portfolio/evals/phase2-baseline-01/manifest.json)
  completed on 2026-12-11 at revision `9b8fb793f72b06484f3f667ae28fe54598811fd1`.
  The manifest recorded a dirty working tree. The run used the pinned corpus
  and dataset from Slice 1, index
  `1090195faf6915729f227b41ad09b76411a1417c369675b3ac4164524076a84e`,
  top-k of five, and the [dated OpenAI rates](../../../data/portfolio/pricing/2026-12-11.json).
- The [report](../../../data/portfolio/evals/phase2-baseline-01/report.md)
  accounts for all 14 cases with zero execution errors and both expected
  abstentions. Recall@5 was 12/12, citation validity was 12/12, and outcome
  accuracy was 14/14. Ragas Faithfulness averaged 93.24% across 12 answers
  using the calibrated settings. Estimated query and answer cost was
  `$0.02635825`.
- The [fact review](../../../data/portfolio/evals/phase2-baseline-01/review.json)
  preserves 10 judgments entered by the operator. Codex filled the 32 missing
  judgments by comparing the saved answer text with each required fact.
  The combined review marked 29 of 42 facts covered. The operator checked the
  `chat-context-budget` and `characters-evolution-acceptance` judgments and signed
  off on the final report. In
  `support-desk-draft-and-account-scope`, the answer describes general product
  guidance but omits the draft with versioned citations and the possible
  insufficient-evidence outcome. The operator's `not_covered` judgment follows
  the rule for partially covered facts.
- Follow the [benchmark run instructions](../../../data/portfolio/README.md#run-the-evaluation-benchmark)
  with the pinned release, index ID, and pricing file above. Use a fresh run
  directory. Run `score_evaluation.py` and then `score_faithfulness.py` with
  `--model gpt-5.4-mini-2026-03-17` and
  `--output "$run/faithfulness-mini.json"`. To regenerate the reference report
  offline, point `run` at `data/portfolio/evals/phase2-baseline-01` and run
  `report_evaluation.py --run "$run" --review "$run/review.json" --faithfulness "$run/faithfulness-mini.json"`.
  Two regenerations produced byte-identical reports.
