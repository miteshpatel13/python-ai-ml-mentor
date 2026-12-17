---
name: model-deployment
description: Deploy and serve ML and deep learning models — batch vs real-time vs streaming inference, FastAPI model APIs with lifespan loading and readiness, request validation, CPU-bound inference without blocking the event loop, dynamic batching and backpressure, ONNX Runtime and quantization, Docker images for ML, Kubernetes and autoscaling, AWS options (ECS/Fargate, SageMaker endpoints, Lambda, Bedrock for hosted LLMs), GPU serving, canary/shadow/blue-green rollout, load testing and cost per prediction. Use when putting a model behind an API or batch job, choosing a serving platform, or meeting latency, throughput and cost targets.
---

# Model Deployment and Serving

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Serve models with predictable latency and cost, safe rollouts and quick rollback. Implements `rules/production-readiness.md` and the serving parts of `rules/ml-quality.md` (ML-53) and `rules/architecture.md` (AR-30 to AR-32).

## Scope

**In scope:** serving modes, inference APIs, batching, runtimes, containers, orchestration, cloud platforms, GPU serving, rollout strategies, load testing, cost.

**Out of scope:** tracking, registry, monitoring and retraining (`mlops`); general API design (`python-backend`); model development (`machine-learning`, `deep-learning`).

## When to Use

- First deployment of a model; choosing where and how to serve it.
- Latency/throughput problems or high inference cost.
- Planning a safe rollout of a new model version.

## Prerequisites

`python-backend`, `mlops`, `python-performance`.

## Learning Objectives

1. Choose batch, real-time or streaming inference from requirements.
2. Build a FastAPI inference service that loads a versioned model at startup and never blocks the event loop.
3. Implement batching and backpressure.
4. Containerize ML services correctly and size resources.
5. Choose an AWS or Kubernetes deployment target with trade-offs.
6. Run load tests and compute cost per 1,000 predictions; roll out with canary or shadow traffic.

## Core Concepts

**Serving modes:**
| Mode | Use when | Example |
|---|---|---|
| Batch | Predictions can be precomputed on a schedule | Nightly churn scores to a table |
| Real-time (online) | Prediction needed within a request | Fraud score at checkout |
| Streaming | Continuous events with near-real-time needs | Anomaly detection on telemetry |

Batch is simpler, cheaper and easier to monitor; choose real-time only for a stated latency need.

**Inference service anatomy** (`context/architecture-patterns.md`, pattern 2): validate input → transform features with the *same* code as training (AR-30) → predict → postprocess → respond with model version. Model loaded once in `lifespan`; readiness only after loading and warm-up (PR-10).

**Blocking work:** scikit-learn and PyTorch inference is CPU/GPU work. In FastAPI, use `def` endpoints (thread pool) or a process pool; in `async def` endpoints, offload with `run_in_executor` (AR-21). Multiple Uvicorn worker processes provide CPU parallelism; each loads its own model copy (memory × workers).

**Batching:** grouping requests improves throughput on GPUs and vectorized CPUs at the cost of some latency; dynamic batching waits up to a small timeout to fill a batch. **Backpressure:** bounded queues and fast `429`/`503` with `Retry-After` when overloaded instead of unbounded latency.

**Runtimes:** native framework; ONNX Runtime for portable, optimized CPU/GPU inference; quantization (int8) to cut latency and memory with measured accuracy impact; dedicated servers (for example NVIDIA Triton, or vLLM for LLMs) when scale demands.

**Platforms on AWS:** ECS on Fargate (containers without servers, good default for CPU APIs); SageMaker real-time endpoints (managed model hosting, autoscaling, built-in variants for A/B); SageMaker batch transform or scheduled jobs for batch; Lambda (spiky, light CPU inference within package size, memory and timeout limits; cold starts); Bedrock for hosted foundation models (data stays within AWS account boundaries per its terms); EKS when the organization already runs Kubernetes.

**Rollout:** blue-green (switch traffic), canary (small percentage first), shadow (mirror traffic to the new model without using its responses) — then promote or roll back by alias/version.

## Implementation

FastAPI inference service:

```python
# src/serving/main.py
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import mlflow
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger(__name__)
MODEL_URI = "models:/churn-classifier@champion"


class ChurnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tenure_months: Annotated[int, Field(ge=0, le=600)]
    monthly_charges: Annotated[float, Field(ge=0, le=1_000_000)]
    support_tickets_90d: Annotated[int, Field(ge=0, le=10_000)]
    plan: Annotated[str, Field(max_length=32)]
    payment_method: Annotated[str, Field(max_length=32)]
    region: Annotated[str, Field(max_length=32)]


class ChurnBatch(BaseModel):
    items: Annotated[list[ChurnRequest], Field(min_length=1, max_length=256)]


class ChurnResponse(BaseModel):
    probabilities: list[float]
    model_version: str


state: dict[str, object] = {}


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    model = mlflow.sklearn.load_model(MODEL_URI)                  # trusted registry only (SE-10)
    version = mlflow.MlflowClient().get_model_version_by_alias("churn-classifier", "champion").version
    model.predict_proba(pd.DataFrame([ChurnRequest(tenure_months=1, monthly_charges=1.0, support_tickets_90d=0,
                                                   plan="basic", payment_method="upi", region="west").model_dump()]))  # warm-up
    state.update(model=model, version=str(version))
    yield
    state.clear()


app = FastAPI(title="churn-inference", lifespan=lifespan)


@app.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
def ready() -> dict[str, str]:
    if "model" not in state:
        raise HTTPException(status_code=503, detail="model not loaded")
    return {"status": "ready", "model_version": str(state["version"])}


@app.post("/v1/churn:predict", response_model=ChurnResponse)
def predict(batch: ChurnBatch) -> ChurnResponse:       # sync def → runs in the thread pool, not on the event loop
    frame = pd.DataFrame([item.model_dump() for item in batch.items])
    proba = state["model"].predict_proba(frame)[:, 1]     # type: ignore[union-attr]
    return ChurnResponse(probabilities=[round(float(p), 6) for p in proba], model_version=str(state["version"]))
```

Multi-stage Dockerfile for an ML API (non-root, locked dependencies):

```dockerfile
FROM python:3.13-slim AS build
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev

FROM python:3.13-slim
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY --from=build --chown=app:app /app /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER app
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live')"
CMD ["uvicorn", "serving.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```

(Pin the `uv` image tag and the base image digest in real builds; choose the Python version your model's wheels support.)

Dynamic micro-batching for a GPU model (asyncio queue with max wait and bounded size):

```python
import asyncio

import torch

QUEUE: asyncio.Queue[tuple[torch.Tensor, asyncio.Future[torch.Tensor]]] = asyncio.Queue(maxsize=1024)
MAX_BATCH, MAX_WAIT_S = 32, 0.01


async def batcher(model: torch.nn.Module) -> None:
    loop = asyncio.get_running_loop()
    while True:
        x, fut = await QUEUE.get()
        items = [(x, fut)]
        deadline = loop.time() + MAX_WAIT_S
        while len(items) < MAX_BATCH and (remaining := deadline - loop.time()) > 0:
            try:
                items.append(await asyncio.wait_for(QUEUE.get(), remaining))
            except TimeoutError:
                break
        batch = torch.stack([i[0] for i in items])
        outputs = await asyncio.to_thread(run_model, model, batch)     # keep the event loop free
        for (_, f), out in zip(items, outputs):
            f.set_result(out)


def run_model(model: torch.nn.Module, batch: torch.Tensor) -> torch.Tensor:
    with torch.inference_mode():
        return model(batch.to("cuda", non_blocking=True)).cpu()


async def infer(x: torch.Tensor) -> torch.Tensor:
    if QUEUE.full():
        raise OverloadedError()        # mapped to 503 with Retry-After
    fut: asyncio.Future[torch.Tensor] = asyncio.get_running_loop().create_future()
    await QUEUE.put((x, fut))
    return await asyncio.wait_for(fut, timeout=2.0)
```

Load test with Locust and compute cost per 1,000 predictions:

```python
# locustfile.py
from locust import HttpUser, between, task

class ChurnUser(HttpUser):
    wait_time = between(0.05, 0.2)

    @task
    def predict(self) -> None:
        self.client.post("/v1/churn:predict", json={"items": [SAMPLE_REQUEST]})

# cost per 1k = (instance $/hour) / (sustained requests/second at target p95 × 3600) × 1000
```

## Advanced Topics

- **ONNX export** (`torch.onnx.export`/`skl2onnx`) and ONNX Runtime sessions with graph optimizations; validate numerical parity.
- **Quantization:** dynamic int8 for transformers on CPU; measure accuracy deltas on the evaluation set.
- **Kubernetes:** Deployments with readiness/liveness probes, resource requests/limits, HPA on CPU or custom metrics (queue depth, latency), PodDisruptionBudgets, GPU node pools with taints.
- **Serverless GPUs and scale-to-zero** trade cold starts for cost.
- **Multi-model endpoints** for many small models; **model caching** strategies.
- **LLM serving:** vLLM or managed endpoints; continuous batching, token streaming, KV cache memory sizing.

## Common Mistakes

| Mistake | Fix |
|---|---|
| `async def` endpoint calling `model.predict` directly | `def` endpoint or executor (AR-21) |
| Loading the model per request | Load once in `lifespan` |
| Readiness reports OK before the model loads | Ready only after load + warm-up (PR-10) |
| Re-implemented preprocessing in the API | Serve the full training pipeline or shared feature package (AR-30) |
| Unbounded batch size or queue | Limits, `429/503` with `Retry-After` |
| Real-time serving for daily decisions | Batch inference |
| Image with build tools, running as root | Multi-stage, non-root (SE-42) |
| GPU instance for a small linear model | Measure; CPU is usually enough |

## Best Practices

- Version the API and return `model_version` in responses for traceability.
- Load test against stated targets before launch (PR-32); record results.
- Roll out with canary or shadow; rollback by alias (PR-40).

## Performance

- Profile end to end: deserialization, feature transforms and serialization often cost more than the model.
- Batch vectorized predictions; tune workers vs threads vs memory; pin BLAS threads per worker to avoid oversubscription (`rules/performance.md` PE-33).

## Security

- Input validation with strict size limits; authentication and rate limits on inference endpoints (SE-01, SE-33).
- Load artifacts only from the trusted registry, verified by version and hash (SE-10, SE-12).
- Model inversion/extraction: limit returned detail (scores vs full probability vectors), rate limit, monitor unusual query patterns (`ai-security`).
- If `engineering-mentor` is installed, run `/engineering-mentor:api-review` and `/engineering-mentor:security-review` on the inference API; otherwise apply `rules/security.md`.

## Testing

- API tests for validation errors and limits; parity test (served predictions equal offline pipeline predictions on fixtures); load tests in a staging environment (`rules/testing.md` TE-20, TE-31).

## Production

- Dashboards: latency percentiles, throughput, errors, saturation (CPU/GPU/memory/queue), predictions by version.
- Capacity plan with autoscaling bounds and cost alerts (PR-42); runbooks for overload and rollback.

## Exercises

1. **(Beginner)** Serve a scikit-learn pipeline with FastAPI; add health and readiness endpoints.
2. **(Intermediate)** Load test sync vs async-blocking endpoints and explain the latency difference.
3. **(Intermediate)** Export a PyTorch model to ONNX, verify parity, and compare latency on CPU.
4. **(Advanced)** Implement dynamic batching with backpressure and show throughput gains and graceful overload behavior at 2× peak.

## Mini Projects

Model serving platform and scalable inference API (`context/projects/production.md`, P1 and P2).

## Official Documentation

- FastAPI lifespan: https://fastapi.tiangolo.com/advanced/events/ · MLflow model registry: https://mlflow.org/docs/latest/ml/model-registry/
- ONNX Runtime: https://onnxruntime.ai/docs/ · PyTorch serialization: https://docs.pytorch.org/docs/stable/notes/serialization.html
- Docker: https://docs.docker.com/ · Dockerfile best practices: https://docs.docker.com/build/building/best-practices/ · Kubernetes: https://kubernetes.io/docs/home/
- Amazon SageMaker: https://docs.aws.amazon.com/sagemaker/ · Amazon Bedrock: https://docs.aws.amazon.com/bedrock/ · vLLM: https://docs.vllm.ai/

Last verified: FastAPI and MLflow roots verified 2026-12-17; others listed in `context/official-documentation.md`.

## Related Skills

- `mlops` — registry, monitoring, retraining.
- `python-backend` — API fundamentals.
- `python-performance` — profiling the serving path.
- `ai-security` — threats to deployed models.
