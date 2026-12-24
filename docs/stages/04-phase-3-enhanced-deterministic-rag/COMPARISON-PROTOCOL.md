# Phase 3 comparison protocol

Use the single-turn answer path for every comparison. The vector configuration
is the original reference. Compare hybrid against vector, project scoping
against the best retained strategy with scoping off, and evidence sufficiency
against the same strategy with its check off. Change one retrieval or selection
behavior per experiment. Compare the final retained combination with vector.

## Pinned inputs

| Input | Value |
| --- | --- |
| Corpus release | `ec7474a512014c17d3e5a56b67573e64ba048e1788d2720169f0383313c0db8d` |
| Vector index | `1090195faf6915729f227b41ad09b76411a1417c369675b3ac4164524076a84e` |
| Vector configuration | Exact cosine, top 5, ties by source ID and starting line |
| Chunking and embedding | `llamaindex-markdown-headings-v1`, OpenAI `text-embedding-3-small`, 1,536 dimensions |
| Generation | OpenAI Responses, `gpt-5.4-mini-2026-03-17`, low reasoning effort, 8,000 input budget, 1,024 max output tokens, 12-second timeout |
| Query embedding | 5-second timeout |
| Faithfulness | OpenAI Responses, `gpt-5.4-mini-2026-03-17`, Ragas 0.4.4, 4,096 max output tokens |
| Pricing | [2026-12-11 OpenAI rates](../../../data/portfolio/pricing/2026-12-11.json), USD per million tokens |

Keep the generation prompt, structured output contract, context budget, and
timeouts fixed. Pin the code revision and record each dataset digest. Use the
same migrated local database and build within a pair unless the candidate needs
a different index. Record any such difference, including the build ID and
index specification. Use the same environment for time measurements and record
the order of runs.

## Datasets

| Dataset | Purpose |
| --- | --- |
| [Phase 2 pinned cases](../../../data/portfolio/evals/phase2-baseline-01/evaluation.json) | Regression suite of 12 answerable and two abstention cases |
| [Diagnostic v1 tuning](../../../data/portfolio/evals/phase3-diagnostics-v1/tuning.json) | Five cases for inspecting failures, choosing a rule, and setting parameters |
| [Diagnostic v1 final](../../../data/portfolio/evals/phase3-diagnostics-v1/final.json) | Five distinct cases for comparing frozen configurations |

Each diagnostic split covers an exact identifier, explicit project scope,
ambiguous scope within Chat Buddy, a cross-project question, and an unsupported
near miss. The tuning near miss asks for a numeric cap where the corpus only
describes a prompt budget. The final near miss asks for a board limit where
the corpus only reports the outcome of a capacity smoke test.

Use the regression cases to check behavior and the tuning cases to choose
parameters. Run the final diagnostic set after configurations and acceptance
criteria are fixed. If a final result motivates tuning, record that use and
reserve new cases under a new dataset version for the next final comparison.

## Scoring and review

Use the existing saved-run tools for recall@5, citation validity, outcome
accuracy, usage, answer-path cost, and Faithfulness. Apply the following rules
to the same ordered case records and keep the case-level results with the
comparison. Ranges refer to inclusive lines in the pinned Markdown.

| Measure | Rule |
| --- | --- |
| Recall@5 | Use the Phase 2 definition. A range is covered when the union of same-source chunks in the first five hits covers it in full. |
| MRR@5 | A hit is relevant when it contains an entire expected range from the same source. Take the reciprocal of the first relevant rank within five, or zero when completed retrieval has no such hit. Average over cases with expected ranges and completed retrieval. A range spread across several hits can earn recall without qualifying any one hit for MRR. |
| Sent evidence coverage | Apply the recall union rule to the exact excerpts sent to generation. Divide covered ranges by distinct expected ranges for each evidence-bearing case and report the case mean. Use zero when retrieval completed and generation was intentionally skipped or no excerpt fit. Record unavailable captures separately. |
| nDCG@5 | Use it only with predeclared graded passage judgments and a complete ideal ranking for the case. Compute DCG with gain `2^grade - 1` and rank discount `log2(rank + 1)`. Divide by ideal DCG at the same cutoff. The v1 datasets have expected ranges and no graded passage judgments. |
| Citation support | In each returned answer, read every factual claim with its associated cited excerpts. Mark it supported, partly supported, or unsupported by those excerpts. A claim with no associated excerpt is unsupported. Record the claim and excerpt locations for partial and unsupported judgments. |
| Required facts | Review completeness and correctness against each numbered required fact. Partial coverage is unfulfilled. Report reviewed and expected fact counts alongside the result, including unfulfilled facts from an answerable case that abstained. |
| Outcomes and errors | Distinguish correct abstentions, false abstentions, unsupported answers on expected-abstention cases, and classified execution errors. Keep errors visible even when another metric is unavailable. |

For a missed fact, locate its specific support in the corpus. Record whether
support was missing from the ranked hits, ranked but excluded from the sent
context, present in the sent context, or missing or ambiguous in the case
annotation. Mark likely ordering or redundancy problems separately from facts
the answer omitted with support present. Citation validity checks the marker
and excerpt identity. Faithfulness checks the answer against the context as a
whole. Use the claim review to judge whether each cited excerpt supports the
claim that cites it.

Compare per-case total, retrieval, and generation latency plus median and p95
total latency. Use nearest-rank p95 and report the sample size. Record
stage-specific calls, provider-reported tokens, and estimated USD per case,
including candidate-specific costs. Keep missing costs visible. Track judge
and build costs separately from the answer path.

## Decision rules

Before running a candidate, record its comparator, settings, target case
IDs, and predicted case-level gain. Start with the criteria below and document
any experiment-specific threshold before viewing its answers.

| Experiment | Gain to reproduce |
| --- | --- |
| Hybrid retrieval | Improve the first relevant rank or send a missing expected range on at least one exact-term tuning case. Preserve expected evidence and citation support elsewhere. |
| Project-aware filtering | Reduce off-project excerpts on a clearly scoped case while preserving sent evidence and answer quality. Preserve evidence from both sides on ambiguous and cross-project cases. |
| Further evidence selection | Use saved evidence to choose one hypothesis. Rewrite for a vocabulary mismatch to recover evidence, rerank to move required evidence into sent context, or deduplicate to free room for a required excerpt. Skip this experiment if no case demonstrates the failure. |
| Evidence sufficiency | Avoid a generation call or an unsupported answer on a near miss, with no new false abstention or loss of supported answers. |

Reject a candidate with a reproducible new false abstention, unsupported
answer or claim, invalid citation, execution error, or dropped required fact
on the regression cases. Inspect changes on diagnostics by case and require a
reproduced target gain. The initial limits are increases of up to 10% or
250 ms, whichever is larger, for median total latency, and 10% or 500 ms for
p95 total latency, within the existing request budget. Allow up to 10% more
mean priced answer-path cost. Compare cost on the same cases and resolve any
missing rates before judging an apparent gain. Any exception needs a written
tradeoff and an explicit retain decision.

Repeat consequential gains or regressions on both configurations in fresh
output directories, reversing run order when practical. Compare the saved
evidence and answers across both pairs. Record a non-reproducing gain as
inconclusive. Save the manifests, input datasets, case records, automated scores,
and reviews for the comparisons used in retain or drop decisions.

## Run the reference

### Slice 3 on the expanded release

Use the [27-case vector baseline manifest](../../../data/portfolio/evals/phase3-baseline-01/manifest.json)
for the expanded corpus, dataset digest, build, and pricing. Use the same
generation and judge settings listed above. Run both strategies on that
build at the same revision and record run order. For the initial hybrid
candidate, set lexical weight to 0.5 and candidate depth to 10.

The development case is `compare-dvc-and-mlflow-use`. The predicted gain is
to send `celebrity-faces-overview:7` while keeping the expected Diabetes
range and to return a cited answer covering both projects. Treat the other
26 cases as regression checks. Compare the frozen configurations on the
[expanded-release held-out cross-project case](../../../data/portfolio/evals/phase3-hybrid-diagnostics-v1/final.json).
Look for better first relevant rank or coverage of evidence from the two
projects, then review the answer and its citations. Apply the decision rules
above before retaining hybrid. Keep the earlier reference below for the
original 14-case experiment.

### Original 14-case reference

Run from a clean checkout with local pgvector migrated and the pinned build
present. [Build the index](../../../data/portfolio/README.md#build-verify-and-activate-a-retrieval-index)
if required and confirm the returned ID. Each rerun needs a fresh output path.
The [benchmark instructions](../../../data/portfolio/README.md#run-the-evaluation-benchmark)
describe how to select the same configuration for the API.

```bash
release=data/portfolio/releases/ec7474a512014c17d3e5a56b67573e64ba048e1788d2720169f0383313c0db8d
index=1090195faf6915729f227b41ad09b76411a1417c369675b3ac4164524076a84e
run=/tmp/phase3-vector-regression-01
PORTFOLIO_RAG_API_RETRIEVAL_STRATEGY=vector \
uv run --locked --group serving python scripts/run_evaluation.py \
  --corpus "$release/corpus" --dataset "$release/evaluation.json" \
  --index-id "$index" --pricing data/portfolio/pricing/2026-12-11.json \
  --output "$run"
uv run --locked python scripts/score_evaluation.py --run "$run"
uv run --locked --group evaluation python scripts/score_faithfulness.py \
  --run "$run" --model gpt-5.4-mini-2026-03-17 \
  --output "$run/faithfulness-mini.json"
uv run --locked python scripts/report_evaluation.py \
  --run "$run" --faithfulness "$run/faithfulness-mini.json"
```

[Review required facts](../../../data/portfolio/README.md#review-required-facts-and-generate-a-report)
and regenerate the Markdown with `--review "$run/review.json"`. Confirm the
manifest is complete, the Git dirty flag is false for the reference, the
index and dataset digest match, and all 14 cases are accounted for. To run
a diagnostic split, substitute its dataset path and use a new output directory.
