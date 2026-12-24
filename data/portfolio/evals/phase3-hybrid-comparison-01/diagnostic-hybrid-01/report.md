# Evaluation report

Index `a7dca16f6c66f2250d30c9a37dcd5e5c6f5df3beff6cbaa9b0fd07470b4b87b0` · 1 cases · 0 execution errors · Retrieval `hybrid` (top 5)

| Metric | Mean | Cases |
| --- | ---: | ---: |
| Recall@5 | 0.5 | 1 |
| Citation validity | 1.0 | 1 |
| Outcome accuracy | 1.0 | 1 |
| Faithfulness | 0.8888888888888888 | 1 |

Judge gpt-5.4-mini-2026-03-17 · Ragas 0.4.4 · 4096 max output tokens per request

Known answer-path cost subtotal: $0.00248713 (1/1 cases have complete estimates).

## Required-fact review input

Copy this JSON into a review file, then add judgments by case ID and fact number.

```json
{
  "schema_version": 1,
  "manifest_sha256": "c2a9c2e7d8088b950fdfe8de82ceea6faeebd20d31f04e3d95f6a6a74602569c",
  "dataset_sha256": "88732912df1f08cc1188e838dcffb44fd9ca7f22fbddd86a69bb6e3cb1037e48",
  "cases_sha256": "16228a91f5d5baadb49da995094687a713aa99e815163ee25550854284f98ac1",
  "cases": {}
}
```

## Cases

### diag-hybrid-final-draft-and-operating-mode

**Question** Support Desk and Diabetes Prediction both pair Streamlit with FastAPI. What does lookup&#95;references contribute to the Support Desk draft, and what changes when the Diabetes API switches a HistGradientBoosting prediction from balanced to triage?

- Expected answered. Observed answered.
- Recall 0.5 · citations pass · outcome match pass · Faithfulness 0.8888888888888888
- Latency (ms) · total 3877.66 · retrieval 1936.44 · generation 1941.1346439737827
- Tokens · query input 44 · generation input 1449 · generation output 311
- Estimated cost (USD) · total 0.00248713 · query 0.00000088 · generation 0.00248625

> In Support Desk, lookup&#95;references is the reference-lookup tool the agent uses to consult the authored boardlight-v1 pack, and it contributes source IDs and versions to the unreviewed draft; if evidence is insufficient, it instead returns an explicit evidence gap. &#91;3&#93;
>
> In the Diabetes API, switching HistGradientBoosting from balanced to triage changes only the decision threshold: balanced uses 0.8871, while triage uses 0.3631. That can change the predicted label for the same scored input, but it does not change the probability or its SHAP explanation. &#91;1&#93; &#91;2&#93;

Required facts: 3/4 judged facts covered · 4/4 reviewed.

1. **covered** — Support Desk's lookup&#95;references supplies the agent with versioned Boardlight v1 documentation for an unreviewed guidance draft with evidence.
2. **not covered** — The Diabetes API uses the same frozen HistGradientBoosting model in both modes.
3. **covered** — The probability threshold changes from 0.8871 in balanced mode to 0.3631 in triage mode.
4. **covered** — The threshold can change the predicted label for the same input while leaving the estimated probability and its SHAP explanation unchanged.
