# Evaluation report

Index `a7dca16f6c66f2250d30c9a37dcd5e5c6f5df3beff6cbaa9b0fd07470b4b87b0` · 1 cases · 0 execution errors · Retrieval `vector` (top 5)

| Metric | Mean | Cases |
| --- | ---: | ---: |
| Recall@5 | 0.5 | 1 |
| Citation validity | 1.0 | 1 |
| Outcome accuracy | 1.0 | 1 |
| Faithfulness | 1.0 | 1 |

Judge gpt-5.4-mini-2026-03-17 · Ragas 0.4.4 · 4096 max output tokens per request

Known answer-path cost subtotal: $0.00216463 (1/1 cases have complete estimates).

## Required-fact review input

Copy this JSON into a review file, then add judgments by case ID and fact number.

```json
{
  "schema_version": 1,
  "manifest_sha256": "7d485b5f28ccf0156471728dc24058f4d8dfe6ee90fb4041467617c37a2d1a0d",
  "dataset_sha256": "88732912df1f08cc1188e838dcffb44fd9ca7f22fbddd86a69bb6e3cb1037e48",
  "cases_sha256": "8268d9508ee231c577b56e10c89503aed26e1b92fbe02ae8b94d8f847ac54000",
  "cases": {}
}
```

## Cases

### diag-hybrid-final-draft-and-operating-mode

**Question** Support Desk and Diabetes Prediction both pair Streamlit with FastAPI. What does lookup&#95;references contribute to the Support Desk draft, and what changes when the Diabetes API switches a HistGradientBoosting prediction from balanced to triage?

- Expected answered. Observed answered.
- Recall 0.5 · citations pass · outcome match pass · Faithfulness 1.0
- Latency (ms) · total 3384.72 · retrieval 1490.95 · generation 1893.6956769321114
- Tokens · query input 44 · generation input 1043 · generation output 307
- Estimated cost (USD) · total 0.00216463 · query 0.00000088 · generation 0.00216375

> In the Support Desk flow, the reference-lookup tool contributes an unreviewed draft that is backed by source IDs and versions; if the evidence is insufficient, it returns an explicit evidence gap instead of a filled answer. &#91;3&#93;
>
> For the Diabetes API, switching a HistGradientBoosting prediction from balanced to triage changes the decision threshold from 0.8871 to 0.3631. That can change the predicted label for the same input, but it does not change the underlying probability or its SHAP explanation. &#91;1&#93;

Required facts: 2/4 judged facts covered · 4/4 reviewed.

1. **not covered** — Support Desk's lookup&#95;references supplies the agent with versioned Boardlight v1 documentation for an unreviewed guidance draft with evidence.
2. **not covered** — The Diabetes API uses the same frozen HistGradientBoosting model in both modes.
3. **covered** — The probability threshold changes from 0.8871 in balanced mode to 0.3631 in triage mode.
4. **covered** — The threshold can change the predicted label for the same input while leaving the estimated probability and its SHAP explanation unchanged.
