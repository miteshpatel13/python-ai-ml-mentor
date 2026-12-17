# Performance (`PE`)

If `engineering-mentor` is installed, its `performance-review` skill defines the evidence-first method; these rules add Python and ML specifics.

## Method

- **PE-01 (MUST)** Measure before optimizing: state the target (p95 latency, throughput, memory, cost per 1,000 predictions), measure the baseline, change one thing, measure again on the same workload.
- **PE-02 (MUST)** Use the right tool: `cProfile`/`pstats` or a sampling profiler (py-spy, Scalene) for CPU; `tracemalloc` or memray for memory; `timeit` for micro-benchmarks; the PyTorch profiler for GPU work; `EXPLAIN ANALYZE` for SQL.
- **PE-03 (MUST NOT)** Trade correctness, security or reproducibility for speed without saying so explicitly.

## Python

- **PE-10 (SHOULD)** Pick the right data structure first: `set`/`dict` for membership, `collections.deque` for queues, `heapq` for top-k. Algorithmic wins beat micro-optimizations.
- **PE-11 (SHOULD)** Stream large inputs with generators and chunked reads instead of loading everything into memory.
- **PE-12 (MUST)** CPU-bound pure-Python work does not scale with threads on the default (GIL) build; use vectorized libraries, multiprocessing, or native extensions.

## Data and numerical code

- **PE-20 (MUST)** Vectorize NumPy and pandas work; no Python `for` loops or `DataFrame.apply(axis=1)` over large data where a vectorized operation exists.
- **PE-21 (SHOULD)** Use appropriate dtypes (`float32` for models, `category` for low-cardinality strings, nullable integer types) and columnar formats (Parquet) for large datasets.
- **PE-22 (SHOULD)** Push filtering and aggregation down to the database or the file reader (column selection, predicate pushdown) instead of loading full tables.

## Deep learning and inference

- **PE-30 (SHOULD)** Keep the GPU fed: `DataLoader` with `num_workers`, `pin_memory=True` and adequate batch sizes; check GPU utilization before buying hardware.
- **PE-31 (SHOULD)** Use mixed precision (`torch.autocast`) and, where it helps, `torch.compile`; measure each.
- **PE-32 (MUST)** Run inference under `torch.inference_mode()` (or `no_grad`) with `model.eval()`.
- **PE-33 (SHOULD)** For serving, batch requests where latency budgets allow, and consider ONNX Runtime, quantization or a dedicated serving engine only when measurements show a need.

## LLM applications

- **PE-40 (MUST)** Track tokens, latency and cost per request. Set `max_tokens`, timeouts and retry budgets.
- **PE-41 (SHOULD)** Cache deterministic work (embeddings of unchanged documents, repeated prompts where the provider supports prompt caching), stream responses for interactive use, and choose the smallest model that meets the quality bar on your evaluation set.
