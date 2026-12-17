# Architecture Patterns

Reference architectures used by `python-architect`, `ml-engineer`, `genai-engineer` and `mlops-engineer`. Each pattern lists when to use it, its structure and its failure modes. Start with the simplest pattern that fits.

## 1. Layered Python service (default)

**Use when:** any API or worker service.

```text
src/app/
  main.py            # create_app(): FastAPI app, lifespan, routers, middleware
  config.py          # Settings (pydantic-settings), loaded once
  api/               # routers, request/response schemas, dependency wiring
  services/          # use cases: business rules, transactions, orchestration
  domain/            # entities, value objects, pure functions, domain errors
  repositories/      # SQLAlchemy data access behind Protocols
  clients/           # external APIs, model runtimes, LLM providers
  workers/           # background job entry points
tests/
  unit/ integration/ api/
```

Dependencies point inward (`api → services → domain`; `services → repositories/clients` through Protocols). **Failure modes:** business logic leaking into routers; repositories returning ORM objects to the API layer; import-time connections.

## 2. Model inference service

**Use when:** serving a trained model over HTTP.

```text
client ─► FastAPI ─► validate (Pydantic) ─► feature transform (shared package) ─► Predictor ─► postprocess ─► response
                         │                                                     ▲
                         └──── auth, rate limit, logging, metrics             model loaded once at startup (lifespan),
                                                                                versioned artifact from the registry
```

- Load the model in `lifespan`, report readiness only after it loads.
- Run CPU-bound inference in sync handlers or a process pool, never blocking the event loop.
- Return the model version in the response or a header for traceability.
- **Failure modes:** training/serving skew from duplicated feature code; loading "latest" silently; unbounded batch sizes; pickle loaded from an untrusted path.

## 3. Batch inference pipeline

**Use when:** predictions are needed on a schedule (nightly scores, forecasts) and latency is not interactive.

```text
scheduler ─► extract (SQL/Parquet) ─► validate ─► features ─► predict in chunks ─► validate outputs ─► write (idempotent upsert, partitioned by run date) ─► metrics + alerts
```

Idempotent by run ID, restartable per chunk, and output-validated (row counts, null rates, score distribution) before publishing.

## 4. Training pipeline

```text
data snapshot (versioned) ─► validation ─► split (time/group aware) ─► fit Pipeline (CV) ─► evaluate vs baseline & current model
   ─► log run (params, metrics, data hash, git SHA) ─► register candidate ─► promotion gate ─► deploy
```

The promotion gate compares on the same held-out data and blocks regressions (`rules/testing.md` TE-34).

## 5. Retrieval-augmented generation (RAG)

```text
Ingestion:  sources ─► parse ─► clean ─► chunk (with metadata + ACL) ─► embed ─► upsert (vector + keyword index)
Query:      user ─► authn ─► query rewrite (optional) ─► hybrid retrieve (filtered by user's ACL) ─► rerank ─►
            build prompt (instructions + delimited context + question) ─► LLM ─► validate (citations, schema) ─► answer
Evaluation: labeled queries ─► retrieval metrics (recall@k, MRR) + answer metrics (groundedness, correctness) in CI
```

**Failure modes:** missing access control in retrieval; chunk boundaries that split facts; stale indexes after source changes; prompt injection from documents; no retrieval evaluation.

## 6. Tool-using agent

```text
user goal ─► planner/LLM ─► tool call request ─► policy check (allow-list, schema, authz as the user, approval for sensitive actions)
           ─► execute with timeout ─► result (treated as untrusted) ─► LLM ─► … (bounded steps/budget) ─► final answer + audit log
```

Prefer a fixed workflow when steps are known. **Failure modes:** excessive agency, runaway loops and cost, confused-deputy authorization, injected instructions in tool results.

## 7. MCP server

```text
AI client (Claude, IDE, agent) ◄─ MCP (stdio or Streamable HTTP) ─► MCP server ─► your domain services / data
```

Tools are thin adapters over existing services; validation, authorization and rate limiting live in the server, not in the client's goodwill. Stdio servers never write to stdout except protocol messages.

## 8. Asynchronous job processing

```text
API ─► enqueue (job id, idempotency key) ─► 202 Accepted + status URL
worker ─► process (retries with backoff, dead-letter) ─► store result ─► status: done/failed
```

Use for training jobs, document ingestion, long LLM batches and exports.

## 9. Polyglot boundary (Node/NestJS + Python)

```text
NestJS API (auth, business rules) ─► HTTP/gRPC or queue ─► Python inference service (validation, model, metrics)
```

Contract-first (OpenAPI or protobuf), timeouts and retries on the Node side, idempotent Python endpoints, shared correlation IDs, and independent deployments. Node Mentor covers the NestJS side when installed.
