---
name: optimize
description: Optimize Python, pandas/NumPy, ML training, deep learning, inference or LLM cost/latency with an evidence-first method — define the target, measure a baseline, profile, apply the cheapest effective change, verify correctness and report before/after numbers. Run as /python-ai-ml-mentor:optimize <target code, endpoint, job or metric>.
argument-hint: "<code path, endpoint, job> [target, e.g. p95<200ms]"
disable-model-invocation: true
---

# /python-ai-ml-mentor:optimize

> **Resource paths:** files named here (`context/…`, `rules/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Make something measurably faster, smaller or cheaper without breaking it — and prove it.

## Inputs

`$ARGUMENTS`: what to optimize and, ideally, the target (for example "src/report.py runtime < 30 s", "/v1/predict p95 < 100 ms at 200 rps", "RAG cost per answer < ₹0.50", "training epoch time").

## Workflow

1. **Define the target and workload.** If no target is given, propose one and state it as an assumption. Fix the input data and environment for repeatable measurement (`rules/performance.md` PE-01).
2. **Baseline:** measure the current state (time, memory, throughput, latency percentiles, GPU utilization, tokens/cost) several times; report median and spread.
3. **Profile** with the right tool for the workload (`python-performance` skill): `cProfile`/py-spy for CPU, `tracemalloc`/memray for memory, `EXPLAIN ANALYZE` for SQL, the PyTorch profiler for training, token/latency logs for LLM calls.
4. **Hypothesize and pick the cheapest high-impact change** in this order: algorithm/data structure → avoid unnecessary work (I/O, queries, recomputation, context tokens) → vectorize/batch → concurrency model → caching → runtime/hardware options (mixed precision, `torch.compile`, ONNX Runtime, quantization, smaller model).
5. **Change one thing at a time,** keeping a reference implementation; verify correctness with tests or a parity check (identical outputs, or metrics within an agreed tolerance for model changes).
6. **Re-measure** on the same workload; keep changes that move the target, revert the rest.
7. **Domain specifics:** load `pytorch` for training throughput, `model-deployment` for serving, `llm-engineering` for token cost, `pandas`/`numpy` for data code. If `engineering-mentor` is installed, structure the investigation with `/engineering-mentor:performance-review`; otherwise follow `rules/performance.md`.
8. **Report** trade-offs (memory vs speed, accuracy vs latency, complexity added).

## Output

```markdown
## Target
p95 latency < 100 ms at 200 rps on c7i.large (assumption: production instance type)
## Baseline (median of 5 runs)
## Profile findings (top hotspots with % of time)
## Changes
| Change | Before | After | Correctness check |
## Result: target MET / NOT MET
## Trade-offs and follow-ups
```

## Governance

- No optimization without a measured baseline (PE-01); no correctness, security or reproducibility trade-off without saying so (PE-03).
- Model-affecting optimizations (quantization, smaller models, pruning) must be re-evaluated on the evaluation set (`rules/ml-quality.md`, `rules/ai-quality.md`).
- Keep the diff minimal and reviewable.
