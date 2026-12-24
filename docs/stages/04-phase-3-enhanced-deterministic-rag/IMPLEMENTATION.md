# Phase 3 implementation record

## Slice 1 — Establish the comparison protocol

The [comparison protocol](COMPARISON-PROTOCOL.md) pins the inputs, defines
scoring and claim review, and sets case-level decision criteria for later
experiments. Diagnostic v1 has five [tuning cases](../../../data/portfolio/evals/phase3-diagnostics-v1/tuning.json)
and five [final cases](../../../data/portfolio/evals/phase3-diagnostics-v1/final.json).
Both splits passed corpus validation. The final cases are reserved for frozen
configurations.

### Clean-checkout vector reference

The [Phase 3 reference manifest](../../../data/portfolio/evals/phase3-vector-regression-01/manifest.json)
records revision `8c161a9b20203aca2b454baae5ecd19f94e54b56` with
`dirty: false`. It reuses the Phase 2 corpus, index, 14 regression cases, and
dated pricing. The regression dataset SHA-256 is
`dff5c2260ce3ba14b2ee246f50dca14bc4e6bc7b2b1bd4c2254037a99227191b`.
The [report](../../../data/portfolio/evals/phase3-vector-regression-01/report.md)
combines automated scores, the Faithfulness judge pass, and Codex's
[required-fact review](../../../data/portfolio/evals/phase3-vector-regression-01/review.json).

| Metric | Phase 2 historical run | Phase 3 vector rerun |
| --- | ---: | ---: |
| Recall@5 | 100% | 100% |
| MRR@5 | 0.9583 | 0.9583 |
| Expected ranges in sent excerpts | 15/15 | 15/15 |
| Citation validity | 12/12 | 12/12 |
| Expected abstentions | 2/2 | 2/2 |
| Execution errors | 0/14 | 0/14 |
| Required facts covered | 29/42 | 34/42 |
| Mean Faithfulness | 93.24% | 99.02% |
| Median total latency | 2,893.71 ms | 2,018.39 ms |
| p95 total latency | 6,964.57 ms | 7,508.09 ms |
| Estimated answer-path cost | $0.02635825 | $0.02629525 |

The [historical case records](../../../data/portfolio/evals/phase2-baseline-01/cases.jsonl)
and [new case records](../../../data/portfolio/evals/phase3-vector-regression-01/cases.jsonl)
have the same ordered evidence ranges and the same sent excerpts for all
14 cases. Eleven answerable cases had a first relevant hit at rank 1, and
Characters evolution acceptance had its first relevant hit at rank 2.
The answer and judge differences give an observed run-to-run variation for
this benchmark with matching evidence.

### Evidence and claim review

All required facts missed in the clean rerun had supporting text in the
sent excerpts. No expected range was lost at retrieval or at the generation
cutoff. The same eight facts were unfulfilled in the historical run. The clean
run recovered five other previously missed facts.

The table covers the clean run. Rank is the first relevant hit within five,
and sent ranges count the expected ranges covered by the exact generation
excerpts. Fact numbers match the report.

| Case | Rank | Sent ranges | Omitted or partial facts in clean rerun |
| --- | ---: | ---: | --- |
| `lab-message-placeholder` | 1 | 1/1 | None |
| `lab-offline-validator` | 1 | 1/1 | None |
| `lab-planned-retrieval-and-evidence` | 1 | 1/1 | None |
| `support-desk-draft-and-account-scope` | 1 | 2/2 | 1. Unreviewed draft with versioned citations or an explicit insufficient-evidence result. |
| `support-desk-reference-guardrails` | 1 | 1/1 | 1. The answer describes the tool and source limit and omits the Agents SDK agent. |
| `support-desk-refund-smoke-test` | 1 | 1/1 | None |
| `chat-context-budget` | 1 | 1/1 | 1 and 4. Output and overhead reserve, and failing before calling the provider if mandatory context fails to fit. |
| `chat-summary-and-memory` | 1 | 2/2 | 1 and 2. Summary checkpoint and eligibility of active revisions across Chat conversations. |
| `chat-memory-lifecycle` | 1 | 1/1 | None |
| `characters-continuity-modes` | 1 | 1/1 | None |
| `characters-evolution-acceptance` | 2 | 1/1 | 3. Rejecting invalid proposals as a whole and recording no change for a valid empty proposal. |
| `characters-evolution-replay-and-correction` | 1 | 2/2 | 1. The replay starts from the reviewed relationship and no adaptations. |
| `boardlight-refund-window` | — | — | Correct abstention despite five ranked hits about related topics. |
| `characters-standalone-release-date` | — | — | Correct abstention with the standalone plan among the excerpts. |

Codex reviewed the clean answers against their cited excerpts. The associated
excerpts support the substantive claims across the 12 answers. Some claims
have extra citations that do not independently support them. In
`characters-evolution-acceptance`, the replay paragraph cites [2] and [3].
Characters lines 8–12 in [2] support the replay and its as-of behavior.
Characters lines 5–6 in [3] describe continuity modes. In
`chat-context-budget`, the first paragraph is supported by Chat lines 5–6
in [1]. The rolling-summary excerpt in [2] does not establish the order for
trying optional memories. These are examples of why citation validity and
claim review both belong in the comparison.

The acceptance case is a possible ordering or context-noise diagnostic because
an adjacent topic outranks the required passage. The exact same ranked
results also produced two more covered facts in the rerun, so the case alone
does not establish that reordering improves the answer. Both existing
abstentions reached generation with distractors, which makes the tuning near
miss a useful control for an evidence-sufficiency rule. The diagnostic sets
provide additional headroom to test rank, project scope, and false abstentions.

## Slice 2 — Make retrieval configurations reproducible

The API and local benchmark use the same validated startup setting for vector
retrieval. The configuration preserves exact cosine ranking, the five-excerpt
cutoff, and source ID and start-line tie-breaking. The API resolves the active
build, and the benchmark pins the supplied build ID. The
[benchmark instructions](../../../data/portfolio/README.md#run-the-evaluation-benchmark)
show how to select a configuration and reproduce it through the API.

New manifests record the strategy and effective cutoff alongside the index
specification. Case records retain retrieval and generation timings and usage.
The scorer and reporting tools also accept version 1 manifests and use their
recorded cutoff for the vector baseline.

On a disposable migrated pgvector database, fixed providers produced the same
ordered excerpts, cited answers, and abstention through the API and benchmark.
Rescoring the saved Phase 2 run reproduced its original scores byte-for-byte,
and reporting used the original Faithfulness and fact-review artifacts.

## Slice 3 — Compare lexical/vector hybrid retrieval

The API, index query command, and benchmark can select `hybrid` through the
[same settings](../../../data/portfolio/README.md#run-the-evaluation-benchmark).
Both branches query the selected build's existing LlamaIndex chunks.
The vector branch uses exact cosine distance with the existing embeddings.
The lexical branch combines the question's terms with OR after PostgreSQL
English text analysis, matches against the stored excerpts, and ranks by
`ts_rank`. It computes the text vectors at query time and needs no migration.

Weighted reciprocal rank fusion adds `weight / (60 + rank)` for each branch
that returns a given chunk. Ranks start at one, and the vector weight
complements the lexical weight. Each branch breaks ties by source ID and
start line. Fusion uses those same keys to identify overlapping chunks and
break equal scores. The initial setting gives both branches equal weight
and takes at most ten candidates each, then returns up to five fused
excerpts. The setting is recorded in the benchmark manifest, and vector
remains the default.

The pinned LlamaIndex release provides Markdown chunking and OpenAI
embeddings. Its reciprocal-rank fusion implementation omits branch weights,
so the application applies the weighted rule to the ranked database results.

In the expanded build's 74 excerpts, a local lexical-only check ranked the
expected Diabetes passage first and the missing Celebrity Faces passage
second for `compare-dvc-and-mlflow-use`. This measures lexical relevance
before fusion.

The [paired evaluation archive](../../../data/portfolio/evals/phase3-hybrid-comparison-01/README.md)
contains two 27-case pairs, the held-out pair, and all six reports with
offline scores, Ragas Faithfulness, and required-fact judgments. Hybrid
recovered the missing Celebrity Faces passage and answered the DVC/MLflow
question in both pairs. It also dropped one expected passage on the Phoenix
tracing question in both pairs. Hybrid covered nine more required facts in
each pair, and its mean Faithfulness was lower in each pair. The held-out
case had equal coverage of annotated evidence.

Keep vector as the default. The tested equal-weight hybrid configuration
remains selectable for future comparisons because the DVC/MLflow gain
repeated and the Phoenix evidence loss also repeated.
