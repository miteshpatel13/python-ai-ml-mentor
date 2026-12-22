# Production Readiness (`PR`)

A Python service, data pipeline, model or LLM feature is called **production-ready** only when every applicable MUST item below is satisfied, or explicitly waived by the owner with a recorded reason. "Training finished", "tests pass locally" and "the demo works" are not readiness.

Use this file as a checklist; report each item as PASS, FAIL, N/A or NOT VERIFIED. Unverified items are not passes.

## Code and build

- **PR-01 (MUST)** Lint, format, type check and tests pass in CI on the exact commit being released (`python-coding-standards.md`, `type-safety.md`, `testing.md`).
- **PR-02 (MUST)** Dependencies are locked and scanned; the image is reproducible from the lock file and runs as non-root (`SE-40`, `SE-42`).
- **PR-03 (MUST)** Configuration and secrets come from the environment or a secrets manager; startup fails fast on invalid config (`TS-21`, `SE-20`).

## Service behavior

- **PR-10 (MUST)** Health endpoints: liveness (process is up) and readiness (dependencies and model loaded).
- **PR-11 (MUST)** Graceful shutdown: stop accepting work, finish or requeue in-flight work, close pools.
- **PR-12 (MUST)** Timeouts on every outbound call; retries only for idempotent operations, with backoff and a cap.
- **PR-13 (MUST)** Correct HTTP status codes and a consistent error body; no internal details leaked (`SE-32`).
- **PR-14 (MUST)** Input validation, authentication, authorization and rate limiting on every exposed endpoint (`SE`).

## Observability

- **PR-20 (MUST)** Structured logs with correlation IDs, no secrets or personal data.
- **PR-21 (MUST)** Metrics for request rate, errors, latency percentiles and saturation; for models, prediction distribution and drift; for LLMs, tokens and cost.
- **PR-22 (SHOULD)** Distributed tracing across service, database, model and LLM calls (for example OpenTelemetry).
- **PR-23 (MUST)** Alerts with owners and runbooks for the failure modes that matter.

## Data and models

- **PR-30 (MUST)** ML quality gate passed (`ml-quality.md`): validated data, leakage-safe evaluation, baseline comparison, appropriate metrics with uncertainty, reproducible run, registered model with lineage and model card.
- **PR-31 (MUST)** GenAI quality gate passed (`ai-quality.md`): evaluation gate green on the release candidate, spending allowance enforced on customer-facing features, injection and permission tests, cost and latency within budget, pinned model versions.
- **PR-32 (MUST)** Latency, throughput and memory measured under realistic load against stated targets (`PE-01`).
- **PR-33 (MUST)** Monitoring for drift and live quality, with a retraining or rollback plan.
- **PR-34 (MUST)** Database migrations are backward compatible with the running version and reversible, or have a documented forward-fix plan.

## Release

- **PR-40 (MUST)** A deployment strategy that limits blast radius (rolling, canary, blue-green or shadow for models) and a tested rollback to the previous version.
- **PR-41 (MUST)** Deployment and operations are documented: how to deploy, configure, scale, roll back, and rotate secrets.
- **PR-42 (SHOULD)** Capacity and cost estimates for expected load, with autoscaling limits.

If `engineering-mentor` is installed, also run its Release Checklist (`context/checklists/Release Checklist.md`) through its review skills; otherwise this file is the full checklist.
