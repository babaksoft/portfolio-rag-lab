# Portfolio Retrieval Lab — Master Plan

## Delivery model

Each stage is an outcome, not a single large change. Before implementation, the
stage receives a just-in-time plan containing approximately four to eight
reviewable slices. Each slice should introduce one coherent behavior or
operational capability, include its verification, keep the repository green,
and update only documentation whose truth changed.

Review-size heuristics are guidance rather than gates. A slice should normally
stay near 200–500 meaningful changed lines. Changes above roughly 800 meaningful
lines, or changes containing more than one major design decision, should prompt
an explicit split review. Generated files and mechanical changes are evaluated
separately from conceptual complexity.

Phase 0 established and verified the AWS/Terraform deployment skeleton.
For ongoing development through the end of Phase 4, local checks and
reproducible evaluation are sufficient for phase completion. Live deployments
and verification may provide additional evidence when practical. The closing
slices of Phase 5 must complete and verify the final cloud deployment. See
[ADR-0009](docs/adr/0009-defer-required-cloud-verification-to-phase-5.md).

Phases 3 and 4 must each include exactly one infrastructure review slice.
Review the features delivered in that phase against the existing AWS/Terraform
setup. Add the minimum supporting infrastructure where practical and validate
changes locally. Record the checks performed, remaining gaps, and verification
to carry into Phase 5. The review is required and implementation is best effort.

## Corpus delivery and refresh

The initial showcase release supports the first end-to-end baseline. Continue
curating the flagship Portfolio Retrieval Lab and complementary Support Desk
coverage as their implementations grow. Update selected commits, files, and
summary units when a material change is ready to share. Preserve source IDs
for units that still represent the same logical evidence.

Use a repeatable, operator-triggered refresh that can run independently of
application releases.

1. Pin the selected Git revisions and paths. Generate and review the changed
   summaries, then validate their citations and update evaluation cases whose
   facts or evidence ranges changed.
2. Publish the approved corpus as an immutable version. Record the source
   selection and generation run. Build a candidate index from that release and
   record its corpus version, chunking and embedding configuration, and build
   outcome.
3. Verify retrieval and citations against the candidate index before
   activation. Keep the current index serving on a failed rebuild. Retain
   enough versioned artifacts and configuration to restore the previous
   known-good index.
4. Record the active corpus and index versions and the approval, build, and
   activation times. Track how long material source changes wait for publication
   separately from how long an approved corpus waits to go live.

## Phase 0 — Architecture and deployment skeleton

Deploy a minimal live system with an authenticated Streamlit UI, a FastAPI
backend, PostgreSQL with pgvector, health endpoints, CI/CD, Terraform-managed AWS
infrastructure, secrets handling, and operational logs. The chat response may
initially be a placeholder.

**Goal:** establish a production-shaped walking skeleton before AI complexity.

## Phase 1 — Deterministic baseline RAG

Define the portfolio corpus and ingestion contract, build deterministic
indexing and vector retrieval, generate evidence-backed answers, display
citations, and prepare the baseline for cloud delivery.

The [stage plan](docs/stages/02-phase-1-deterministic-baseline-rag/PLAN.md)
uses the accepted [baseline stack](docs/adr/0005-use-llamaindex-for-baseline-rag.md)
and [telemetry approach](docs/adr/0006-instrument-rag-and-monitor-application-health.md).
Start curating evaluation cases and instrument retrieval and generation as they
land. Target live tracing and a minimum monitoring dashboard before public RAG
availability. Carry pending live verification into Phase 5.

Use Slice 3 to prove repeatable ingestion and failed-rebuild recovery. Carry
the planned live corpus refresh and rollback exercise into Phase 5. On a
second reviewed corpus version, verify evidence from the new index, confirm
which version is serving, and restore the previous index to exercise rollback.

**Goal:** establish a simple, reproducible baseline suitable for comparison.

## Phase 2 — Evaluation foundation

Create and version an evaluation dataset, implement retrieval and answer-quality
metrics, capture latency/token/cost data, and make runs reproducible and
comparable.

Pin the same corpus and evaluation dataset for every configuration in a
comparison, and record each configuration's index and retrieval settings. When
the live corpus advances, run the baseline again on the new corpus and its
reviewed cases before comparing architectures on that version.

**Goal:** make later architectural choices empirical.

The [stage plan](docs/stages/03-phase-2-evaluation-foundation/PLAN.md) builds
on the dataset started in Phase 1 with the accepted
[evaluation runner and offline scorer](docs/adr/0007-own-rag-evaluation-and-score-with-ragas.md).

## Phase 3 — Enhanced deterministic RAG

Keep the answer path single-turn for a controlled comparison. Test hybrid
retrieval and project-aware filtering independently. Use observed failures to
choose one further experiment among query rewriting, reranking, and
deduplication. Evaluate a pre-generation evidence sufficiency check separately
to measure the tradeoff between skipped generation calls and false
abstentions. Retain only improvements that earn their complexity.

Keep the 14 Phase 2 cases as a regression suite and add versioned diagnostic
cases where the baseline has little room to improve. Measure how early useful
evidence ranks with MRR and use nDCG where relevance has been graded. Measure
expected evidence coverage in the excerpts sent to generation and check
whether cited passages support the claims they accompany.

Hand Phase 4 a reproducible deterministic configuration and documented
remaining failure modes. The original vector baseline is a valid comparator.
Use cases that need decomposition or an adaptive second search to motivate the
agent experiments. Record omissions that persist with adequate evidence as
generation omissions.

Follow the [Phase 3 slice plan](docs/stages/04-phase-3-enhanced-deterministic-rag/PLAN.md)
and finish with the required infrastructure review.

**Goal:** determine how far predictable retrieval can go before agentic control
is justified.

## Phase 4 — Bounded agentic retrieval

Deliver multi-turn chat first on the deterministic path. Give each
conversation a stable identity, an ordered message history, and bounded
context for resolving references and intent. Retrieve fresh evidence for each
factual turn and cite evidence selected for that turn. Evaluate reference
resolution, topic changes, cross-project follow-ups, citation continuity,
context limits, and recovery from an incorrect assumption. Score grounding
and conversation behavior per turn and report how many conversations meet
their expectations end to end.

Run a small external orchestration-framework spike, record the framework
decision, and implement one read-only agent with a constrained retrieval
toolset, strict budgets, full traces, and deterministic termination.
Evaluate it on the same conversations and corpus as the deterministic path
to measure the contribution of agentic retrieval. Score tool choice and
arguments where cases define expected behavior, and report retries, budget
exhaustion, and termination.

Include one infrastructure review slice after the agent implementation and
evaluation, following the [delivery model](#delivery-model).

**Goal:** measure agentic retrieval where decomposition or adaptive retries may
provide real value.

## Phase 5 — Comparative routing and production hardening

Compare all supported configurations, introduce a router that selects the least
complex adequate path, harden failure behavior and operations, and publish the
measured tradeoffs. Harden the multi-turn experience and evaluate route
selection alongside answer quality, latency, cost, and failure rates by
route. Review when a cheaper route failed to answer adequately and when an
agent was called on cases deterministic retrieval could answer.

Non-retrieval routes are limited to clarification, rejection, and capability
explanation. Factual portfolio claims always require evidence.

Reserve the closing slices for cloud deployment and verification.

1. Complete the AWS/Terraform and operational work carried forward from the
   earlier phases. Follow the [production lifecycle runbook](docs/production-lifecycle-runbook.md)
   and approved production workflow to apply migrations, prepare and activate
   the reviewed index, deploy the selected configuration, and confirm runtime
   health and telemetry.
2. Verify the deployed assistant with authenticated reviewer smoke checks,
   including session recovery, cited answers, multi-turn follow-ups, abstention,
   and safe failure.
   Verify traces, metrics, and alerts, and exercise deployment rollback and
   corpus/index recovery. Use the [operational readiness runbook](docs/operational-readiness-runbook.md)
   for live failure drills. Use repeated cloud refreshes to measure the time
   from source change to activation, rebuild duration and cost, and recovery.
   Use those results to set freshness targets and decide which steps need
   automation. Record the deployed versions and live verification evidence
   before closing Phase 5.

**Goal:** operate a credible public system and communicate defensible
engineering conclusions.

## Deferred decisions

- production model and embedding providers;
- orchestration framework for bounded agentic retrieval;
- refresh cadence, freshness targets, and when to automate refresh steps;
- conditions that justify splitting Streamlit and FastAPI into separate ECS
  services;
- conditions that justify additional task count, Multi-AZ RDS, or other
  availability spending.

These decisions are made in the stage where evidence is available and the
choice becomes consequential.
