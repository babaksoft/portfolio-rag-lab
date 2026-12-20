# Diabetes Prediction

## Implemented

An end-to-end binary classification demo using Kaggle’s Diabetes Prediction dataset: 100,000 tabular records with eight numerical, categorical, and binary inputs and a diabetes label. Removing duplicates and conflicting labels left 95,964 records for an 80/10/10 train/validation/test split.

The workflow used training-only exploratory analysis and cross-validation, tuned shortlisted models on PR-AUC, and selected two decision thresholds on the validation set for a single HistGradientBoosting model. DVC versions the data splits, while MLflow tracks experiments and registers the final model. For local inference, Docker Compose runs FastAPI and Streamlit; the API loads a frozen model artifact exported from MLflow and selects the operating mode via a query parameter.

The triage policy prioritizes recall for early screening. The balanced policy uses a higher cutoff for follow-up assessment. Both met their respective targets on the held-out test split. These results describe the project benchmark.

## Planned

Add monitoring with Prometheus and Grafana.

## Source files

- `README.md`
