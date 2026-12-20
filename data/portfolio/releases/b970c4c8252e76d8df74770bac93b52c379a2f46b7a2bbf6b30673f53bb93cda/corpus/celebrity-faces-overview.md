# Celebrity Faces

## Implemented

The study tests how well CNNs trained from scratch can classify **10 celebrity identities** using 100 unconstrained photos per class, with about 800 images for training. The photos vary in pose, lighting, face scale, and framing, often with cluttered backgrounds. Experiments progressed from a small CNN baseline to optimizer comparisons, dropout and stronger augmentation, and a TensorFlow–PyTorch comparison. Training performance improved, but validation gains remained limited, suggesting that learning robust visual features from so little data was a bigger bottleneck than optimizer or framework choice.

DVC versions the prepared image data, including the 800-image training split. MLflow tracks training runs. The TensorFlow baseline uses autologging and saves its learning-curve plot as a run artifact.

## Planned

The next step is to test **transfer learning** with ImageNet-pretrained feature extractors.

## Source files

- `README.md`
- `EXPERIMENTS.md`
- `src/celebrity_faces/data/train.dvc`
- `src/celebrity_faces/mlflow/experiment1.py`
