# Slice 3 paired evaluation

## Run index

The six runs below are in execution order from December 24, 2026. All used
the same index build (`a7dca16…`) over the expanded corpus and returned up
to five excerpts per question. Hybrid used equal vector and lexical weights
with ten candidates per branch. The linked manifests record the exact build
and settings.

- **[Regression suite](regression-vector-01/evaluation.json)** — 27 questions
  from the expanded Phase 3 baseline, including 23 answerable cases and four
  expected abstentions. The target was the DVC/MLflow false abstention.
- **[Held-out diagnostic](diagnostic-vector-01/evaluation.json)** — One
  cross-project question on Support Desk's `lookup_references` and Diabetes
  Prediction's balanced and triage modes. It checks whether the frozen
  hybrid configuration helps on a separate question.

| Order | Run | Cases | What it covered |
| ---: | --- | ---: | --- |
| 1 | [`regression-vector-01`](regression-vector-01/manifest.json) | 27 | Fresh vector baseline for the first pair. |
| 2 | [`regression-hybrid-01`](regression-hybrid-01/manifest.json) | 27 | First hybrid comparison on the same questions. |
| 3 | [`diagnostic-vector-01`](diagnostic-vector-01/manifest.json) | 1 | Vector reference for the held-out question. |
| 4 | [`diagnostic-hybrid-01`](diagnostic-hybrid-01/manifest.json) | 1 | Frozen hybrid configuration on that same question. |
| 5 | [`regression-hybrid-02`](regression-hybrid-02/manifest.json) | 27 | Hybrid ran first in the repeat to check whether the gain and regression held. |
| 6 | [`regression-vector-02`](regression-vector-02/manifest.json) | 27 | Vector counterpart for the reverse-order repeat. |

The manifests record the parent revision and a dirty checkout because the
Slice 3 implementation was still uncommitted during the runs. Each run
retains its own dataset, case records, and original manifest.

## Results

Ragas 0.4.4 used the `gpt-5.4-mini-2026-03-17` judge on the saved excerpts.
All eligible answers received a score with zero judge errors.

| Run | Ragas Faithfulness | Scored answers | Required facts | Report |
| --- | ---: | ---: | ---: | --- |
| Vector, first pair | 97.74% | 22 | 53/91 | [Report](regression-vector-01/report.md) |
| Hybrid, first pair | 97.50% | 23 | 62/91 | [Report](regression-hybrid-01/report.md) |
| Vector, reverse-order repeat | 98.06% | 22 | 49/91 | [Report](regression-vector-02/report.md) |
| Hybrid, reverse-order repeat | 95.10% | 23 | 58/91 | [Report](regression-hybrid-02/report.md) |
| Vector, held-out diagnostic | 100.00% | 1 | 2/4 | [Report](diagnostic-vector-01/report.md) |
| Hybrid, held-out diagnostic | 88.89% | 1 | 3/4 | [Report](diagnostic-hybrid-01/report.md) |

Required-fact coverage uses all facts expected on answerable cases. All 87
facts on each vector run's returned answers were reviewed. The DVC/MLflow
false abstention accounts for the other four unfulfilled facts. All 91 facts
on each hybrid run's returned answers were reviewed. Compound facts require
full coverage, with paraphrases accepted.

On the 22 shared answered cases, vector and hybrid scored 97.74% and 97.38%
in the first pair and 98.06% and 94.88% in the repeat.

- **DVC/MLflow.** Hybrid covered all four facts and scored 1.00 in both
  runs. Vector abstained in both.
- **Google/Cognito.** Both vector runs swapped the two projects'
  authentication flows and scored 1.00. Hybrid correctly attributed four of
  five required facts and omitted matching subjects. Its scores were 0.92
  and 0.89. This is a case-level disagreement between the judge and the
  fact review.
- **Phoenix tracing.** Hybrid sent two of three expected passages, while
  vector sent three of three. All four outputs scored 1.00 and covered one
  of four required facts. A fully grounded partial answer can still omit
  required information.
- **Held-out diagnostic.** Both strategies sent one of two annotated
  passages and used an alternate Support Desk excerpt. Hybrid mentioned the
  versioned documentation used by the lookup. Neither answer described the
  artifact as frozen. The one-case Faithfulness scores do not estimate
  performance on a wider diagnostic set.

The [first pair](regression-comparison-01.json),
[reverse-order repeat](regression-comparison-02.json), and
[held-out comparison](diagnostic-comparison-01.json) record the retrieval,
latency, and cost measurements and changed cases. Each run directory
contains offline scores, Ragas scores, and required-fact judgments tied by
digest to its inputs. To regenerate a report, run
`scripts/report_evaluation.py` with that directory as `--run` and its saved
`faithfulness-mini.json` and `review.json` as `--faithfulness` and
`--review`. Report generation reads the saved results locally.
