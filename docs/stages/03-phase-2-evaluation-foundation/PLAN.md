# Phase 2 — Evaluation Foundation

**Status** — In progress

## Outcome

Establish a reproducible benchmark for the deterministic RAG baseline, with
saved case results and scores that can inform later retrieval changes.

## Entry conditions and scope

Start with the
[14-case corpus release](../../../data/portfolio/releases/ec7474a512014c17d3e5a56b67573e64ba048e1788d2720169f0383313c0db8d/evaluation.json)
and the accepted [evaluation approach](../../adr/0007-own-rag-evaluation-and-score-with-ragas.md).
Phase 2 may proceed while [Phase 1 live verification](../02-phase-1-deterministic-baseline-rag/PLAN.md#slice-6--deploy-and-verify-the-baseline)
is pending. The baseline run needs a runnable pinned index and provider access.
A configured local environment is sufficient.

Code estimates include focused tests and count meaningful changes. Review
mechanical and generated changes separately. Run `./scripts/quality.sh` and
`git diff --check` for each code slice.

## Slice 1 — Review and pin the benchmark

**Status** — Complete (2026-12-08)

**Outcome** — Establish the benchmark inputs for the first run.

**Scope and artifacts** — Review the 14 cases and record the corpus version,
dataset digest, and review results.

**Verification and completion** — Run the existing corpus validator and
chunk-coverage check. Review the evidence ranges, required facts, and expected
answer or abstention for every case against the pinned corpus.

## Slice 2 — Capture evidence and usage from the answer path

**Status** — Complete (2026-12-09)

**Outcome** — Make a single answer execution inspectable.

**Scope and artifacts** — Capture ranked retrieval, the exact excerpts sent
to generation, the returned answer and citations, timing, and available token
counts from the normal answer path. Record unavailable counts explicitly and
label estimates. Estimate 250–450 changed lines.

**Verification and completion** — With fake providers, verify a cited answer,
context truncation, abstention, and provider failure. Run existing message tests.

## Slice 3 — Run cases and save reproducible artifacts

**Status** — Complete (2026-12-09)

**Outcome** — Execute a pinned benchmark through the normal answer path.

**Scope and artifacts** — Add a local CLI that validates the corpus and dataset
against an explicitly selected index and runs every case through the normal
answer service. Save a versioned run manifest, the exact dataset, and one result
per case in dataset order. Record index and retrieval settings, model IDs,
latency, usage, and estimated costs with pricing assumptions.

Capture provider-reported input tokens from the query embedding response and
include its estimated cost alongside generation cost. Mark attempted calls with
missing usage as unknown and preserve zero cost for skipped calls. Keep index
build costs outside the per-case figures. Document invocation and artifact format.
Estimate 400–660 changed lines, including focused tests.

**Verification and completion** — Run a small fixture without credentials.
Inspect the saved manifest and case records, verify rejection of a corpus/index
mismatch before provider calls, and confirm provider failures are recorded as
execution errors while later cases still run. Verify embedding token capture,
cost arithmetic, and the representation of unknown usage.

## Slice 4 — Score retrieval, citations, and outcomes

**Status** — Complete (2026-12-11)

**Outcome** — Score saved runs offline using deterministic checks.

**Scope and artifacts** — Measure recall@k against expected evidence locations,
citation validity against the excerpts sent to generation, and answer or
abstention status accuracy. Save a versioned score artifact for each complete
run. Use full-range coverage across the top-k union of same-source chunks and
average across eligible cases. Check citations on returned answers and status
on all returned results. Record classified errors alongside the scores and
include their retrieval results when available. Document the aggregate
denominators. Estimate 250–400 changed lines.

**Verification and completion** — Check hand-calculated results for overlapping
chunks, a citation outside the sent context, an abstention, and an execution
error.

## Slice 5 — Add offline Ragas Faithfulness

**Status** — Complete (2026-12-11)

**Outcome** — Measure whether saved answers are supported by their generation
context.

**Scope and artifacts** — Score saved answers against the exact excerpts sent
to generation. Store judge settings and per-case scores in a separate artifact
so saved answers can be rescored. Document the scoring invocation. Estimate
200–350 changed lines.

**Verification and completion** — Verify the artifact mapping with a stub
scorer. Score a small hand-reviewed set of supported and unsupported answers
and record judge disagreements before using aggregate scores for comparisons.
See the [live judge calibration record](IMPLEMENTATION.md#live-judge-calibration).

## Slice 6 — Add required-fact review and reporting

**Status** — Complete (2026-12-11)

**Outcome** — Show factual coverage and make case failures easy to inspect.

**Scope and artifacts** — Record a human judgment for each required fact,
keyed to the run and case. Combine those judgments with the automated scores,
case failures, latency, tokens, and cost in a report. Document the review input.
Estimate 200–350 changed lines.

**Verification and completion** — Generate the report offline from a saved
fixture. Verify how it displays partial coverage, missing reviews, and
execution errors.

## Slice 7 — Run and record the baseline

**Status** — Complete (2026-12-11)

**Outcome** — Establish the reference run for later comparisons.

**Scope and artifacts** — Run the full pinned benchmark, complete the fact
review, and retain the manifest, case results, scores, and summary. Record the
commands and configuration needed to repeat the run.

**Verification and completion** — Regenerate the summary from the saved
artifacts and account for every case in the pinned dataset.

## Stage completion

The recorded baseline can be rerun and its saved results rescored. Compare
configurations on the same corpus and dataset with fixed judge settings, and
record each configuration's index and retrieval settings. When the live corpus
advances, rerun the baseline on the new corpus and its reviewed cases before
comparing configurations on that version.
