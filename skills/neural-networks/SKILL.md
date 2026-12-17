---
name: neural-networks
description: How neural networks work — artificial neurons and perceptrons, activation functions, forward propagation, loss functions, backpropagation and the computational graph, initialization, optimizers (SGD, momentum, Adam/AdamW), normalization, dropout and regularization, vanishing/exploding gradients, CNNs (convolution, pooling, receptive fields), RNNs, LSTM and GRU, and the attention mechanism, implemented from scratch in NumPy and then in PyTorch. Use when learning or explaining neural network mechanics, choosing layers and activations, or diagnosing gradient problems.
---

# Neural Networks

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Build a working mental model of what happens inside a network — so architecture choices, hyperparameters and training failures make sense instead of being folklore. This skill underpins `deep-learning` and `transformers`; it follows `rules/ml-quality.md` when examples train real models.

## Scope

**In scope:** neurons, activations, forward/backward passes, losses, initialization, optimizers, normalization, regularization, CNN/RNN/LSTM/GRU and attention mechanics.

**Out of scope:** PyTorch engineering (`pytorch`); full transformer architecture (`transformers`); project workflow (`deep-learning`).

## When to Use

- Learning Level 7 fundamentals.
- "Why ReLU?", "what does batch norm do?", "why does my RNN forget?".
- Gradients vanish, explode or produce NaN.

## Prerequisites

`mathematics-for-ml` (chain rule, gradients), `numpy`.

## Learning Objectives

1. Implement forward and backward passes of an MLP in NumPy and verify against autograd.
2. Choose activations, losses and output layers for regression, binary and multi-class tasks.
3. Explain initialization, normalization and why gradients vanish or explode.
4. Explain convolution, pooling and receptive fields.
5. Explain how LSTM/GRU gates address vanishing gradients.
6. Compute scaled dot-product attention by hand.

## Core Concepts

**Neuron:** output = activation(w·x + b). A **perceptron** uses a step function and can only separate linearly separable classes (it cannot learn XOR). Stacking layers with non-linear activations makes networks universal function approximators.

**Activations:** ReLU (fast, sparse; can "die" for negative inputs), Leaky ReLU/GELU/SiLU (smooth alternatives used in modern networks), sigmoid (output probabilities for binary tasks; saturates), tanh (zero-centered; saturates), softmax (multi-class probabilities over logits).

**Output layer and loss pairing:**
| Task | Output | Loss |
|---|---|---|
| Regression | Linear | MSE / MAE / Huber |
| Binary | 1 logit | `BCEWithLogitsLoss` (sigmoid inside, stable) |
| Multi-class | C logits | `CrossEntropyLoss` (softmax inside) |
| Multi-label | C logits | `BCEWithLogitsLoss` |

**Forward propagation** computes layer by layer; **backpropagation** applies the chain rule from the loss backwards, computing ∂L/∂W for every layer while reusing intermediate activations stored during the forward pass.

**Initialization:** weights too small → signals shrink layer by layer; too large → explode. He initialization (for ReLU) and Xavier/Glorot (for tanh) keep variance stable.

**Vanishing/exploding gradients:** repeated multiplication by Jacobians with norms < 1 or > 1 across many layers or time steps. Remedies: ReLU-family activations, good initialization, residual connections, normalization, gradient clipping, gated RNNs.

**Normalization:** batch norm normalizes per feature across the batch (CNNs); layer norm normalizes per sample across features (transformers, RNNs). Both stabilize and speed up training.

**Regularization:** weight decay, dropout (randomly zeroing activations during training), data augmentation, early stopping.

**Optimizers:** SGD follows the gradient; momentum accumulates velocity; Adam adapts per-parameter steps using running moments; AdamW decouples weight decay (preferred).

**CNNs:** convolutions slide small learned filters over the input, sharing weights across positions (translation equivariance, few parameters); pooling/striding downsample; stacked layers grow the receptive field from edges to textures to objects.

**RNNs** process sequences step by step with a hidden state; gradients through many steps vanish. **LSTM** adds a cell state with input, forget and output gates; **GRU** simplifies to update and reset gates. Both preserve information over longer spans.

**Attention:** each position forms a query, compares it with all keys (dot products scaled by √d), turns scores into weights with softmax, and takes the weighted sum of values. It connects any two positions in one step — the basis of transformers.

## Implementation

Two-layer MLP with manual backprop, checked against PyTorch:

```python
import numpy as np
import torch

rng = np.random.default_rng(0)
X = rng.normal(size=(64, 3)).astype(np.float64)
y = (X[:, 0] * X[:, 1] > 0).astype(np.float64).reshape(-1, 1)          # non-linear target

W1 = rng.normal(scale=np.sqrt(2 / 3), size=(3, 16)); b1 = np.zeros(16)   # He init
W2 = rng.normal(scale=np.sqrt(2 / 16), size=(16, 1)); b2 = np.zeros(1)

def forward_backward(X: np.ndarray, y: np.ndarray):
    z1 = X @ W1 + b1
    a1 = np.maximum(z1, 0)                      # ReLU
    z2 = a1 @ W2 + b2                           # logit
    p = 1 / (1 + np.exp(-z2))
    loss = np.mean(np.logaddexp(0, z2) - y * z2)
    dz2 = (p - y) / len(X)                      # dL/dz2 for sigmoid + BCE
    dW2, db2 = a1.T @ dz2, dz2.sum(axis=0)
    da1 = dz2 @ W2.T
    dz1 = da1 * (z1 > 0)
    dW1, db1 = X.T @ dz1, dz1.sum(axis=0)
    return loss, (dW1, db1, dW2, db2)

loss, grads = forward_backward(X, y)

# verify with autograd
tW1, tb1, tW2, tb2 = (torch.tensor(a, requires_grad=True) for a in (W1, b1, W2, b2))
tz2 = torch.relu(torch.tensor(X) @ tW1 + tb1) @ tW2 + tb2
tloss = torch.nn.functional.binary_cross_entropy_with_logits(tz2, torch.tensor(y))
tloss.backward()
for mine, auto in zip(grads, (tW1.grad, tb1.grad, tW2.grad, tb2.grad)):
    np.testing.assert_allclose(mine, auto.numpy(), rtol=1e-6, atol=1e-9)
print("manual gradients match autograd; loss", round(float(loss), 4))
```

Scaled dot-product attention from scratch:

```python
def attention(Q: np.ndarray, K: np.ndarray, V: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    """Q: (n_q, d), K: (n_k, d), V: (n_k, d_v) -> (n_q, d_v)."""
    scores = Q @ K.T / np.sqrt(Q.shape[-1])
    if mask is not None:
        scores = np.where(mask, scores, -1e9)          # e.g. causal mask
    scores -= scores.max(axis=-1, keepdims=True)
    weights = np.exp(scores)
    weights /= weights.sum(axis=-1, keepdims=True)
    return weights @ V
```

A small CNN and an LSTM in PyTorch:

```python
from torch import nn

class SmallCNN(nn.Module):
    """x: (batch, 1, 28, 28) -> logits (batch, 10)."""
    def __init__(self) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(1, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(), nn.MaxPool2d(2),   # 14x14
            nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(), nn.MaxPool2d(2),  # 7x7
        )
        self.head = nn.Sequential(nn.Flatten(), nn.Dropout(0.3), nn.Linear(64 * 7 * 7, 10))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.head(self.features(x))


class SequenceRegressor(nn.Module):
    """x: (batch, seq_len, n_features) -> (batch, 1) next-step prediction."""
    def __init__(self, n_features: int, hidden: int = 64) -> None:
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, num_layers=2, batch_first=True, dropout=0.2)
        self.out = nn.Linear(hidden, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        output, (h_n, c_n) = self.lstm(x)
        return self.out(output[:, -1, :])     # last time step
```

## Advanced Topics

- **Residual connections** (`x + f(x)`) make very deep networks trainable.
- **Depthwise-separable convolutions** and modern CNN design.
- **Bidirectional RNNs**, sequence-to-sequence with attention.
- **Weight tying, label smoothing, stochastic depth.**
- **Loss landscapes and sharpness;** why large-batch training needs LR scaling and warmup.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Sigmoid/tanh everywhere in deep nets | ReLU-family in hidden layers |
| Softmax/sigmoid applied before the matching PyTorch loss | Pass logits to `CrossEntropyLoss`/`BCEWithLogitsLoss` |
| Default init with unusual activations | He/Xavier as appropriate |
| Plain RNN for long sequences | LSTM/GRU or attention |
| Batch norm with batch size 1–2 | Layer/group norm |
| No gradient clipping for RNNs/transformers | `clip_grad_norm_` |
| Attention without scaling by √d | Scale; otherwise softmax saturates |

## Best Practices

- Verify hand-written gradients numerically or against autograd.
- Start from standard architectures; modify one component at a time.
- Track gradient norms per layer during early training.

## Performance

- Parameter count and activation memory grow with width, depth and sequence length; attention cost grows quadratically with sequence length.
- Convolutions and matrix multiplications dominate compute — exactly what GPUs accelerate.

## Security

- Networks can be fooled by small adversarial perturbations and can memorize training examples; see `ai-security` for threats relevant to deployed models.

## Testing

- Gradient checks for custom layers; shape tests; overfit-one-batch (`rules/testing.md` TE-35).

## Production

- Prefer architectures with stable latency for real-time serving; recurrent models are sequential and slower to serve than convolutions or attention over short inputs.

## Exercises

1. **(Beginner)** Show that a single perceptron cannot learn XOR and a two-layer network can.
2. **(Intermediate)** Train the same MLP with sigmoid vs ReLU at depth 10; plot per-layer gradient norms.
3. **(Intermediate)** Compute the receptive field of a stack of three 3×3 convolutions with one 2×2 pooling.
4. **(Advanced)** Implement multi-head attention in NumPy and match `torch.nn.MultiheadAttention` outputs given the same weights.

## Mini Projects

MLP from scratch with manual backprop verified against autograd (Level 7 assignment 1), extended to a small CNN on an image dataset.

## Official Documentation

- torch.nn: https://docs.pytorch.org/docs/stable/nn.html · tutorials: https://docs.pytorch.org/tutorials/
- Keras: https://keras.io/

Last verified: listed in `context/official-documentation.md`; PyTorch root verified 2026-12-17.

## Related Skills

- `mathematics-for-ml` — the calculus behind backprop.
- `pytorch` — practical implementation.
- `transformers` — attention scaled up.
- `deep-learning` — training workflow and debugging.
