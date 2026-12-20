# Celebrity Faces Framework Comparison and Transfer Learning Decision

## Implemented

### Experiment 4 — TensorFlow vs. PyTorch
Reimplemented Experiment 3’s best TensorFlow configuration in PyTorch, retaining the scratch CNN, 0.3 dropout, stronger augmentation, and the configured batch and image sizes. PyTorch Lightning handled training on one CUDA GPU for 30 epochs with Adam at a learning rate of `3e-4`. The run logged its learning curves to MLflow.

The TensorFlow and PyTorch runs showed similar learning curves and reached comparable performance, suggesting that framework choice was not the bottleneck. Across the scratch experiments, training performance improved more than validation performance. With roughly 800 training images and substantial variation in pose, face scale, framing, and background, the results pointed to limited feature learning rather than a framework or optimizer problem.

## Planned

### Next experiment — Transfer learning
Test an ImageNet-pretrained backbone as a feature extractor and train a 10-class classifier on top. Compare validation performance with the scratch baseline to see whether pretrained low- and mid-level visual features generalize better with the same limited labeled data.

## Source files

- `src/celebrity_faces/mlflow/experiment4.py`
- `EXPERIMENTS.md`
- `README.md`
