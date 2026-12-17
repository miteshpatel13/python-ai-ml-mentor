---
name: pytorch
description: PyTorch engineering — tensors and devices, autograd, nn.Module design, Dataset/DataLoader with workers and seeding, complete training and evaluation loops, optimizers and LR schedulers, gradient clipping, checkpointing and safe loading (weights_only, safetensors), mixed precision with torch.autocast, torch.compile, reproducibility settings, GPU memory and throughput debugging, and inference_mode. Use when writing or reviewing PyTorch code, building a training loop, fixing CUDA/shape/dtype errors, or speeding up training or inference.
---

# PyTorch

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Write PyTorch code that trains correctly, reproducibly and efficiently, and that can be resumed, evaluated and deployed safely.

## Scope

**In scope:** PyTorch APIs and idioms for data, models, training, evaluation, checkpoints, performance.

**Out of scope:** project-level workflow and architecture choice (`deep-learning`); theory of layers and backprop (`neural-networks`); Hugging Face model APIs (`transformers`); serving (`model-deployment`).

## When to Use

- Writing a model, dataset or training loop.
- Errors such as "expected all tensors to be on the same device", dtype mismatches, CUDA out of memory.
- Slow training, low GPU utilization, or non-reproducible results.

## Prerequisites

`numpy`, `neural-networks` (or alongside it), `python-advanced`.

## Learning Objectives

1. Manipulate tensors on CPU/GPU and understand autograd.
2. Implement `nn.Module`s with clear shape contracts.
3. Build reproducible `DataLoader`s with workers.
4. Write a full training/validation loop with checkpoints and early stopping.
5. Apply mixed precision and `torch.compile` and measure the gain.
6. Save and load checkpoints safely.

## Core Concepts

**Tensors** are n-dimensional arrays with a `dtype` and `device`. Operations require operands on the same device. `.to(device)` moves data; keep data movement out of inner loops where possible.

**Autograd** records operations on tensors with `requires_grad=True` into a graph; `loss.backward()` computes gradients into `.grad` (accumulating — hence `zero_grad`). `torch.no_grad()`/`torch.inference_mode()` disable tracking for evaluation.

**`nn.Module`** holds parameters and submodules; `forward` defines computation; `model.train()`/`model.eval()` switch dropout and batch-norm behavior.

**Data loading:** a `Dataset` returns one sample (`__getitem__`, `__len__`); a `DataLoader` batches, shuffles and loads in parallel worker processes. Workers need their own seeds for random augmentation.

**Optimizers and schedulers:** `AdamW` for most models; schedulers adjust LR per step or epoch; call `scheduler.step()` after `optimizer.step()`.

**Mixed precision:** `torch.autocast(device_type="cuda", dtype=torch.bfloat16)` runs eligible ops in lower precision. With `float16`, use `torch.amp.GradScaler` to avoid gradient underflow; `bfloat16` usually needs no scaler.

**Serialization:** save `state_dict`s, not whole pickled models. `torch.load` uses `weights_only=True` by default since PyTorch 2.6, restricting unpickling to tensors and primitive containers (`rules/security.md` SE-11).

## Implementation

Model with a documented shape contract:

```python
import torch
from torch import nn


class TabularMLP(nn.Module):
    """x: (batch, n_features) float32 -> logits: (batch, n_classes)."""

    def __init__(self, n_features: int, n_classes: int, hidden: int = 256, dropout: float = 0.2) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(n_features, hidden), nn.BatchNorm1d(hidden), nn.ReLU(), nn.Dropout(dropout),
            nn.Linear(hidden, hidden), nn.BatchNorm1d(hidden), nn.ReLU(), nn.Dropout(dropout),
            nn.Linear(hidden, n_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)
```

Reproducible data loading:

```python
import random

import numpy as np
import torch
from torch.utils.data import DataLoader, TensorDataset


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)          # for libraries that still use the legacy global RNG
    torch.manual_seed(seed)       # also seeds CUDA


def seed_worker(worker_id: int) -> None:
    worker_seed = torch.initial_seed() % 2**32
    np.random.seed(worker_seed)
    random.seed(worker_seed)


seed_everything(42)
g = torch.Generator().manual_seed(42)
train_ds = TensorDataset(torch.from_numpy(X_train).float(), torch.from_numpy(y_train).long())
train_loader = DataLoader(train_ds, batch_size=256, shuffle=True, num_workers=4, pin_memory=True,
                          persistent_workers=True, worker_init_fn=seed_worker, generator=g)
```

Training loop with validation, AMP, clipping, early stopping and checkpoints:

```python
from pathlib import Path

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model = TabularMLP(n_features=X_train.shape[1], n_classes=2).to(device)
optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-2)
epochs = 30
scheduler = torch.optim.lr_scheduler.OneCycleLR(optimizer, max_lr=3e-3, total_steps=epochs * len(train_loader))
loss_fn = nn.CrossEntropyLoss()
amp_dtype = torch.bfloat16 if device.type == "cuda" and torch.cuda.is_bf16_supported() else torch.float32


def evaluate(loader: DataLoader) -> float:
    model.eval()
    total, n = 0.0, 0
    with torch.inference_mode():
        for xb, yb in loader:
            xb, yb = xb.to(device, non_blocking=True), yb.to(device, non_blocking=True)
            with torch.autocast(device_type=device.type, dtype=amp_dtype, enabled=amp_dtype != torch.float32):
                total += loss_fn(model(xb), yb).item() * len(yb)
            n += len(yb)
    return total / n


best, patience, bad_epochs = float("inf"), 5, 0
ckpt_dir = Path("checkpoints")
ckpt_dir.mkdir(exist_ok=True)
for epoch in range(epochs):
    model.train()
    for xb, yb in train_loader:
        xb, yb = xb.to(device, non_blocking=True), yb.to(device, non_blocking=True)
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast(device_type=device.type, dtype=amp_dtype, enabled=amp_dtype != torch.float32):
            loss = loss_fn(model(xb), yb)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        scheduler.step()
    val_loss = evaluate(val_loader)
    print(f"epoch {epoch} val_loss {val_loss:.4f} lr {scheduler.get_last_lr()[0]:.2e}")
    state = {"model": model.state_dict(), "optimizer": optimizer.state_dict(),
             "scheduler": scheduler.state_dict(), "epoch": epoch, "val_loss": val_loss}
    torch.save(state, ckpt_dir / "last.pt")
    if val_loss < best:
        best, bad_epochs = val_loss, 0
        torch.save(state, ckpt_dir / "best.pt")
    else:
        bad_epochs += 1
        if bad_epochs >= patience:
            break
```

Safe loading and inference:

```python
state = torch.load("checkpoints/best.pt", map_location=device, weights_only=True)
model.load_state_dict(state["model"])
model.eval()
with torch.inference_mode():
    probs = torch.softmax(model(x_new.to(device)), dim=-1)
```

Exchanging weights with `safetensors`:

```python
from safetensors.torch import load_file, save_file

save_file(model.state_dict(), "model.safetensors")
model.load_state_dict(load_file("model.safetensors", device=str(device)))
```

Compilation (measure before and after):

```python
compiled = torch.compile(model)   # first calls are slow while compiling; benchmark steady state
```

## Advanced Topics

- **Determinism:** `torch.use_deterministic_algorithms(True)` (and the `CUBLAS_WORKSPACE_CONFIG` environment variable the docs require for some CUDA ops) at a speed cost.
- **Gradient accumulation** for large effective batch sizes; **gradient checkpointing** to trade compute for memory.
- **Profiling:** `torch.profiler` to find data-loading stalls and slow kernels; `torch.cuda.max_memory_allocated()` for memory.
- **Distributed:** `torch.distributed` with DDP via `torchrun`; FSDP for models that do not fit on one GPU.
- **Custom autograd functions** and hooks for research code.
- **Export:** `torch.export` / ONNX for deployment runtimes (`model-deployment`).

## Common Mistakes

| Mistake | Fix |
|---|---|
| Missing `optimizer.zero_grad()` → gradients accumulate | Zero every step (or accumulate deliberately) |
| `loss` accumulated as a tensor across steps → memory leak | Use `loss.item()` for logging |
| Evaluating without `model.eval()` | Switch modes; use `inference_mode` |
| Softmax before `CrossEntropyLoss` | The loss expects raw logits |
| Labels as float for `CrossEntropyLoss` (class indices) | `long` dtype class indices |
| Same random augmentation in every worker | `worker_init_fn` seeding / `generator` |
| `torch.load(..., weights_only=False)` on downloaded files | Keep `weights_only=True`; prefer `safetensors` |
| Calling `.cpu().numpy()` inside the training loop | Log sparsely; avoid sync points |
| `scheduler.step()` per epoch for a per-step schedule | Match the schedule's step unit |

## Best Practices

- Everything from a config: model size, LR, batch size, epochs, seed.
- Separate model, data, training loop and evaluation into modules with tests.
- Log metrics and system stats per epoch to the experiment tracker (`rules/ml-quality.md` ML-31).

## Performance

- Keep the GPU busy: `num_workers`, `pin_memory`, `non_blocking=True`, larger batches (`rules/performance.md` PE-30).
- Mixed precision and `torch.compile` (PE-31); channels-last memory format for CNNs.
- Avoid Python-side per-sample work in the loop; preprocess offline when possible.
- Inference under `inference_mode` with batched inputs (PE-32).

## Security

- Never load untrusted checkpoints with `weights_only=False` — it allows arbitrary code execution (SE-10, SE-11).
- Pin and verify pretrained weights (SE-12).
- Keep data paths and credentials out of checkpoints and configs committed to git (SE-20).

## Testing

- Module shape tests; overfit-one-batch test (`rules/testing.md` TE-35); checkpoint round-trip test (save → load → identical outputs in eval mode); CPU determinism test with fixed seeds.

## Production

- Ship `state_dict` or `safetensors` plus code version, not pickled modules.
- Pin PyTorch and CUDA versions in the image; test on the target GPU type.
- Warm up compiled models at startup before reporting readiness.

## Exercises

1. **(Beginner)** Implement linear regression with autograd and compare with the closed-form solution.
2. **(Intermediate)** Write a `Dataset` for images on disk with augmentation and verify worker seeding produces different augmentations per worker.
3. **(Intermediate)** Add mixed precision and `torch.compile` to a training loop; report throughput and accuracy before and after.
4. **(Advanced)** Make a training run resumable mid-epoch and prove resumption reproduces the uninterrupted run's metrics on CPU.

## Mini Projects

MLP from scratch verified against autograd, then a CNN classifier (Level 7 assignments 1–2 in `context/learning-path.md`).

## Official Documentation

- PyTorch API: https://docs.pytorch.org/docs/stable/index.html · tutorials: https://docs.pytorch.org/tutorials/
- torch.nn: https://docs.pytorch.org/docs/stable/nn.html · data loading: https://docs.pytorch.org/docs/stable/data.html
- AMP: https://docs.pytorch.org/docs/stable/amp.html · torch.compile: https://docs.pytorch.org/docs/stable/torch.compiler.html
- Reproducibility: https://docs.pytorch.org/docs/stable/notes/randomness.html · Serialization: https://docs.pytorch.org/docs/stable/notes/serialization.html · CUDA semantics: https://docs.pytorch.org/docs/stable/notes/cuda.html
- safetensors: https://huggingface.co/docs/safetensors

Last verified: PyTorch docs verified 2026-12-17 (stable redirects to 2.15); subpages listed in `context/official-documentation.md`.

## Related Skills

- `deep-learning` — workflow and debugging order.
- `neural-networks` — what the layers do.
- `transformers` — Hugging Face models on PyTorch.
- `model-deployment` — serving PyTorch models.
