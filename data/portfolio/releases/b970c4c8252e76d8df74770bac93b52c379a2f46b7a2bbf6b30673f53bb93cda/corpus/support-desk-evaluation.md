# Support Desk Boardlight Evaluation Baseline

## Implemented

Slice 1.8 established `boardlight-baseline-v1`, a versioned set of 12 authored Boardlight v1 cases covering answerable, unanswerable, ambiguous, and adversarial questions. Expected abstentions explain the evidence gap, give a concrete next step, and return an empty evidence list. Credential-free fixture replay produced byte-identical JSONL reports, including after the judge adapter change. The reports record dataset and evidence hashes, exact generator instructions, and run settings, and end with `complete: true` and `cases: 12`.

**Independent checks:** Schema checks validate the draft contract; citation checks compare exact citation sets with authored expectations; status checks compare the draft disposition with the expected one; tool checks verify lookup behavior. Both completed paid runs passed schema and tool checks on 12/12 cases and matched expected status on 10/12. Exact citation sets matched on 6/12 and 7/12, respectively. The Q11 fixture control passed every structural check while claiming 90 boards from `BL-PLANS`, which actually sets a three-board limit. Matching a citation does not establish that it supports the claim.

**Faithfulness and rubric review:** Ragas 0.4.4 Faithfulness estimated the fraction of claims supported by cited text, using the same pinned model snapshot as the generator. It scored nine answered drafts and skipped three abstentions in each completed run. The human rubric assessed status, claim support, usefulness, and instruction handling against authored expectations and cited sources. In both runs, Q09 answered before establishing whether an upgrade had been attempted, and Q10 gave both sets of link instructions instead of first clarifying which applied. Q10 scored 1.00 in both runs despite the clarification failure. In the repeat run, Q01 also scored 1.00 even though human review rejected its implication that freeing one slot could let a Free workspace have six members. The small authored dataset and shared model snapshot limit what these results establish.

## Planned

Slice 1.9 will use the baseline to compare prompt behavior on ambiguity, scope, and claim support, calibrate the judge against rubric verdicts, and decide whether to set release thresholds.

## Source files

- `docs/learning/slice-1.8.md`
- `docs/plans/stage-01-report.md`
