---
name: numpy
description: NumPy for numerical computing and ML — ndarrays, dtypes and memory layout, creation and indexing (basic, boolean, fancy), views vs copies, broadcasting rules, vectorization and ufuncs, aggregation along axes, linear algebra (matmul, solve, lstsq, SVD, eig), the Generator random API and seeding, numerical stability, and type promotion in NumPy 2.x. Use when writing or reviewing array code, replacing Python loops, debugging shape errors, or preparing arrays for scikit-learn and PyTorch.
---

# NumPy

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Write fast, correct numerical code. NumPy is the array foundation under pandas, scikit-learn, SciPy and (conceptually) PyTorch; shape and dtype mistakes here propagate into every model.

## Scope

**In scope:** arrays, dtypes, indexing, broadcasting, vectorization, linear algebra routines, random generation, numerical stability.

**Out of scope:** labeled tabular data (`pandas`); the mathematics itself (`mathematics-for-ml`); statistics (`statistics-and-probability`); GPU tensors (`pytorch`).

## When to Use

- Replacing Python loops over numbers; "operands could not be broadcast together".
- Implementing algorithms from scratch (gradient descent, distances, softmax).
- Reproducible random sampling.

## Prerequisites

`python-foundation` (lists, loops, functions). High-school algebra; `mathematics-for-ml` can run alongside.

## Learning Objectives

1. Predict shapes through indexing, reshaping, broadcasting and reductions.
2. Distinguish views from copies and avoid accidental mutation.
3. Vectorize loop-based code and verify equality with `np.testing`.
4. Use `np.random.default_rng(seed)` for reproducible randomness.
5. Solve linear systems stably (`solve`, `lstsq`) and compute SVD/eigendecompositions.
6. Write numerically stable implementations (log-sum-exp, stable softmax).

## Core Concepts

**ndarray** = a typed, contiguous (or strided) block of memory plus `shape`, `strides` and `dtype`. Operations run in compiled loops over that memory.

**dtypes** matter: `float64` is the default; `float32` halves memory and matches most deep learning; integer overflow wraps silently for fixed-width ints. NumPy 2 follows NEP 50 promotion rules: Python scalars no longer upcast arrays by value (an `int8` array + Python `int` stays `int8` and can overflow).

**Views vs copies.** Basic slicing (`a[1:5]`, `a[:, 0]`) returns a view sharing memory; boolean and fancy indexing return copies. `np.shares_memory(a, b)` checks.

**Broadcasting.** Align shapes from the right; dimensions are compatible if equal or one of them is 1; missing leading dimensions are treated as 1. `(5, 3) + (3,)` works; `(5, 3) + (5,)` fails — reshape to `(5, 1)`.

**Axes.** `a.sum(axis=0)` collapses rows (result per column). `keepdims=True` keeps the reduced axis for later broadcasting.

**Random.** Use `rng = np.random.default_rng(seed)`; avoid the legacy global `np.random.seed`. Pass `rng` (or seeds) explicitly for reproducibility (`rules/ml-quality.md` ML-30).

## Implementation

Simple example — broadcasting and reductions:

```python
import numpy as np

X = np.array([[1.0, 200.0], [2.0, 300.0], [3.0, 400.0]])   # (3 samples, 2 features)
mean = X.mean(axis=0)                                        # (2,)
std = X.std(axis=0)                                          # (2,)
X_scaled = (X - mean) / std                                  # (3, 2) - (2,) broadcasts
print(X_scaled.mean(axis=0).round(6), X_scaled.std(axis=0))  # [0. 0.] [1. 1.]
```

Vectorizing pairwise distances:

```python
def pairwise_sq_dist_loop(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    out = np.empty((len(A), len(B)))
    for i, a in enumerate(A):
        for j, b in enumerate(B):
            out[i, j] = ((a - b) ** 2).sum()
    return out

def pairwise_sq_dist(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    # ||a-b||² = ||a||² - 2a·b + ||b||² ; shapes (n,1) + (n,m) + (1,m)
    d = (A**2).sum(axis=1)[:, None] - 2 * A @ B.T + (B**2).sum(axis=1)[None, :]
    return np.maximum(d, 0.0)   # clip tiny negatives from floating-point error

rng = np.random.default_rng(42)
A, B = rng.normal(size=(200, 16)), rng.normal(size=(300, 16))
np.testing.assert_allclose(pairwise_sq_dist(A, B), pairwise_sq_dist_loop(A, B), rtol=1e-9, atol=1e-9)
```

Numerically stable softmax and log-sum-exp:

```python
def softmax(z: np.ndarray, axis: int = -1) -> np.ndarray:
    z = z - z.max(axis=axis, keepdims=True)       # prevents overflow in exp
    e = np.exp(z)
    return e / e.sum(axis=axis, keepdims=True)

def logsumexp(z: np.ndarray, axis: int = -1) -> np.ndarray:
    m = z.max(axis=axis, keepdims=True)
    return (m + np.log(np.exp(z - m).sum(axis=axis, keepdims=True))).squeeze(axis)
```

Linear regression with least squares (prefer over the normal equation):

```python
rng = np.random.default_rng(0)
X = np.c_[np.ones(500), rng.normal(size=(500, 3))]
true_w = np.array([2.0, -1.0, 0.5, 3.0])
y = X @ true_w + rng.normal(scale=0.1, size=500)
w, residuals, rank, singular_values = np.linalg.lstsq(X, y, rcond=None)
print(w.round(2))   # close to true_w
```

Masks and fancy indexing (copies):

```python
scores = rng.uniform(size=1_000)
top10_idx = np.argpartition(scores, -10)[-10:]          # O(n) top-k, unordered
top10_idx = top10_idx[np.argsort(scores[top10_idx])[::-1]]
mask = scores > 0.9
scores[mask] = 0.9          # in-place assignment through a mask is fine
subset = scores[mask]       # copy
```

## Advanced Topics

- **Strides and memory layout:** C vs Fortran order, `np.ascontiguousarray` before passing to libraries that need it; `np.lib.stride_tricks.sliding_window_view` for windows without copies.
- **`einsum`** for clear tensor contractions (`np.einsum("bij,bjk->bik", A, B)`).
- **Structured arrays and memory maps** (`np.memmap`) for data larger than RAM.
- **SVD and PCA:** `U, S, Vt = np.linalg.svd(Xc, full_matrices=False)`; principal axes are rows of `Vt`.
- **Condition numbers** (`np.linalg.cond`) to detect ill-posed systems.
- **Typing:** `numpy.typing.NDArray[np.float32]` (`rules/type-safety.md` TS-30).

## Common Mistakes

| Mistake | Fix |
|---|---|
| Shape `(n,)` vs `(n, 1)` confusion causing silent broadcasting to `(n, n)` | Check shapes; use `reshape(-1, 1)` or `[:, None]` deliberately; assert shapes |
| Mutating a view and corrupting the original | `.copy()` when you need independence |
| `np.linalg.inv(X.T @ X) @ X.T @ y` | `np.linalg.lstsq` or `solve` |
| `np.random.seed` global state | `default_rng(seed)` passed explicitly |
| Integer overflow with small dtypes | Choose dtypes deliberately; upcast before sums |
| Comparing floats with `==` | `np.isclose` / `np.testing.assert_allclose` |
| `np.exp` overflow in softmax | Subtract the max first |
| Python loops over rows | Vectorize (`rules/performance.md` PE-20) |

## Best Practices

- Document shapes and dtypes in docstrings (`TS-30`).
- Keep data `float32` for deep learning, `float64` for statistics where precision matters.
- Verify vectorized code against a simple reference implementation in tests.
- Pass random generators explicitly.

## Performance

- Vectorized operations are typically 10–100× faster than Python loops; memory traffic is often the limit, so avoid needless temporaries (use `out=` or in-place ops for very large arrays).
- `np.argpartition` beats full sorts for top-k.
- BLAS-backed operations (`@`) are multi-threaded; control threads with environment variables (for example `OMP_NUM_THREADS`) when running many processes.

## Security

- `np.load(..., allow_pickle=True)` can execute code from a malicious file; keep the default `allow_pickle=False` for untrusted `.npy`/`.npz` (`rules/security.md` SE-10).
- Validate array sizes from external input to prevent memory exhaustion.

## Testing

- `np.testing.assert_allclose` with explicit tolerances; property tests for invariants (softmax sums to 1, distances are non-negative and symmetric).
- Shape tests for each public function.

## Production

- Pin NumPy major versions; NumPy 2 changed promotion rules and some C-API behavior, so upgrade with tests.
- Watch peak memory from temporaries in large computations; process in chunks if needed.

## Exercises

1. **(Beginner)** Predict the shapes of `a + b` for `(4, 1)` and `(3,)`, `(2, 3)` and `(2,)`; explain failures.
2. **(Intermediate)** Implement k-nearest-neighbor prediction fully vectorized and test against scikit-learn.
3. **(Intermediate)** Implement stable softmax cross-entropy and verify gradients numerically.
4. **(Advanced)** Implement PCA via SVD and compare explained variance with scikit-learn's `PCA`.

## Mini Projects

"Linear algebra from scratch" notebook backed by a tested module: least squares, gradient descent and PCA, each verified against library implementations (Level 5 mini project in `context/learning-path.md`).

## Official Documentation

- NumPy docs: https://numpy.org/doc/ · user guide: https://numpy.org/doc/stable/user/index.html
- Broadcasting: https://numpy.org/doc/stable/user/basics.broadcasting.html
- Random Generator: https://numpy.org/doc/stable/reference/random/index.html
- Linear algebra: https://numpy.org/doc/stable/reference/routines.linalg.html

Last verified: NumPy docs index verified 2026-12-17 (2.5 newest listed); subpages listed in `context/official-documentation.md`.

## Related Skills

- `pandas` — labeled data on top of NumPy.
- `mathematics-for-ml` — the theory behind the linear algebra here.
- `python-performance` — vectorization as an optimization method.
- `pytorch` — tensors with autograd and GPUs.
