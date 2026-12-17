---
name: mathematics-for-ml
description: Mathematics for machine learning (curriculum Level 5) taught with NumPy — scalars, vectors, matrices and tensors, dot products and norms, matrix multiplication, linear systems, eigenvalues and eigenvectors, SVD and PCA, derivatives, gradients, partial derivatives, the chain rule and backpropagation intuition, gradient descent and its variants, convexity and optimization, plus the probability links (likelihood, cross-entropy). Use when learning or explaining the math behind a model, implementing an algorithm from scratch, or debugging optimization.
---

# Mathematics for ML

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Understand why models work and fail: what a linear model computes, why features need scaling, what PCA finds, how gradients train neural networks. Every concept is paired with code so it is verifiable, not memorized.

## Scope

**In scope:** linear algebra, calculus and optimization needed for ML, with their probabilistic loss functions.

**Out of scope:** probability and statistical inference in depth (`statistics-and-probability`); NumPy mechanics (`numpy`); neural network architectures (`neural-networks`).

## When to Use

- A learner reaches Level 5 or asks "what does this math mean in code?".
- Implementing regression, PCA or gradient descent from scratch.
- Diagnosing optimization: divergence, slow convergence, ill-conditioning.

## Prerequisites

`numpy`; high-school algebra. `statistics-and-probability` alongside.

## Learning Objectives

1. Interpret vectors, matrices and matrix multiplication geometrically and in data terms.
2. Solve linear least squares and explain conditioning.
3. Relate eigenvectors/SVD of the covariance matrix to PCA.
4. Compute gradients by hand for simple losses and verify them numerically.
5. Implement gradient descent and explain learning rate, momentum and convergence.
6. Derive cross-entropy loss from maximum likelihood.

## Core Concepts

**Vectors and matrices as data.** A dataset is a matrix X of shape (n samples, d features). A linear model is ŷ = Xw + b. Matrix multiplication composes linear maps: (AB)x = A(Bx); shapes (n, d) @ (d, k) → (n, k).

**Dot product and norms.** a·b = ‖a‖‖b‖cos θ — the basis of cosine similarity in embeddings. L2 norm is length; L1 norm sums absolute values (sparsity in Lasso).

**Linear systems and least squares.** When Xw = y has no exact solution, least squares minimizes ‖Xw − y‖². The normal equation (XᵀX)w = Xᵀy squares the condition number; QR/SVD-based solvers (`np.linalg.lstsq`) are more stable. Highly correlated features make XᵀX nearly singular — regularization (ridge adds λI) stabilizes it.

**Eigenvalues and eigenvectors.** Av = λv: directions a transformation only scales. For the covariance matrix of centered data, eigenvectors are orthogonal directions of maximal variance and eigenvalues are the variances along them — that is PCA. SVD (X = UΣVᵀ) gives the same directions without forming the covariance matrix and works for any matrix.

**Derivatives and gradients.** The derivative is the local slope; the gradient ∇f collects partial derivatives and points in the direction of steepest increase. For MSE L(w) = (1/n)‖Xw − y‖², ∇L = (2/n)Xᵀ(Xw − y).

**Chain rule.** For f(g(x)), df/dx = f′(g(x))·g′(x). Backpropagation applies it through a computational graph from the loss back to every parameter, reusing intermediate results.

**Gradient descent.** w ← w − η∇L(w). Too large η diverges; too small is slow. Features on different scales create elongated loss surfaces and zig-zagging — the mathematical reason for feature scaling. Stochastic/mini-batch gradient descent uses noisy gradients from batches; momentum and Adam adapt steps.

**Convexity.** Convex losses (linear/logistic regression) have one global minimum; neural network losses are non-convex, so initialization and optimizer settings matter.

**Likelihood and cross-entropy.** For binary labels with predicted probability p = σ(z), maximizing the Bernoulli likelihood equals minimizing log loss −[y log p + (1 − y) log(1 − p)]. The gradient with respect to z simplifies to p − y.

## Implementation

Least squares three ways, and why stability matters:

```python
import numpy as np

rng = np.random.default_rng(0)
n, d = 1_000, 3
X = np.c_[np.ones(n), rng.normal(size=(n, d))]
w_true = np.array([1.0, 2.0, -3.0, 0.5])
y = X @ w_true + rng.normal(scale=0.5, size=n)

w_normal = np.linalg.solve(X.T @ X, X.T @ y)            # normal equation (less stable)
w_lstsq = np.linalg.lstsq(X, y, rcond=None)[0]          # QR/SVD-based (preferred)

def gradient_descent(X: np.ndarray, y: np.ndarray, lr: float = 0.1, steps: int = 2_000) -> np.ndarray:
    w = np.zeros(X.shape[1])
    for _ in range(steps):
        grad = 2 / len(y) * X.T @ (X @ w - y)
        w -= lr * grad
    return w

w_gd = gradient_descent(X, y)
print(np.round([w_normal, w_lstsq, w_gd], 3))
```

Numerical gradient check (the habit that catches gradient bugs):

```python
from collections.abc import Callable

def numerical_grad(f: Callable[[np.ndarray], float], w: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    g = np.zeros_like(w)
    for i in range(w.size):
        step = np.zeros_like(w)
        step[i] = eps
        g[i] = (f(w + step) - f(w - step)) / (2 * eps)
    return g

def logistic_loss(w: np.ndarray, X: np.ndarray, y: np.ndarray) -> float:
    z = X @ w
    return float(np.mean(np.logaddexp(0, z) - y * z))     # stable log loss

def logistic_grad(w: np.ndarray, X: np.ndarray, y: np.ndarray) -> np.ndarray:
    p = 1 / (1 + np.exp(-(X @ w)))
    return X.T @ (p - y) / len(y)

yb = (rng.uniform(size=n) < 1 / (1 + np.exp(-(X @ w_true)))).astype(float)
w0 = rng.normal(size=X.shape[1])
np.testing.assert_allclose(numerical_grad(lambda w: logistic_loss(w, X, yb), w0),
                           logistic_grad(w0, X, yb), rtol=1e-4, atol=1e-7)
```

PCA from the covariance eigendecomposition and from SVD:

```python
Z = rng.normal(size=(500, 2)) @ np.array([[3.0, 1.0], [1.0, 0.5]])
Zc = Z - Z.mean(axis=0)
eigvals, eigvecs = np.linalg.eigh(np.cov(Zc, rowvar=False))     # ascending order
U, S, Vt = np.linalg.svd(Zc, full_matrices=False)
explained_var = S**2 / (len(Zc) - 1)
print(eigvals[::-1].round(3), explained_var.round(3))            # same variances
```

Effect of feature scale on gradient descent:

```python
Xs = X.copy()
Xs[:, 1] *= 1000                         # one feature on a huge scale
print(np.linalg.cond(X.T @ X), np.linalg.cond(Xs.T @ Xs))   # condition number explodes
```

## Advanced Topics

- **Matrix calculus identities** (∇ₓ xᵀAx = (A + Aᵀ)x) for deriving gradients.
- **Jacobians and Hessians;** second-order methods (Newton, L-BFGS used by scikit-learn's logistic regression).
- **Regularization geometry:** L2 shrinks smoothly; L1 corners give sparsity.
- **Optimizers:** momentum, RMSProp, Adam, AdamW (decoupled weight decay); learning-rate schedules and warmup.
- **Automatic differentiation:** reverse-mode AD as implemented by PyTorch autograd (`pytorch`).
- **Information theory:** entropy, KL divergence, cross-entropy as KL plus a constant.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Using `inv(XᵀX)` | `lstsq`/`solve`; regularize ill-conditioned problems |
| Forgetting to center data before PCA | Subtract the mean (scikit-learn's PCA does it) |
| Unverified hand-written gradients | Numerical gradient check |
| Learning rate copied from elsewhere | Sweep on a log scale; watch the loss curve |
| Unscaled features with gradient descent | Standardize (fit on training data only) |
| `np.log(sigmoid(z))` underflow | Use `np.logaddexp` / log-sum-exp forms |

## Best Practices

- Verify each formula numerically on small random inputs.
- Keep math, code and shapes side by side in docstrings.
- Prefer library solvers for production; implement from scratch to learn.

## Performance

- Matrix-vector forms (vectorized gradients) are orders of magnitude faster than per-sample loops.
- Randomized SVD (scikit-learn `PCA(svd_solver="randomized")`) for large matrices.

## Security

Not a security-sensitive topic by itself; numerical instability can, however, be exploited by adversarial inputs to models (see `ai-security`).

## Testing

- Gradient checks, invariants (orthonormal eigenvectors, reconstruction error decreasing with more components), and comparisons with library implementations (`rules/testing.md` TE-32).

## Production

- Monitor numerical health in training (NaN/inf checks, gradient norms).
- Scale features consistently between training and serving using the stored training statistics (`rules/architecture.md` AR-30).

## Exercises

1. **(Beginner)** Compute cosine similarity between word vectors by hand and with NumPy.
2. **(Intermediate)** Derive the MSE gradient and implement mini-batch SGD with a learning-rate sweep; plot loss curves.
3. **(Intermediate)** Implement PCA via SVD; reconstruct data from k components and plot reconstruction error vs k.
4. **(Advanced)** Implement logistic regression with L2 regularization and Newton's method; compare iterations to convergence with gradient descent.

## Mini Projects

"Gradient descent from scratch" (Level 5 in `context/learning-path.md`): a tested module plus a visual notebook comparing GD, momentum and Adam on convex and non-convex functions.

## Official Documentation

- NumPy linear algebra: https://numpy.org/doc/stable/reference/routines.linalg.html
- SciPy optimize: https://docs.scipy.org/doc/scipy/reference/optimize.html
- scikit-learn decomposition (PCA): https://scikit-learn.org/stable/modules/decomposition.html
- PyTorch autograd tutorials: https://docs.pytorch.org/tutorials/

Last verified: listed in `context/official-documentation.md`; run `scripts/check_doc_links.py`.

## Related Skills

- `statistics-and-probability` — the probabilistic half.
- `numpy` — implementing everything here.
- `supervised-learning` — the models these concepts explain.
- `neural-networks` — backpropagation in practice.
