# Diabetes Prediction Local Inference and Explainability

## Implemented

Docker Compose runs **FastAPI** for inference on port `8000` and **Streamlit** for the user interface on port `8501`. Both services share a bridge network, and Compose starts the API before the UI.

FastAPI serves a frozen **HistGradientBoosting** model artifact exported from MLflow. A query parameter selects the operating mode, not a different model: **triage** uses a probability threshold of `0.3631` for high-recall screening, while **balanced** uses `0.8871` for follow-up assessment.

**SHAP** attributes the model’s estimated probability to features after the fitted training preprocessing: one-hot encoded categorical columns and standardized numerical features. For the same input, switching modes can change the predicted label, but it changes neither the probability nor its SHAP explanation—the threshold is applied after scoring.

## Source files

- `README.md`
- `docker-compose.yml`
