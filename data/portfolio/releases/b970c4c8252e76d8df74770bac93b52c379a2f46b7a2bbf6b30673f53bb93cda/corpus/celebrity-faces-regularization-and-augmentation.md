# Celebrity Faces Regularization and Augmentation

## Implemented

### Experiment 3 — Regularization

Compared four configurations of the same 32→64→128 CNN: baseline, 0.3 dropout in the classifier head, stronger augmentation via random sharpness, and both together. Each ran for 30 epochs with Adam at a learning rate of 3e-4.

- **Dropout alone** reduced overfitting and narrowed the training–validation gap. No separate effect on training difficulty was reported.
- **Stronger augmentation alone** made training harder, delayed overfitting, and improved robustness.
- **Dropout and stronger augmentation together** gave the best reported balance between learning and generalization, though the model still struggled to learn useful visual features from the dataset.

## Source files

- `EXPERIMENTS.md`
- `src/celebrity_faces/mlflow/experiment3.py`
