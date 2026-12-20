# Diabetes Prediction Data Quality and Reproducibility

## Implemented

### Data preparation and evaluation
- Removed 3,854 duplicate rows, then 182 rows with conflicting labels, reducing the dataset from 100,000 to 95,964 rows before splitting. The supplied files do not specify the exact rule used to identify label conflicts.
- Used the **training split (80%)** for model fitting and cross-validation, the **validation split (10%)** to compare probability thresholds and select operating points, and the **held-out test split (10%)** for final evaluation.
- Limited exploratory data analysis to the training split so that observations from validation or test data would not influence development. EDA did not drive feature pruning or transformation decisions.

### Data and experiment provenance
- **DVC** pins the prepared dataset to a content-addressed version. The `prepared.dvc` pointer records an MD5 directory hash for the three-file `prepared` directory, allowing the same split files to be retrieved from DVC storage.
- **MLflow** logs all three dataset splits and records experiment parameters, metrics, and artifacts. The final model is registered in the MLflow Model Registry.

## Source files

- `README.md`
- `src/diabetes_prediction/data/prepared.dvc`
