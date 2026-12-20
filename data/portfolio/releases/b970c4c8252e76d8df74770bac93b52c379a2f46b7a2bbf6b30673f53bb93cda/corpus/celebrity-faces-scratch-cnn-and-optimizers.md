# Celebrity Faces Scratch CNN and Optimizer Comparison

## Implemented

**Scratch CNN baseline.** Two convolutional blocks with 32 and 64 filters fed global average pooling and a 64-unit dense head. With image augmentation and Adam, both training and validation loss decreased, but training converged slowly and validation accuracy fluctuated. The falling losses showed that the model was learning; the unstable validation accuracy made its generalization hard to trust, and performance remained below deployment needs.

**Optimizer comparison.** On a deeper 32 → 64 → 128 CNN, Adam learned fastest, converged most smoothly, and achieved the highest validation accuracy. RMSprop showed similar convergence but noisier validation behavior. SGD with 0.9 momentum learned substantially more slowly, needed more epochs, and had lower validation performance. Changing the optimizer improved convergence speed and validation behavior in these runs, but it did not overcome the difficulty of learning robust facial features from the dataset.

## Planned

Move to transfer learning with an ImageNet-pretrained feature extractor to obtain richer visual features rather than relying on optimizer changes alone.

## Source files

- `EXPERIMENTS.md`
- `src/celebrity_faces/mlflow/experiment1.py`
- `src/celebrity_faces/mlflow/experiment2.py`
