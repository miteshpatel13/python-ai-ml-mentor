# Production Projects (Level 9)

Every production project must pass `../../rules/production-readiness.md` with evidence for each applicable MUST item. The reviewer records PASS / FAIL / N/A / NOT VERIFIED per item.

## P1. Model serving platform

**Goal.** Serve multiple versioned models behind one API with safe rollout.

**Requirements.** MLflow (or equivalent) registry as the source of artifacts; models loaded by name and alias/version at startup; per-model input schemas; health and readiness; canary or shadow rollout of a new version; per-model metrics (latency, errors, prediction distribution); rollback by changing an alias.

**Acceptance criteria.**
1. Promoting a model requires the gate in `rules/testing.md` TE-34 to pass in CI.
2. A shadow deployment logs the candidate's predictions without affecting responses; a comparison report is produced.
3. Rollback to the previous version takes one configuration change and is demonstrated.
4. Load test: stated p95 latency and throughput targets met on the target instance type.

## P2. Scalable inference API

**Goal.** A high-throughput inference endpoint for a deep learning model.

**Requirements.** Dynamic batching with a maximum wait time; GPU or optimized CPU runtime (ONNX Runtime or quantization) chosen by measurement; backpressure (bounded queue, 429/503 with `Retry-After` when full); autoscaling policy; cost per 1,000 inferences reported.

**Acceptance criteria.**
1. Benchmark report comparing at least two runtimes/batch sizes with latency percentiles, throughput and cost.
2. Under 2× expected peak load, the service sheds load gracefully (no crashes, bounded latency for accepted requests).
3. Model artifacts are `safetensors` or ONNX from a pinned, hashed source.

## P3. AI-powered business application

**Goal.** A business workflow augmented with an LLM (for example, invoice processing, lead qualification or support triage) with measurable value.

**Requirements.** Clear success metric agreed before building (time saved, accuracy, deflection rate); LLM component behind an interface with an evaluation set; human-in-the-loop for low confidence; privacy review of data sent to providers; cost budget and monitoring; feature flag for rollout.

**Acceptance criteria.**
1. Offline evaluation meets the agreed threshold before rollout; results recorded.
2. Pilot measurement against the success metric with a comparison group or before/after with caveats.
3. Monthly cost projection at expected volume, with alerts at 80% of budget.
4. Every `ai-quality.md` MUST item has evidence.

## P4. End-to-end ML pipeline

**Goal.** Automate data ingestion → validation → training → evaluation → registration → deployment → monitoring → retraining.

**Requirements.** Orchestrated pipeline (cron + scripts acceptable; an orchestrator if justified); data validation that blocks bad data; experiment tracking; promotion gate; batch or online deployment; drift monitoring with alerts; retraining trigger and rollback.

**Acceptance criteria.**
1. Injecting a schema violation into the raw data stops the pipeline before training, with an alert.
2. Every deployed model is traceable to data hash, code SHA, parameters and metrics.
3. A simulated drift scenario triggers the alert and the documented retraining path.
4. The pipeline is idempotent: re-running a completed step for the same run ID changes nothing.
