# Diabetes Prediction SageMaker Script Mode

## Implemented

### SageMaker training, evaluation, and inference

- **Training (`sm_train.py`):** `train.py` configures a SageMaker scikit-learn training job (framework `1.4-2`) with separate S3 train and validation channels. The entry point combines both splits, fits a preprocessing pipeline and a `HistGradientBoostingClassifier`, and writes `model.joblib`, `metadata.json`, and `thresholds.json` to the model directory. The thresholds are fixed in code, not tuned by the training job: `triage` is `0.3631` and `balanced` is `0.8871`.
- **Evaluation (`sm_evaluate.py`):** `evaluate.py` configures a SageMaker Processing job that reads held-out `test.csv` and a model archive from the configured S3 path `models/model.tar.gz`. The entry point loads the pipeline, metadata, and thresholds from the archive. It writes precision, recall, F1, and the cutoff for each mode to `evaluation.json`, along with the model version, and generates per-mode confusion matrices plus ROC and precision–recall plots.
- **Inference (`sm_inference.py`):** `deploy.py` configures a SageMaker endpoint using the archive at the same S3 path. The inference entry point loads `model.joblib` and `thresholds.json` together. It parses a JSON request, uses the first row’s `mode` (`triage` or `balanced`) to select one cutoff for the batch, and applies it to the positive-class probabilities from the same trained pipeline. The JSON response includes the mode, threshold, binary predictions, and probabilities rounded to six decimal places. At the exact cutoff, inference predicts positive (`>=`), but evaluation does not (`>`).

The training launcher reports the job’s artifact URI, but the supplied code does not show that artifact being copied to the fixed S3 path used by evaluation and deployment. The sources establish the checked-in configuration and behavior, not that cloud jobs ran successfully or that an endpoint is live.

## Source files

- `src/diabetes_prediction/aws/train.py`
- `src/diabetes_prediction/aws/sm_train.py`
- `src/diabetes_prediction/aws/evaluate.py`
- `src/diabetes_prediction/aws/sm_evaluate.py`
- `src/diabetes_prediction/aws/deploy.py`
- `src/diabetes_prediction/aws/sm_inference.py`
