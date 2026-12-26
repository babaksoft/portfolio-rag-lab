# Phase 3 — Enhanced Deterministic RAG

**Status** — Proposed

## Outcome

Determine which deterministic changes improve the cited answer path enough
to justify their latency, cost, and maintenance. Hand Phase 4 a reproducible
comparison target, which may be the original vector baseline if it remains the
best configuration.

## Entry conditions and scope

Start from the completed [Phase 2 reference run](../../../data/portfolio/evals/phase2-baseline-01/report.md)
and [fact review](../../../data/portfolio/evals/phase2-baseline-01/review.json).
The baseline had full expected evidence recall@5 on 12 answerable cases,
handled both abstention cases correctly, and covered 29 of 42 required facts.
Inspect the evidence sent to generation before treating a missed fact as a
retrieval failure.

Reuse the existing PostgreSQL/pgvector repository, answer service, and
evaluation runner. Keep this stage focused on the single-turn path so the
comparison isolates deterministic changes. Preserve the current evidence,
citation, timeout, and safe-error contracts. Phase 4 introduces multi-turn
chat on the selected path before comparing it with the agent. Phase 5 adds
production routing. Follow the [master plan](../../../PLAN.md#delivery-model)
for local completion and cloud delivery timing.

After the hybrid comparison, add runtime diagnostics before resuming retrieval
experiments. Use inspected attempts to identify failures and choose cases for
controlled comparisons on pinned inputs.

Run `./scripts/quality.sh` and `git diff --check` for every code slice.
Use fake providers for deterministic integration tests and a migrated local
PostgreSQL/pgvector database for query and migration checks. Target 200–500
meaningful changed lines per code slice, including substantive tests. Review
generated and mechanical changes separately. Split work above roughly 800
meaningful lines or containing more than one major design decision.

## Slice 1 — Establish the comparison protocol

See the [comparison protocol](COMPARISON-PROTOCOL.md) and
[implementation record](IMPLEMENTATION.md#slice-1--establish-the-comparison-protocol)
for the pinned inputs, diagnostic datasets, and clean-checkout reference.

**Outcome** — Identify failures an evidence-selection change can plausibly
improve and define how to judge candidates before testing them.

**Scope and artifacts** — Review per-case rankings, excerpts actually sent,
citations, and uncovered facts. Distinguish missing evidence, ordering or
context selection problems, and generation omissions with evidence present.
Re-run the vector baseline from a clean checkout and keep the 14 pinned
Phase 2 cases as a regression suite. If the existing cases provide too little
signal for a candidate, prepare a separately versioned diagnostic dataset on
the same corpus for exact terms, ambiguous project scope, and unsupported
near misses. Keep tuning cases separate from the final comparison cases where
possible.

**Verification and completion** — Save the baseline artifacts and declare the
case-level improvement and review criteria for each experiment. Compare
recall@k, MRR for the first relevant result, and nDCG where the cases have
graded relevance judgments. Measure expected evidence coverage in the
excerpts actually sent to generation. Assess whether cited excerpts support
the claims they accompany alongside the existing citation validity check.
Compare required-fact coverage, faithfulness, abstention behavior, errors,
latency, usage, and estimated cost.
Hold the corpus, dataset, embedding and generation settings, judge settings,
and pricing assumptions fixed within each comparison. Record any index
differences required by a candidate and inspect consequential gains or
regressions on a repeat run. Document the pinned inputs and comparison
procedure.

## Slice 2 — Make retrieval configurations reproducible

**Outcome** — Run the same retrieval configuration through the normal answer
path and the local benchmark.

**Scope and artifacts** — Add a narrow configuration point around the existing
retrieval path. Keep vector search as the default. Record the chosen strategy,
effective parameters, index specification, and any stage-specific timing or
usage needed to compare later runs. Preserve access to saved Phase 2 runs.

**Verification and completion** — With fixed provider responses, verify that
the default produces the same ranked excerpts, citations, and abstention
behavior as before. Verify that the API and benchmark use the same configured
path and that saved manifests distinguish experiment settings. Document how to
select and reproduce a configuration.

## Slice 3 — Compare lexical/vector hybrid retrieval

**Outcome** — Learn whether lexical matching improves evidence selection for
exact names, terms, or identifiers.

**Scope and artifacts** — Try PostgreSQL full-text search over existing
excerpts and one fixed rank-fusion rule with bounded candidate lists. Use the
same selected build for both searches and a stable tie-break. Add a migration
only if needed for the chosen implementation.

**Verification and completion** — Test lexical-only and overlapping matches,
ties, an empty lexical result, and isolation between builds in local pgvector.
Run a paired comparison against vector search and record whether to retain
hybrid retrieval. Document the ranking rule and any required migration.

## Slice 4 — Persist single-turn Q&A attempts

**Outcome** — Preserve the evidence needed to diagnose live answers,
abstentions, and classified failures.

**Scope and artifacts** — Add an Alembic migration for `qa_attempts` and
`qa_retrieval_hits`. Reuse the answer execution capture on the live path. Store
the question, outcome, served answer and citation references when available,
and the parsed model proposal before citation validation. Record the selected
index, effective retrieval settings, timings, usage, and correlation and trace
IDs when available. Snapshot ranked excerpts and their source locations,
scores, and submission state. Use an application-generated attempt ID and save
the attempt and hits atomically under a bounded write deadline. Keep content
in PostgreSQL and use identifiers to correlate it with telemetry. Admission
and retrieval checkpoints for interrupted requests are deferred.

**Verification and completion** — Verify a cited answer, an abstention, and
an invalid-citation failure against migrated local PostgreSQL. Confirm the
rejected proposal is retained, excerpt order and citation references agree,
and a failed diagnostics write preserves the normal API outcome.

## Slice 5 — Authorize operators in the API

**Outcome** — Give the API an authorization boundary for operator-only reads.

**Scope and artifacts** — Carry verified Cognito groups through the principal
and enforce group membership in FastAPI. Require `reviewers` for chat and
`operators` for diagnostics. Expose API-verified capabilities for Streamlit
navigation. Add a server-side local development setting that can simulate
reviewer, operator, or both roles and defaults to reviewer.

**Verification and completion** — Cover missing and invalid credentials,
reviewer-only and operator-only principals, and an account in both groups.
Verify all local role options and confirm the local setting cannot grant access in
Cognito mode.

## Slice 6 — Serve attempt summaries and details

**Outcome** — Let operators find and inspect persisted attempts through the API.

**Scope and artifacts** — Add operator-only list and detail endpoints. Return
recent summaries in newest-first order with stable pagination, time and outcome
filters, and correlation ID lookup. Return the question, parsed proposal, served
answer, citations, and ranked evidence in the detail response.

**Verification and completion** — Verify paging across equal timestamps,
filtering, and answered, abstained, and failed attempt details. Confirm that
reviewers receive `403` on both endpoints, including direct detail requests
with a known attempt ID.

## Slice 7 — Add Streamlit diagnostics

**Outcome** — Let operators inspect live attempts in the existing Streamlit app.

**Scope and artifacts** — Add a recent-attempt screen and an attempt detail
screen. Use API-reported capabilities for navigation and the existing API
client for reads. Show ranked chunks and identify which were sent to generation
and which were cited. Display the parsed proposal and the served answer when
available.

**Verification and completion** — In local Compose, submit a question as a
reviewer and inspect the resulting record as an operator. Verify that reviewer
navigation offers chat and operator-only accounts can open diagnostics.

## Slice 8 — Compare project-aware metadata filtering

**Outcome** — Determine whether explicit project scope reduces irrelevant
excerpts while preserving useful evidence for ambiguous and cross-project
questions.

**Scope and artifacts** — Use reviewed project-to-source mappings tied to the
selected corpus. Test one deterministic scope rule for unambiguous project
references. Keep search unscoped for unclear and cross-project questions and
for builds lacking suitable mappings. Preserve canonical citation source IDs.

**Verification and completion** — Verify scoped, ambiguous, and cross-project
cases and compatibility with existing corpus builds. Compare with the
best retained configuration from the earlier slices. Record the retain or
drop decision and document scope rules if retained.

## Slice 9 — Test the strongest remaining evidence-selection hypothesis

**Outcome** — Address one demonstrated failure mode with a bounded candidate.

**Scope and artifacts** — Use saved evaluation cases and inspected runtime
attempts to choose one experiment.
Use a bounded text rewrite for vocabulary mismatch, reranking for good
candidates buried below the generation cutoff, or deduplication for redundant
excerpts consuming context. Use deterministic rules first. If separate
hypotheses justify additional experiments, revise the plan and give each its
own comparison. If none qualifies, record the evidence and close the slice.

**Verification and completion** — Isolate the chosen change and check its
effect on evidence sent to generation, citations, latency, and cost within
the existing request budget. Record the result, rationale, and any retained
behavior.

## Slice 10 — Evaluate evidence sufficiency before generation

**Outcome** — Test whether a bounded sufficiency rule can avoid unsupported
answers or unnecessary generation calls while preserving answerable cases.

**Scope and artifacts** — Keep the existing empty-retrieval and model
abstention behavior. Test one strategy-specific evidence check with thresholds
calibrated on diagnostic cases. Capture the reason and skipped calls if it
abstains. Preserve safe errors for retrieval and provider failures.

**Verification and completion** — Compare against the same strategy with
the check disabled. Inspect false abstentions, unsupported answers, generated
citations, and provider usage. Verify empty, weak, sufficient, and failed
retrieval. Keep the existing behavior if the check does not earn its cost
or reduces answerable coverage without a justified tradeoff. Document any
retained rule.

## Slice 11 — Select and verify the deterministic configuration

**Outcome** — Produce the deterministic comparison target for Phase 4.

**Scope and artifacts** — Run the best retained combination against the
original vector baseline on the pinned benchmark and any separate diagnostic
set. Save the manifests, case records, scoring and fact review, and a summary
of accepted and rejected candidates. Remove unneeded experimental runtime
paths while keeping the reproducible baseline.

**Verification and completion** — Check interactions between retained changes,
regenerate reports, and exercise the selected configuration through the local
API and UI with a cited answer, abstention, and safe failure. Record the
selection and its tradeoffs in the implementation record and document the
configuration needed for the Phase 4 comparison. Flag cases where generation
omitted facts supported by the excerpts it received. Carry forward cases that
may benefit from decomposition or an adaptive second search as inputs to the
agent evaluation.

## Slice 12 — Review infrastructure for delivered features

**Outcome** — Identify what the selected deterministic path needs from the
existing AWS/Terraform deployment.

**Scope and artifacts** — Review the delivered configuration, migration and
index requirements, ECS/RDS resources, provider configuration, and telemetry.
Reuse existing components where possible. Make a best-effort attempt to add
the minimum supporting Terraform or deployment configuration where a gap
exists. Add the Cognito `operators` group in Terraform and configure smoke-test
account memberships. Use the existing RDS migration and ECS deployment paths.

**Verification and completion** — Verify applicable changes locally, including
Terraform formatting and validation if Terraform changes, and use a local
migration or container smoke check where relevant. When AWS smoke testing is
practical, verify that a reviewer can submit a question, an operator can
inspect the resulting attempt, and the API denies reviewer access to both
diagnostic endpoints. Record what was reviewed, what changed, and any live
verification that remains for Phase 5.

## Stage completion

The original baseline and selected deterministic configuration can be
reproduced locally, experiment decisions have saved evidence, operators can
inspect live attempts locally, and the infrastructure review has a recorded
Phase 5 handoff.
