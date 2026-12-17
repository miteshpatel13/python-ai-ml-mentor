# Technology Selection Guide

Default choices for Python and AI/ML work, with the conditions that change them. The rule behind every row: **choose the simplest option that meets measured requirements** (`rules/architecture.md` AR-40) and record significant choices (AR-41). Versions change; check `official-documentation.md` before pinning.

## Python environment and tooling

| Need | Default | Choose otherwise when |
|---|---|---|
| Python version | Newest supported release all critical wheels support (`rules/python-coding-standards.md` PY-01/02) | A platform (AWS Lambda runtime, a managed notebook, CUDA build) supports only an older supported version |
| Dependency and env management | uv (fast resolver, lock file, Python installs) | The team standard is Poetry, PDM or pip-tools; keep it — consistency beats novelty |
| Lint + format | Ruff | Project already standardized on Black + Flake8 + isort and migration has no budget |
| Type checker | mypy (strict for new packages) or Pyright | Pyright when the team uses VS Code/Pylance heavily and wants faster checks |
| Tests | pytest + coverage.py; Hypothesis for invariants | Existing `unittest` suites: run them under pytest, don't rewrite |

## Backend

| Need | Default | Choose otherwise when |
|---|---|---|
| HTTP API | FastAPI + Pydantic v2 | Django when you need admin, ORM, auth and forms out of the box for a CRUD-heavy product |
| ORM / SQL | SQLAlchemy 2.0 + Alembic | Raw SQL via a driver for a handful of hot, hand-tuned queries; keep them parameterized |
| Database | PostgreSQL | MySQL when that is the organization's platform; SQLite for single-user tools and tests of pure logic |
| Cache, rate limits, locks | Redis | In-process cache (`functools.lru_cache`, `cachetools`) for single-instance, non-shared data |
| Background jobs | A queue: Celery (mature) or a lighter Redis-based queue | FastAPI `BackgroundTasks` only for short, losable, fire-and-forget work in the same process |
| Scheduling | The platform scheduler (cron, EventBridge, Kubernetes CronJob) | An orchestrator (Airflow, Prefect, Dagster) once you have dependent, multi-step data pipelines |

**For Node/NestJS teams:** a FastAPI service is a reasonable sidecar for model inference while business APIs stay in NestJS. Put the contract (OpenAPI) first and keep authentication at the gateway or the NestJS side; the Python service still validates input and authorizes (`rules/security.md` SE-30).

## Data

| Need | Default | Choose otherwise when |
|---|---|---|
| In-memory tabular analysis | pandas | Polars for larger-than-comfortable data or heavy groupby/join workloads where speed matters; DuckDB for SQL over files |
| Storage format | Parquet | CSV only for interchange with humans and legacy systems |
| Data validation | Explicit checks or pandera | A data-quality platform when many pipelines share rules |
| Visualization | Matplotlib + seaborn for analysis | Plotly or a BI tool for interactive dashboards for non-technical users |

## Machine learning

| Problem | Start with | Move to |
|---|---|---|
| Tabular classification/regression | Baseline → regularized linear model → gradient boosting (`HistGradientBoosting*`, LightGBM, XGBoost) | Deep learning only with very large data or multimodal input |
| Time-series forecasting | Seasonal naive baseline → gradient boosting on lag features or a statistical model | Deep models when many related series and enough history justify them |
| Clustering / segmentation | k-means on scaled features with a justified k | DBSCAN/HDBSCAN for irregular shapes and noise; Gaussian mixtures for soft assignment |
| Recommendations | Popularity and item-item similarity baselines | Matrix factorization or two-tower models once interaction data is large |
| Text classification | TF-IDF + logistic regression baseline | Fine-tuned small transformer; an LLM with few-shot prompting when labels are scarce |
| Images | Pretrained CNN/ViT with transfer learning | Training from scratch almost never |
| Hyperparameter search | Randomized search with cross-validation | Optuna for expensive models and larger spaces |

## Deep learning

| Need | Default | Notes |
|---|---|---|
| Framework | PyTorch | TensorFlow/Keras when the organization's models and serving already use it |
| Pretrained models | Hugging Face Hub (pinned revision, `safetensors`) | Review license and model card before use |
| Training at scale | PyTorch + Accelerate or Lightning | Distributed training only after single-GPU efficiency is proven |
| Optimized inference | Plain PyTorch with `inference_mode` | ONNX Runtime, quantization or a serving engine when measured latency/cost require it |

## Generative AI

| Need | Default | Choose otherwise when |
|---|---|---|
| Model access | A hosted API behind your own thin client interface | Self-hosted open-weight models (vLLM) for data-residency, cost at very high volume, or offline needs |
| Orchestration | Plain Python functions around the provider SDK | LangGraph/LlamaIndex/LangChain when you need their specific features (graph state, connectors) and accept the dependency |
| Embeddings | A hosted embedding model or a Sentence Transformers model evaluated on your queries | Domain fine-tuned embeddings when retrieval metrics plateau |
| Vector store | pgvector in your existing PostgreSQL | A dedicated vector database (Qdrant, etc.) for very large collections, heavy filtering at scale, or multi-tenant isolation features |
| Search | Hybrid (BM25 + vector) with a reranker, chosen by evaluation | Pure vector search only if evaluation shows no loss |
| Adaptation | Prompting → RAG → fine-tuning (LoRA/QLoRA) | Fine-tune when you need a style/format/behavior the model can't follow reliably, not to add frequently changing knowledge |
| Tool integration | MCP when the tools should be reusable across AI clients | Direct function calling for a single application's private tools |
| Evaluation | Versioned dataset + deterministic checks + calibrated LLM-as-judge | Human review for high-stakes outputs |

## Production

| Need | Default | Choose otherwise when |
|---|---|---|
| Experiment tracking + registry | MLflow | The cloud platform's native registry (SageMaker) if the team is all-in on it |
| Container | Docker multi-stage image, non-root | — |
| Runtime on AWS | ECS on Fargate for APIs | SageMaker endpoints for managed model hosting and autoscaling; Lambda for light, spiky CPU inference within its limits; EKS when the organization already runs Kubernetes |
| GPU serving | A managed GPU endpoint or a GPU node group | Batch jobs for offline inference; never keep GPUs idle for low traffic |
| Monitoring | Prometheus/OpenTelemetry metrics + logs + drift reports | A managed ML monitoring product when many models need it |
| CI/CD | GitHub Actions (or the org's CI) with lint, types, tests, model gate, image scan | — |
