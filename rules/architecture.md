# Architecture (`AR`)

If `engineering-mentor` is installed, its Architecture Principles and `architecture-review` skill are the global method; these rules add the Python and ML specifics. Otherwise these rules stand on their own.

## Structure

- **AR-01 (MUST)** Separate layers by responsibility: transport (FastAPI routers, CLI, workers) → application services (use cases) → domain (pure logic and types) → infrastructure (database, cache, model runtimes, external APIs). Dependencies point inward; the domain imports nothing from transport or infrastructure.
- **AR-02 (MUST)** Business rules live in services, not in route handlers, ORM models, notebooks, or prompt templates.
- **AR-03 (SHOULD)** Organize by feature (`billing/`, `forecasting/`) once a codebase has more than a handful of modules; keep layers inside each feature.
- **AR-04 (MUST)** No import-time side effects: importing a module must not open connections, load models, read files, or start threads. Do that in an explicit startup (FastAPI `lifespan`, a `main()` function, a factory).
- **AR-05 (MUST)** Dependencies are injected (constructor arguments or FastAPI `Depends`), not reached through module-level globals, so they can be replaced in tests.

## Configuration and state

- **AR-10 (MUST)** One typed settings object, loaded from the environment at startup (12-factor). No configuration read from scattered `os.environ` calls.
- **AR-11 (MUST)** Services are stateless between requests except for explicitly shared, thread-safe resources (connection pools, loaded models). Per-request state lives in the request scope.

## Concurrency

- **AR-20 (MUST)** Choose the concurrency model from the workload: `asyncio` for many concurrent I/O waits, threads for blocking I/O libraries, processes (or native code that releases the GIL) for CPU-bound Python. Free-threaded CPython builds change this only when every dependency supports them; verify before relying on it.
- **AR-21 (MUST)** Never call blocking I/O or CPU-heavy work (model inference, pandas transforms) directly inside an `async def` handler. Use a sync handler (FastAPI runs it in a thread pool), `asyncio.to_thread`, a process pool, or a separate worker.
- **AR-22 (SHOULD)** Long or retryable work (training, batch inference, document ingestion) runs in a background worker or job system with idempotent tasks, not inside a request.

## ML systems

- **AR-30 (MUST)** Separate the training pipeline from the serving path. They share feature code through a versioned package, never by copy-paste, to avoid training/serving skew.
- **AR-31 (MUST)** A served model is an immutable, versioned artifact with recorded lineage (code version, data version, parameters, metrics). The service loads a specific version, never "latest" implicitly.
- **AR-32 (SHOULD)** Hide model runtimes behind an interface (`Predictor` protocol) so the transport layer is independent of scikit-learn, PyTorch, ONNX Runtime or a hosted LLM.
- **AR-33 (MUST)** LLM applications isolate prompts, retrieval, tool execution and output validation as separate components, each testable on its own.

## Simplicity

- **AR-40 (MUST)** Do not overengineer: no microservices, message brokers, vector databases, Kubernetes or agent frameworks unless a requirement needs them. A monolith with clear modules, a relational database and a single process is the default until measured needs say otherwise.
- **AR-41 (SHOULD)** Record significant decisions (database, framework, model family, serving approach) as a short decision record: context, options, decision, consequences.
