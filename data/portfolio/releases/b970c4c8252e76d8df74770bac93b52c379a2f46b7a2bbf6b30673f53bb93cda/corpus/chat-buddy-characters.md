# Chat Buddy Characters

## Implemented

## Characters continuity modes
Each continuity belongs to one identity and persona, starts from a user-reviewed relationship, and keeps its evolution isolated. **Ongoing** is one continuous, branchable conversation with a rolling summary and no extracted long-term memory. **Storyline** is a named sequence of scenes: users can retry, select alternatives, or branch in the latest scene, while branching from an older scene with later history requires a reviewed, independent fork. **Timeline** creates a day only when interaction begins, using the captured local timezone. Only the latest open day can be retried or branched; closed days are readable but immutable and cannot be forked. Storyline and Timeline have branch- and time-aware extracted memory. Timeline uses only the current day's transcript as short-term history, while eligible memory and evolution carry across days.

## From a selected turn to replay
1. **Reserve and propose.** After the visible reply is committed, `EvolutionEffectService.process` verifies that the persona reply directly follows its user message on the owning continuity's selected path. Archived continuities cannot evolve. The service reserves one idempotent effect per persona checkpoint and selects a bounded snapshot. `BaselineEvolutionStrategy.propose` translates structured provider output into typed commands, mapping one-based citations to exact turn references. Every command must cite the new turn; summaries are not final evidence. The strategy cannot write state.
2. **Validate atomically.** `EvolutionEvaluator` checks proposal provenance, scope, source, revisions, and evidence eligibility. `EvolutionProposalValidator` also checks bounds, duplicate targets, expected current values, intent, boundaries, legal transitions, thresholds, and persona-core compatibility. A valid empty proposal records no change; a failed validation rejects the whole proposal with a stable reason. The strict baseline counts two distinct cited turns for social status, ordinary romantic status, trust, or affection; one can meet the count for a dynamic change, explicit milestone, or adaptation, but the other checks still apply.
3. **Persist the decision.** `DbEvolutionRepository.complete` commits the terminal effect and, on acceptance, one immutable event per command and both projection caches in one transaction. Each event links to its effect and proposal and stores the typed change, rationale, exact evidence references, revisions, timestamp, and configuration provenance. Rejection or no change leaves the projections untouched; reprocessing a terminal checkpoint does not duplicate events.
4. **Replay selected evidence.** `EvolutionProjectionService` starts from the reviewed relationship and no adaptations, then replays accepted events in deterministic order. Every cited exchange must remain selected, so switching to a saved alternative can deactivate an event and switching back can restore its eligibility. As-of replay excludes later evidence; Timeline replay respects ordered days and settled closed-day history. A reviewed Storyline fork copies only evolution supported by copied history and remaps its evidence; a fresh continuity inherits none. The projections are rebuildable caches, not the source of truth.

## What changes and how to review it
Evolution can change qualitative social and romantic status, current dynamic, trust, affection, and explicit milestones, or add, replace, or remove continuity-specific persona behaviors. Friendship does not imply romance, temporary tension need not erase durable status, and major romantic milestones require explicit evidence. Platonic intent bars romantic evolution, user boundaries cannot be weakened by inference, and adaptations do not rewrite the authored persona or store factual memories.

On the continuity page, expand **Relationship evolution** to compare the starting and current state, inspect milestones and active adaptations, and read the exact user/persona exchanges behind an inference. The inspection service distinguishes selected evidence from an active interpretation and exposes rejected effects for diagnostics. On an active continuity, users can exclude, replace, or restore an interpretation. This appends a correction and rebuilds future context without editing the original event, transcript, or authored persona.

## Source files

- `README.md`
- `docs/decisions/010-relationship-evolution.md`
- `docs/decisions/035-use-replayable-evolution-events.md`
- `docs/decisions/036-version-evolution-experiments.md`
- `src/chat_buddy/characters/application/evolution_effect_service.py`
- `src/chat_buddy/characters/application/baseline_evolution_strategy.py`
- `src/chat_buddy/characters/application/evolution.py`
- `src/chat_buddy/characters/infrastructure/db/repositories/evolution_repository.py`
- `src/chat_buddy/characters/application/evolution_projection_service.py`
- `src/chat_buddy/characters/application/evolution_inspection_service.py`
