---
name: deep-learning
description: The deep learning workflow (curriculum Level 7) — when deep learning is justified, choosing architectures by data type (MLP, CNN, RNN/LSTM/GRU, transformers), transfer learning from pinned pretrained checkpoints, data pipelines and augmentation, training recipes (optimizers, schedules, regularization, early stopping), debugging non-converging training, GPU computing and mixed precision, TensorFlow/Keras fundamentals for reading other codebases, and evaluation against non-deep baselines. Use when planning or reviewing a neural network project, or when training does not work.
---

# Deep Learning Workflow

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Run neural network projects in an order that gets a correct model quickly: justify, baseline, start from pretrained weights, verify the data, prove the training loop can learn, then scale and tune. Governed by `rules/ml-quality.md`.

## Scope

**In scope:** project workflow, architecture choice, transfer learning, training recipes, debugging, GPU usage, TensorFlow/Keras orientation.

**Out of scope:** PyTorch API details (`pytorch`); neuron-level mechanics and backprop (`neural-networks`); transformer internals (`transformers`); LLM applications (`generative-ai`); serving (`model-deployment`).

## When to Use

- Images, audio, raw text, sequences, or very large datasets.
- Training loss not decreasing, NaN losses, or validation far worse than training.
- Planning GPU needs.

## Prerequisites

`machine-learning`, `mathematics-for-ml`, `numpy`; `pytorch` alongside.

## Learning Objectives

1. Decide whether deep learning is justified and set a non-deep baseline.
2. Select an architecture family and pretrained checkpoint for the data.
3. Apply a standard training recipe and the sanity checks that catch most bugs.
4. Diagnose over/underfitting and optimization problems from curves.
5. Use GPUs efficiently and measure throughput.
6. Read a TensorFlow/Keras training script and map it to PyTorch concepts.

## Core Concepts

**When deep learning wins:** unstructured inputs (images, audio, text), very large data, multimodal problems, or when pretrained representations transfer. On ordinary tabular data, gradient boosting usually matches or beats neural networks with less effort.

**Architecture by data:**
| Data | Start with |
|---|---|
| Images | Pretrained CNN (ResNet/EfficientNet family) or vision transformer, fine-tuned |
| Text classification/extraction | Pretrained transformer encoder (`transformers`) |
| Time series | Gradient boosting on lag features first; then 1D CNN, LSTM/GRU or temporal transformers for many related series |
| Tabular | Gradient boosting; MLP only with evidence |
| Audio | Pretrained audio models over spectrograms/waveforms |

**Transfer learning:** reuse a model pretrained on large data, replace the head, fine-tune (often freezing early layers first). Pin the checkpoint revision and prefer `safetensors` weights (`rules/security.md` SE-11, SE-12).

**Training recipe:** AdamW with weight decay; learning rate found by a short sweep; warmup then cosine or linear decay (especially for transformers); batch size as large as memory allows with LR adjusted; early stopping on validation; data augmentation as the main regularizer for vision; dropout and normalization layers per architecture.

**Debugging order (Karpathy-style recipe):** look at data → check initial loss → overfit one batch → check gradients → train small → scale up. Most failures are data or loop bugs, not architecture.

**Curves:** training loss flat → LR too low/high, bug, or frozen layers. Training ↓ validation ↑ → overfitting (augmentation, regularization, more data, early stopping). Both high → underfitting (bigger model, longer training, better features).

**GPU computing:** GPUs parallelize tensor operations; utilization is usually limited by data loading or small batches. Mixed precision (bf16/fp16) speeds up training and halves activation memory on supported hardware.

**TensorFlow/Keras orientation:** `keras.Model` + `model.compile(optimizer, loss, metrics)` + `model.fit(dataset, validation_data, callbacks)` correspond to a PyTorch module, optimizer and training loop; `tf.data` corresponds to `Dataset`/`DataLoader`; callbacks such as `EarlyStopping` and `ModelCheckpoint` map to loop logic.

## Implementation

A complete minimal PyTorch training skeleton with sanity checks is in `pytorch`. The workflow around it:

```python
# 1) Sanity: expected initial loss for C-class cross-entropy with a fresh head ≈ ln(C)
import math

import torch

C = 10
xb, yb = next(iter(train_loader))
xb, yb = xb[:16].to(device), yb[:16].to(device)
with torch.no_grad():
    loss0 = torch.nn.functional.cross_entropy(model(xb), yb)
print(f"initial loss {loss0.item():.3f} vs expected {math.log(C):.3f}")

# 2) Overfit that single small batch: loss should approach 0 within a few hundred steps
opt = torch.optim.AdamW(model.parameters(), lr=1e-3)
model.train()
for step in range(300):
    opt.zero_grad(set_to_none=True)
    loss = torch.nn.functional.cross_entropy(model(xb), yb)
    loss.backward()
    opt.step()
assert loss.item() < 0.05, "cannot overfit one batch: check labels, loss, model output shape, or LR"
```

Transfer learning for images with torchvision (pinned weights enum, frozen backbone first):

```python
import torch
from torch import nn
from torchvision import models

weights = models.ResNet50_Weights.IMAGENET1K_V2
model = models.resnet50(weights=weights)
for p in model.parameters():
    p.requires_grad = False
model.fc = nn.Linear(model.fc.in_features, num_classes)   # new head, trainable
preprocess = weights.transforms()                            # the normalization the weights expect
```

Gradual unfreezing after the head converges:

```python
for name, p in model.named_parameters():
    p.requires_grad = name.startswith(("layer4", "fc"))
optimizer = torch.optim.AdamW([
    {"params": model.layer4.parameters(), "lr": 1e-4},
    {"params": model.fc.parameters(), "lr": 1e-3},
], weight_decay=0.01)
```

The same model shape in Keras, for reading TensorFlow code:

```python
import keras

inputs = keras.Input(shape=(224, 224, 3))
backbone = keras.applications.ResNet50(include_top=False, weights="imagenet", pooling="avg")
backbone.trainable = False
outputs = keras.layers.Dense(10, activation="softmax")(backbone(inputs, training=False))
model = keras.Model(inputs, outputs)
model.compile(optimizer=keras.optimizers.AdamW(1e-3), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
# model.fit(train_ds, validation_data=val_ds, epochs=10,
#           callbacks=[keras.callbacks.EarlyStopping(patience=3, restore_best_weights=True)])
```

## Advanced Topics

- **Learning-rate range test** and one-cycle schedules.
- **Regularization:** label smoothing, mixup/cutmix, stochastic depth.
- **Class imbalance:** weighted loss, focal loss, balanced sampling.
- **Distributed training:** DDP, FSDP; gradient accumulation to emulate large batches on small GPUs.
- **Self-supervised pretraining** when labels are scarce but raw data is plentiful.
- **Model compression:** distillation, pruning, quantization for deployment (`model-deployment`).

## Common Mistakes

| Mistake | Fix |
|---|---|
| Deep learning on small tabular data without a baseline | Gradient boosting baseline first (`rules/ml-quality.md` ML-20) |
| Training from scratch when pretrained weights exist | Transfer learning |
| Wrong normalization for pretrained weights | Use the weights' own transforms |
| Augmentation applied to validation/test data | Augment training only |
| Skipping the overfit-one-batch test | Run it before long training (`rules/testing.md` TE-35) |
| Evaluating in training mode (dropout/batchnorm active) | `model.eval()` + `torch.inference_mode()` |
| Near-duplicate images across splits | Deduplicate by hash/embedding before splitting (ML-13) |
| Tuning on the test set | Validation set only (ML-10) |

## Best Practices

- Config-driven, scripted training runs with tracked parameters, seeds and metrics (ML-30, ML-31).
- Change one thing at a time and keep a run log.
- Save best and last checkpoints with optimizer and scheduler state for resumption.

## Performance

- Measure samples/second and GPU utilization first; fix input pipelines before buying hardware (`rules/performance.md` PE-30).
- Mixed precision and `torch.compile` typically give large speed-ups on modern GPUs; verify accuracy is unchanged (PE-31).

## Security

- Download pretrained weights only from trusted sources, pinned and hash-verified; load with `weights_only=True` or `safetensors` (SE-11, SE-12).
- Check dataset and model licenses before commercial use.
- Models exposed to adversaries can be fooled by adversarial examples; evaluate robustness where it matters (`ai-security`).

## Testing

- Shape tests for modules, overfit-one-batch test, determinism test on CPU with fixed seeds, and evaluation-mode tests (outputs identical across calls).

## Production

- Export or package the model with its preprocessing; record framework, CUDA and driver versions.
- Measure inference latency and memory on target hardware before committing to an architecture (ML-53).

## Exercises

1. **(Beginner)** Explain why the initial loss for 10 balanced classes should be about 2.30.
2. **(Intermediate)** Fine-tune a pretrained ResNet on a small image dataset with a frozen then unfrozen schedule; plot curves.
3. **(Intermediate)** Break a working training loop in three ways (no `zero_grad`, wrong label dtype, eval mode during training) and diagnose each from symptoms.
4. **(Advanced)** Compare LSTM, 1D CNN and gradient boosting on a forecasting task with backtesting; justify the winner.

## Mini Projects

Demand forecasting with a neural model compared to boosting (`context/projects/advanced.md`, A1); CNN image classifier (Level 7 assignment 2).

## Official Documentation

- PyTorch: https://docs.pytorch.org/ · tutorials: https://docs.pytorch.org/tutorials/
- Mixed precision: https://docs.pytorch.org/docs/stable/amp.html · Reproducibility: https://docs.pytorch.org/docs/stable/notes/randomness.html
- TensorFlow guide: https://www.tensorflow.org/guide · Keras: https://keras.io/
- Hugging Face: https://huggingface.co/docs · safetensors: https://huggingface.co/docs/safetensors

Last verified: PyTorch, TensorFlow and Hugging Face roots verified 2026-12-17; others listed in `context/official-documentation.md`.

## Related Skills

- `pytorch` — the code.
- `neural-networks` — the mechanics.
- `transformers` — attention-based models.
- `model-deployment` — serving trained networks.
