# Phase 3 vector baseline appendix

This appendix accompanies the [generated evaluation report](report.md) for
the `phase3-baseline-01` run. The audit uses the [saved answers and
evidence](cases.jsonl), the [required-fact judgments](review.json), and the
[pinned corpus](../../releases/b970c4c8252e76d8df74770bac93b52c379a2f46b7a2bbf6b30673f53bb93cda/corpus/).
Report generation writes `report.md` and leaves this appendix in place.

## Required-fact coverage

| Scope | Covered | Expected | Coverage |
| --- | ---: | ---: | ---: |
| Returned answers | 58 | 87 | 66.7% |
| All answerable cases | 58 | 91 | 63.7% |

All 87 facts for the 22 returned answers were reviewed. The review preserves
the existing human judgments for those answers and fills in 48 judgments
against the saved answer text. Partial coverage counts as unfulfilled. Five
of the 22 answers covered every required fact. The all-answerable denominator
includes four unfulfilled facts from the false abstention on
`compare-dvc-and-mlflow-use`. The review file has entries only for returned
answers. All four expected abstentions were correct and had zero required facts.

### Evidence for unfulfilled facts

Mean sent-evidence coverage was 97.8% across 23 cases with expected ranges,
matching Recall@5 in each case. The sent excerpts supported all 29 unfulfilled
facts in returned answers. The table maps those facts to the supporting
passages in the pinned corpus. The intermediate Diabetes row count is
derivable from the supplied starting count and duplicate count. Its existing
judgment requires the answer to state the intermediate total. The Boardlight
Q11 answer gives the board counts but omits the fixture and source identifiers.

| Case | Unfulfilled facts | Support in sent excerpts (source ID and inclusive lines) |
| --- | --- | --- |
| chat-context-budget | 1, 4 | `chat-buddy-chat:6` |
| chat-summary-and-memory | 1, 2 | `chat-buddy-chat:9`, `chat-buddy-chat:12` |
| chat-memory-lifecycle | 2 | `chat-buddy-chat:12` |
| characters-evolution-acceptance | 2, 3, 4 | `chat-buddy-characters:9–11` |
| characters-evolution-replay-and-correction | 1 | `chat-buddy-characters:12` |
| diabetes-data-cleaning-and-splits | 1 | `diabetes-prediction-data-and-reproducibility:6` |
| diabetes-mode-switch-and-shap | 4 | `diabetes-prediction-local-inference-and-explainability:9` |
| diabetes-sagemaker-threshold-artifact | 1, 3 | `diabetes-prediction-sagemaker-script-mode:7`, `diabetes-prediction-sagemaker-script-mode:9` |
| celebrity-scratch-cnn-and-optimizer | 1, 5 | `celebrity-faces-scratch-cnn-and-optimizers:5`, `celebrity-faces-scratch-cnn-and-optimizers:7` |
| celebrity-framework-and-transfer-learning | 1 | `celebrity-faces-framework-comparison:6` |
| support-desk-boardlight-account-scope | 1, 3 | `support-desk-overview:5`, `support-desk-overview:9` |
| support-desk-lookup-and-abstention | 1 | `support-desk-answer-path-and-persistence:6` |
| support-desk-idempotency-and-linked-retry | 3, 5 | `support-desk-answer-path-and-persistence:12` |
| support-desk-boardlight-judge-disagreements | 1, 2, 3 | `support-desk-evaluation:7`, `support-desk-evaluation:9` |
| lab-current-answer-path-and-agentic-plan | 1 | `portfolio-rag-lab-overview:6` |
| lab-evaluation-retrieval-versus-generation | 2 | `portfolio-rag-lab-evaluation:10` |
| compare-phoenix-failure-traces | 1, 3, 4 | `support-desk-observability:6`, `portfolio-rag-lab-observability:6`, `portfolio-rag-lab-observability:9` |

On the false abstention, Diabetes facts 1 and 2 had support in
`diabetes-prediction-overview:7` and
`diabetes-prediction-data-and-reproducibility:11–12`. The expected Celebrity
Faces passage at `celebrity-faces-overview:7` was absent from the top five and
the sent context. Other Celebrity Faces excerpts mentioned MLflow logging,
but did not establish the DVC split or the TensorFlow autologging and
plot artifact required by facts 3 and 4.

### Hybrid retrieval decision

This baseline justifies a targeted hybrid experiment. Keep vector as the
reference and use the DVC and MLflow comparison to test whether shared exact
terms can recover the missing Celebrity Faces passage while preserving the
Diabetes evidence at top five. Hold generation fixed and check whether both
passages reach generation, the case returns a supported answer covering both
projects, and other cases preserve their evidence and outcomes. Confirm any
gain on a separate cross-project question before deciding whether to adopt
hybrid. The baseline offers limited evidence for a broad coverage gain because
29 of the 33 unfulfilled facts occurred in answers whose context already
contained support.
