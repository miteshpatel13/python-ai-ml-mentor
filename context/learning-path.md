# Learning Path: Python to Production AI Engineering

Nine levels, each building on the previous ones. The `python-tutor` agent and the `/python-ai-ml-mentor:learn` and `:assess` commands follow this file. Levels are completed by **demonstrated understanding** (rubric scores in `assessment-rubrics.md`), not by reading topics.

```text
L1 Python Foundation ─► L2 Advanced Python ─► L3 Backend Engineering ─────────────┐
        │                                                                          │
        └─► L4 Data Science ─► L5 Mathematics for ML ─► L6 Machine Learning ─► L7 Deep Learning ─► L8 Generative AI ─► L9 AI Production
```

Levels 3 and 4 can run in parallel after Level 2. Level 9 needs Level 3 and at least one of Levels 6–8.

**Fast track for experienced JavaScript/TypeScript developers.** Take the Level 1 diagnostic (`/python-ai-ml-mentor:assess level-1`). Skip topics scored 3 or higher, but still complete every Level 1 assignment: Python's semantics differ from JavaScript in ways that cause subtle bugs (truthiness, mutable default arguments, integer division, scoping, iteration protocol, reference semantics of lists and dicts).

## Progress tracking

Claude has no built-in memory of a learner's progress between sessions. Progress persists in a plain file the learner owns:

- File: `python-ml-progress.md` in the learner's working directory (or a path they choose).
- `/python-ai-ml-mentor:learn` and `:assess` read it at the start and append a dated entry at the end, after asking the learner before the first write.
- Format: one section per level with topic scores (0–4), submitted assignments, mini-project status, and the next recommended topic.

```markdown
# Python & AI/ML progress — <learner name>
## Level 1 — Python Foundation (in progress)
| Topic | Score | Evidence | Date |
|---|---|---|---|
| Functions and scope | 3 | exercise 2 solved; explained closures correctly | 2026-12-17 |
Next: dictionaries and comprehension patterns
```

---

## Level 1 — Python Foundation

**Skill:** `python-foundation` · **Prerequisites:** none

**Objectives.** Write, run and debug small Python programs in a virtual environment; use built-in types and control flow idiomatically; structure code into functions, classes and modules; handle errors and files; read and write JSON and CSV; add type hints.

**Topics.** Installation and environment setup (python.org or a version manager, `venv`, `uv`); variables, dynamic typing and references; numeric types, `bool`, `None`; operators including `//`, `%`, `**`, `is` vs `==`; `if`/`elif`/`else` and `match`; `for`, `while`, `range`, `enumerate`, `zip`, `break`/`continue`/`else`; strings, f-strings, slicing; lists, tuples, sets, dictionaries; functions, default and keyword arguments, `*args`/`**kwargs`; lambda; recursion; list/dict/set comprehensions; OOP: classes, `__init__`, instance vs class attributes, inheritance, `super()`, dunder methods; exceptions; modules and packages; file handling with `with` and `pathlib`; `json` and `csv`; `pip`, `pyproject.toml`, dependency pinning; type hints; dataclasses; enumerations.

**Assignments.**
1. Temperature and unit converter CLI with input validation and tests.
2. Word-frequency counter over a text file using `collections.Counter`, with a top-N option.
3. Inventory model: `Product` dataclass, `Category` enum, an `Inventory` class with add/remove/search, custom exceptions.
4. JSON ↔ CSV converter that preserves types and reports malformed rows.

**Knowledge checks.** Why is `def f(x=[])` a bug? Difference between `is` and `==`? What does `for ... else` do? When is a tuple better than a list? What does `if __name__ == "__main__":` do? Why use `with open(...)`?

**Mini project.** CLI expense tracker (`projects/beginner.md`).

**Completion criteria.** Average rubric score ≥ 2.5 with no dimension below 2; all assignments pass their tests; the learner can explain mutability and references without notes.

## Level 2 — Advanced Python

**Skills:** `python-advanced`, `python-testing`, `python-performance`, `python-project-architecture` · **Prerequisites:** Level 1

**Objectives.** Use the iteration protocol, decorators, context managers and closures to write reusable abstractions; reason about memory, the GIL and concurrency choices; write async code correctly; profile before optimizing; test with pytest including mocks and fixtures; type-check with mypy or Pyright.

**Topics.** Iterators and generators, `yield from`, `itertools`; decorators with `functools.wraps` and parameters; context managers (class-based and `contextlib`); closures and `nonlocal`; descriptors and properties; metaclasses and `__init_subclass__` (and when not to use them); reference counting and the cyclic garbage collector; the GIL and the free-threaded build; `threading`, `multiprocessing`, `concurrent.futures`; `asyncio`, `async`/`await`, tasks, `TaskGroup`, timeouts, cancellation; profiling with `cProfile`, `tracemalloc`, `timeit`; CPython internals (bytecode with `dis`, object model); advanced typing (generics, `Protocol`, `TypeVar`, `ParamSpec`, overloads); pytest fixtures, parametrization, `monkeypatch`, `unittest.mock`.

**Assignments.**
1. A `@retry` decorator with exponential backoff, jitter and an exception allow-list, fully tested with a fake clock.
2. A streaming log analyzer with generators that processes a multi-GB file in constant memory.
3. A concurrent URL checker in three versions (threads, asyncio, processes) with measured timings and an explanation of the results.
4. Profile and speed up a provided slow function by 10× without changing its output; show before/after measurements.

**Knowledge checks.** Why does threading not speed up CPU-bound Python on the default build? What happens to an exception inside a task in a `TaskGroup`? When does a generator's `finally` run? What does a descriptor's `__get__` receive? Why is a mocked test that only asserts calls weak?

**Mini project.** File processing utility (`projects/beginner.md`) built with generators, a plugin registry and full tests.

**Completion criteria.** Average ≥ 2.5; concurrency assignment includes measurements and a correct explanation; coverage of the utility ≥ 85% with failure paths tested.

## Level 3 — Python Backend Engineering

**Skills:** `python-backend`, `python-project-architecture`, `python-testing` · **Prerequisites:** Level 2

**Objectives.** Build a layered FastAPI service with validated input, authentication and authorization, a relational database through SQLAlchemy 2.0 and Alembic, Redis caching, background jobs, structured logging, consistent errors and status codes, tests at every layer, and a production container.

**Topics.** FastAPI routing, dependencies, lifespan; Pydantic v2 models and settings; SQLAlchemy 2.0 ORM (`Mapped`, `select`), sync and async sessions; PostgreSQL and MySQL drivers; Alembic migrations; Redis caching and rate limiting; REST design and HTTP status codes; OAuth2 password flow and JWT, password hashing, resource ownership checks; background work (FastAPI `BackgroundTasks` vs a job queue such as Celery); async database operations; API testing with `TestClient`/`httpx` and dependency overrides; Docker; structured logging; error handling; OpenAPI documentation.

**Assignments.**
1. Notes API with CRUD, pagination, per-user ownership and full error mapping (400/401/403/404/409/422).
2. Add Redis caching with explicit invalidation and a measured latency improvement.
3. Move a slow export to a background job with idempotency and status polling.
4. Containerize with a multi-stage, non-root image and a health check.

**Knowledge checks.** When should a FastAPI handler be `def` instead of `async def`? Why does a migration need to be backward compatible with the running version? 401 vs 403? How do you prevent IDOR in a `GET /notes/{id}` route?

**Mini project.** Data analysis dashboard API (`projects/intermediate.md`), or the backend for the CLI expense tracker turned into a multi-user service.

**Completion criteria.** Average ≥ 2.5; security and testing dimensions ≥ 3; all endpoints have success and error tests including another user's resource.

## Level 4 — Data Science

**Skills:** `numpy`, `pandas`, `data-science`, `feature-engineering` · **Prerequisites:** Level 1 (Level 2 recommended)

**Objectives.** Load, validate, clean, transform, analyze and visualize tabular data reproducibly; explain findings with appropriate statistics and charts.

**Topics.** NumPy arrays, dtypes, broadcasting, vectorization, random generators; pandas Series/DataFrame, indexing with `loc`/`iloc`, Copy-on-Write semantics, groupby, merge/join, reshape (pivot, melt), time series, categorical data; SciPy basics; Matplotlib and seaborn; Jupyter workflow and its limits; data cleaning; missing values (mechanisms and imputation); outlier detection (IQR, z-score, robust methods, domain rules); exploratory data analysis; transformation; first feature engineering.

**Assignments.**
1. Vectorize three loop-based computations with NumPy and verify identical results.
2. Clean a messy real dataset (for example a public city open-data CSV) with a written cleaning log.
3. EDA report: distributions, relationships, missingness, segments, three evidence-backed findings.
4. Reproducible notebook → module refactor with tests for the cleaning functions.

**Knowledge checks.** What does broadcasting do with shapes `(3, 1)` and `(4,)`? Why does chained assignment fail under Copy-on-Write? MCAR vs MAR vs MNAR? Why can mean imputation distort a model?

**Mini project.** CSV analyzer (`projects/beginner.md`) extended with an EDA report, or the data analysis dashboard (`projects/intermediate.md`).

**Completion criteria.** Average ≥ 2.5; cleaning is reproducible from raw data by one command; every finding cites the computation behind it.

## Level 5 — Mathematics for ML

**Skills:** `mathematics-for-ml`, `statistics-and-probability` · **Prerequisites:** Level 4 (NumPy)

**Objectives.** Use linear algebra, probability, statistics and calculus to explain how models learn, and verify each idea numerically in NumPy.

**Topics.** Scalars, vectors, matrices, tensors; dot product, norms, matrix multiplication as composition; systems of equations; eigenvalues, eigenvectors and SVD (link to PCA); probability rules, conditional probability, independence, Bayes' theorem; random variables, distributions (Bernoulli, binomial, Poisson, normal, exponential); expectation; mean, median, mode; variance and standard deviation; covariance and correlation; sampling and the central limit theorem; confidence intervals and hypothesis tests; derivatives, gradients, partial derivatives, the chain rule; gradient descent and its variants; convexity and optimization.

**Assignments.**
1. Implement linear regression three ways (normal equation, `lstsq`, gradient descent) and compare.
2. Bayes' theorem calculator for a diagnostic-test scenario with a base-rate explanation.
3. Numerical gradient checker comparing finite differences with analytic gradients.
4. Bootstrap confidence interval for a model metric.

**Knowledge checks.** Why is the normal equation numerically worse than `lstsq`? What does an eigenvector of a covariance matrix represent? Why does a high-accuracy test with a rare condition still give many false positives? What does the learning rate control?

**Mini project.** "Gradient descent from scratch" visual notebook backed by tested functions.

**Completion criteria.** Average ≥ 2.5; each concept is demonstrated in code and explained in words.

## Level 6 — Machine Learning

**Skills:** `machine-learning`, `supervised-learning`, `unsupervised-learning`, `feature-engineering`, `model-evaluation` · **Prerequisites:** Levels 4 and 5

**Objectives.** Frame a problem as ML (or decide it should not be), build leakage-safe scikit-learn pipelines, compare against baselines with appropriate metrics and cross-validation, tune, explain and package a model.

**Topics.** AI vs ML vs DL; supervised, unsupervised, reinforcement learning (overview); linear and logistic regression; decision trees; random forests and gradient boosting; SVM; KNN; Naive Bayes; k-means; DBSCAN; PCA; feature selection; feature scaling; cross-validation strategies; overfitting/underfitting, bias and variance; hyperparameter optimization; evaluation metrics and calibration; model persistence and deployment overview.

**Assignments.**
1. Churn classifier with a `Pipeline`, stratified CV, baseline comparison, PR-AUC and a cost-based threshold.
2. Demonstrate leakage: show an inflated score from scaling before splitting, then fix it.
3. Customer segmentation with k-means and DBSCAN; justify k and interpret clusters.
4. Hyperparameter search with nested CV or a held-out validation set, with time and score reporting.

**Knowledge checks.** Why must the scaler be inside the pipeline? When is accuracy misleading? How do you split time-series data? What does a learning curve tell you? Why is the test set used once?

**Mini projects.** Sales prediction, customer segmentation, recommendation engine (`projects/intermediate.md`).

**Completion criteria.** Average ≥ 2.5; every model passes the `ml-quality.md` checklist items ML-10 to ML-24; leakage assignment correctly diagnosed.

## Level 7 — Deep Learning

**Skills:** `deep-learning`, `neural-networks`, `pytorch`, `transformers` · **Prerequisites:** Level 6

**Objectives.** Build, train, debug and evaluate neural networks in PyTorch; understand backpropagation; choose architectures for images, sequences and text; use GPUs efficiently.

**Topics.** Artificial neurons and perceptrons; activation functions; forward propagation; backpropagation and autograd; loss functions; optimizers (SGD, momentum, Adam/AdamW) and schedules; regularization (weight decay, dropout, early stopping, data augmentation, normalization); CNNs; RNNs, LSTM, GRU; attention; transformers; PyTorch tensors, modules, `DataLoader`, training loops, checkpoints; TensorFlow/Keras fundamentals for reading other codebases; GPU computing, mixed precision, `torch.compile`.

**Assignments.**
1. MLP from scratch in NumPy with manual backprop, verified against PyTorch autograd.
2. CNN image classifier with augmentation, validation curves and a confusion matrix.
3. LSTM vs a 1D-CNN vs a gradient-boosting baseline on a time-series task.
4. Fine-tune a small pretrained transformer for text classification and compare with TF-IDF + logistic regression.

**Knowledge checks.** Why do vanishing gradients happen and what mitigates them? What does `model.eval()` change? Why call `optimizer.zero_grad()`? What does attention compute?

**Mini project.** Demand forecasting or document classifier (`projects/advanced.md`).

**Completion criteria.** Average ≥ 2.5; the learner can debug a training run that does not converge (overfit-one-batch test, gradient norms, learning-rate checks).

## Level 8 — Generative AI

**Skills:** `natural-language-processing`, `generative-ai`, `llm-engineering`, `prompt-engineering`, `embeddings`, `vector-databases`, `rag-development`, `fine-tuning`, `ai-agents`, `mcp-development`, `ai-security` · **Prerequisites:** Level 7 (Level 3 for building services)

**Objectives.** Build LLM applications that are grounded, evaluated, secure and cost-aware: prompts, structured output, embeddings, retrieval, RAG, tool calling, agents and MCP servers; decide when fine-tuning is justified.

**Topics.** NLP fundamentals; language models and decoding; transformer architecture; tokenization; embeddings and vector similarity; vector databases and ANN indexes; prompt engineering; context windows; LLM inference parameters and cost; RAG architecture; hybrid search; reranking; fine-tuning, LoRA and QLoRA; AI agents and orchestration; function/tool calling; MCP; evaluation and guardrails.

**Assignments.**
1. Structured extraction with schema validation, retries and an evaluation set of 50 labeled documents.
2. Retrieval evaluation: compare two chunking strategies and two embedding models by recall@5 and MRR.
3. RAG chatbot with citations, access control and injection tests.
4. MCP server exposing two read-only tools with validated input, used from an MCP client.

**Knowledge checks.** Why is prompt injection not solved by a better system prompt? What do you measure for retrieval vs generation? When is fine-tuning better than RAG? What must a tool do before executing a sensitive action?

**Mini projects.** RAG chatbot, document intelligence application, AI agent with tools (`projects/advanced.md`).

**Completion criteria.** Average ≥ 2.5; security dimension ≥ 3; every application has an evaluation dataset and passes the `ai-quality.md` MUST items.

## Level 9 — AI Production Engineering

**Skills:** `mlops`, `model-deployment`, `ai-security`, `python-backend`, `python-performance` · **Prerequisites:** Level 3 and one of Levels 6–8

**Objectives.** Take a model or LLM feature to production: serving, versioning, tracking, pipelines, monitoring and drift detection, containers and orchestration, AWS deployment, CI/CD, GPU infrastructure, security, cost and reliability.

**Topics.** Model serving patterns; FastAPI model APIs; batch vs real-time inference; model versioning and registries; experiment tracking with MLflow; data pipelines; monitoring and drift detection; Docker; Kubernetes; AWS deployment (ECS/Fargate, SageMaker, Bedrock, Lambda trade-offs); CI/CD for ML; GPU infrastructure and autoscaling; security; cost optimization; reliability and observability.

**Assignments.**
1. Track experiments in MLflow and promote a model through the registry with a gated comparison.
2. Serve the model with FastAPI: versioned artifact, health/readiness, input validation, batching option, load test with p95 targets.
3. Drift monitor that compares live feature distributions to training and alerts.
4. CI pipeline: lint, type check, tests, model gate, image build and scan.

**Knowledge checks.** Batch vs real-time: how do you decide? What is training/serving skew and how do you prevent it? What should trigger a rollback? How do you estimate inference cost per 1,000 requests?

**Mini projects.** Model serving platform, scalable inference API, end-to-end ML pipeline, AI-powered business application (`projects/production.md`).

**Completion criteria.** Average ≥ 3; the project passes `rules/production-readiness.md` with evidence for every MUST item.
