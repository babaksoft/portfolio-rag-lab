# Diabetes Prediction Model Selection and Operating Thresholds

## Implemented

### Baseline and model selection
Gaussian Naive Bayes established a high-recall baseline in stratified 10-fold cross-validation on the training set: recall **0.9684 ± 0.0066**, precision **0.1871 ± 0.0022**, and F1 **0.3136 ± 0.0031**. It did not support the triage policy on validation, and its balanced validation F1 of **0.5543** fell short of the target.

Logistic Regression and HistGradientBoosting were tuned using PR-AUC, which evaluates precision–recall performance across thresholds and is suited to class imbalance. HistGradientBoosting achieved the higher tuned PR-AUC (**0.8928** vs. **0.8242**) and was selected because it also delivered higher triage precision at the same validation recall (**0.3967** vs. **0.3073** at **0.9607** recall) and higher balanced F1 (**0.8256** vs. **0.7502**).

### Validation-selected thresholds and held-out test results
| Policy | Acceptance criteria | Threshold selected on validation | Validation metrics | Held-out test metrics at that threshold |
|---|---|---:|---|---|
| Triage | Recall ≥ 0.96 and precision ≥ 0.25 | 0.3631 | Recall 0.9607; precision 0.3967 | Recall 0.9607; precision 0.4024; F1 0.5672 |
| Balanced | F1 ≥ 0.68 | 0.8871 | F1 0.8256 | Recall 0.6663; precision 0.9756; F1 0.7918 |

Both policies met their respective criteria on the held-out test set using the thresholds selected on validation.

## Source files

- `README.md`
