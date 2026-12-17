---
name: python-performance
description: Measure and improve Python performance — profiling with cProfile, sampling profilers (py-spy, Scalene), tracemalloc and memray, timeit benchmarks, algorithmic and data-structure choices, generators and streaming, vectorization with NumPy/pandas, concurrency for I/O vs CPU, caching, native acceleration options, and memory optimization for data and ML workloads. Use when code is slow or memory-hungry, before optimizing anything, or when reviewing performance claims.
---

# Python Performance

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Make Python fast enough, with evidence: find the real bottleneck, apply the cheapest effective fix, and prove the improvement on a realistic workload.

## Scope

**In scope:** CPU and memory profiling, algorithmic fixes, vectorization, concurrency selection, caching, native options, data-loading performance.

**Out of scope:** concurrency primitives in depth (`python-advanced`); SQL tuning (`python-backend`); GPU training performance (`pytorch`); serving latency and autoscaling (`model-deployment`).

## When to Use

- "This is slow", "memory keeps growing", timeouts, high cloud bills.
- Before accepting a performance optimization in review.
- Choosing between pure Python, NumPy/pandas, Polars, multiprocessing or native code.

## Prerequisites

`python-advanced`; `numpy` for vectorization.

## Learning Objectives

1. State a measurable target and baseline before changing code.
2. Profile CPU and memory and read the results correctly.
3. Fix algorithmic complexity before micro-optimizing.
4. Vectorize loops over numerical data.
5. Choose a concurrency model by workload type.
6. Report before/after numbers on the same workload.

## Core Concepts

**Measure → hypothesize → change one thing → measure** (`rules/performance.md` PE-01). Intuition about Python performance is often wrong.

**Profilers.** Deterministic (`cProfile`) records every call and adds overhead; sampling profilers (py-spy, Scalene) sample the stack with low overhead and work on running processes. Read *cumulative* time to find expensive call trees, *own* time to find hot functions.

**Memory.** `tracemalloc` attributes allocations to lines and diffs snapshots; memray traces native allocations too. Python objects have overhead (an `int` is ~28 bytes; a list of a million floats is far larger than a NumPy `float64` array of 8 MB).

**Why Python loops are slow:** each operation is dynamically dispatched on boxed objects. Vectorized libraries run the loop in compiled code over contiguous typed memory.

**Algorithmic complexity dominates:** replacing an O(n²) nested lookup with a dict is worth more than any micro-optimization.

**Concurrency:** I/O-bound → asyncio or threads; CPU-bound Python → processes or native code; NumPy/PyTorch release the GIL in many operations (`python-advanced`).

## Implementation

Profile a function:

```bash
python -m cProfile -o profile.out -m myapp.report --input data.csv
python -c "import pstats; pstats.Stats('profile.out').sort_stats('cumulative').print_stats(20)"
py-spy record -o profile.svg -- python -m myapp.report --input data.csv   # flame graph, low overhead
```

Micro-benchmark with `timeit`:

```python
import timeit

setup = "items = list(range(10_000)); lookup = set(items)"
print(timeit.timeit("9_999 in items", setup=setup, number=10_000))   # O(n) list scan
print(timeit.timeit("9_999 in lookup", setup=setup, number=10_000))  # O(1) set lookup
```

Algorithmic fix — join two lists without nested loops:

```python
def attach_customers_slow(orders: list[dict], customers: list[dict]) -> list[dict]:
    return [{**o, "customer": next(c for c in customers if c["id"] == o["customer_id"])} for o in orders]  # O(n·m)

def attach_customers(orders: list[dict], customers: list[dict]) -> list[dict]:
    by_id = {c["id"]: c for c in customers}                               # O(m)
    return [{**o, "customer": by_id.get(o["customer_id"])} for o in orders]  # O(n)
```

Vectorization:

```python
import numpy as np
import pandas as pd

df = pd.DataFrame({"price": np.random.default_rng(0).uniform(1, 100, 1_000_000),
                   "qty": np.random.default_rng(1).integers(1, 10, 1_000_000)})

# slow: Python function per row
df["total_slow"] = df.apply(lambda r: r.price * r.qty if r.qty > 2 else 0.0, axis=1)
# fast: vectorized
df["total"] = np.where(df["qty"] > 2, df["price"] * df["qty"], 0.0)
```

Memory growth hunt:

```python
import tracemalloc

tracemalloc.start(25)
before = tracemalloc.take_snapshot()
run_suspect_workload()
after = tracemalloc.take_snapshot()
for stat in after.compare_to(before, "lineno")[:10]:
    print(stat)
```

Streaming instead of loading everything:

```python
import pandas as pd

totals: dict[str, float] = {}
for chunk in pd.read_csv("sales.csv", usecols=["region", "amount"], chunksize=500_000,
                         dtype={"region": "category", "amount": "float32"}):
    for region, amount in chunk.groupby("region", observed=True)["amount"].sum().items():
        totals[region] = totals.get(region, 0.0) + float(amount)
```

Caching pure, repeated work:

```python
from functools import lru_cache

@lru_cache(maxsize=4096)
def tax_rate(region: str, category: str) -> float:
    return load_rate_table()[region][category]
```

## Advanced Topics

- **Native acceleration** when profiling proves a pure-Python hot loop: NumPy first; then Numba (JIT for numerical loops), Cython, or Rust/PyO3 extensions.
- **Polars or DuckDB** for large tabular workloads (multi-threaded, lazy query optimization).
- **Columnar formats:** Parquet with column selection and predicate pushdown (PE-21, PE-22).
- **`__slots__`, arrays and `struct`** for many small records.
- **Free-threaded CPython** for CPU parallelism in threads, once dependencies support it.
- **Benchmark discipline:** warm-up runs, multiple repetitions, report median and spread, pin CPU frequency where possible.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Optimizing without a profile | Profile first (PE-02) |
| `DataFrame.apply(axis=1)` / `iterrows` over large data | Vectorize (PE-20) |
| Repeated `in` checks on lists | Use sets/dicts |
| Loading a whole file to filter a few rows | Stream / column selection / pushdown |
| Threads for CPU-bound Python | Processes or native (PE-12) |
| `lru_cache` on methods holding `self` forever, or on functions with unhashable/huge args | Cache at module level with bounded size; key on IDs |
| Comparing benchmarks on different data or machines | Same workload, same machine, repeated runs |
| String concatenation in loops | `"".join(...)` |

## Best Practices

- Write the target down (p95 latency, rows/second, peak memory).
- Keep the slow version as a reference implementation in tests to guard correctness.
- Prefer clarity unless the measured gain matters to the target.
- Document the measurement method alongside the change.

## Performance

This skill is the performance method; see `rules/performance.md` for the review rules. If `engineering-mentor` is installed, `/engineering-mentor:performance-review` structures a performance investigation; otherwise follow PE-01 to PE-03.

## Security

- Caches must not mix data across users or tenants; key caches by tenant where data is tenant-specific.
- Bounded caches and queues prevent memory exhaustion from adversarial inputs.
- Do not disable input validation for speed (PE-03).

## Testing

- Correctness tests compare optimized and reference implementations on random inputs (Hypothesis).
- Performance regression tests with generous thresholds or benchmark tools (`pytest-benchmark`) run in a controlled environment, not on noisy shared CI runners as hard gates.

## Production

- Use continuous profiling or periodic py-spy dumps for production hot spots.
- Monitor memory (RSS) and latency percentiles; alert on growth trends.
- Right-size containers from measured peak memory with headroom.

## Exercises

1. **(Beginner)** Benchmark list vs set membership for sizes 10, 1k, 100k; plot and explain.
2. **(Intermediate)** Profile a provided report generator, find the top two hotspots and fix them; report the speed-up.
3. **(Intermediate)** Reduce peak memory of a CSV aggregation by 5× using dtypes, column selection and chunks.
4. **(Advanced)** Rewrite a numerical Python loop with NumPy, then with Numba; compare against the vectorized version and discuss when each is worth it.

## Mini Projects

CSV analyzer performance track (`context/projects/beginner.md`, B2): meet the 1-million-row, 200 MB memory target with a written profiling report.

## Official Documentation

- Profilers: https://docs.python.org/3/library/profile.html · timeit: https://docs.python.org/3/library/timeit.html · tracemalloc: https://docs.python.org/3/library/tracemalloc.html
- pandas scaling: https://pandas.pydata.org/docs/user_guide/scale.html · NumPy user guide: https://numpy.org/doc/stable/user/index.html
- Polars: https://docs.pola.rs/ · Apache Arrow (Python): https://arrow.apache.org/docs/python/

Last verified: listed in `context/official-documentation.md`; run `scripts/check_doc_links.py`.

## Related Skills

- `python-advanced` — concurrency models.
- `numpy`, `pandas` — vectorized data operations.
- `pytorch` — GPU and training throughput.
- `model-deployment` — serving latency and load testing.
