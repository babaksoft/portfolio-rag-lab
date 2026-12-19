# ADR-0009 — Defer required cloud verification to Phase 5

- **Status:** Accepted
- **Date:** 2026-12-19

## Context

Phase 0 deployed and verified the AWS/Terraform walking skeleton.
The [Phase 1 reviewer pilot](../stages/02-phase-1-deterministic-baseline-rag/IMPLEMENTATION.md#slice-6--live-database-and-index-preparation)
verified parts of the baseline with remaining live checks. Phase 2 produced a
reproducible benchmark that can run locally. Requiring a live release for each
retrieval milestone adds cloud reconstruction and operational work while the
serving configuration is still being evaluated.

## Decision

Use local verification and reproducible evaluation for ongoing development
through Phase 4. Live deployment and verification are optional during that
period. Each of Phases 3 and 4 includes one required infrastructure review
slice after its feature work. Review compatibility with the existing
AWS/Terraform setup, add minimal infrastructure for delivered features where
practical, verify what can be checked locally, and record the remaining work.

Use the final Phase 5 slices to complete the AWS deployment and verify it live.
Carry forward the Phase 1 pilot findings and pending checks, plus any gaps from
the two infrastructure reviews. Apply the existing deployment and
verification procedures when the system goes live, including the telemetry
readiness target in [ADR-0006](0006-instrument-rag-and-monitor-application-health.md)
and answer smoke checks in [ADR-0008](0008-serve-bounded-cited-baseline-answers.md).
The [master plan](../../PLAN.md#phase-5--comparative-routing-and-production-hardening)
defines the Phase 5 release outcome.

## Consequences

Retrieval work can proceed with comparable local evidence. Findings that
require AWS are recorded during the review slices and resolved in the final
deployment and verification work. Earlier live pilots can still inform that
work when their evidence is worth the effort.

## Alternatives considered

- Require a live release for every major milestone. This yields earlier AWS
  evidence and repeats deployment work while retrieval choices are still open.
- Review all infrastructure in Phase 5. This concentrates discovery and fixes
  in the final release window.
