---
name: mlops
description: MLOps (curriculum Level 9) — reproducible training pipelines, experiment tracking and model registry with MLflow, data and model versioning, model lineage and model cards, CI/CD for ML with promotion gates, orchestration of data and training pipelines, monitoring (service health, data drift, prediction drift, live performance), drift detection methods (PSI, statistical tests), retraining and rollback policies, LLM observability, and cost governance. Use when operationalizing models, setting up tracking/registry/CI, designing monitoring and drift alerts, or assessing an ML system's operational maturity.
---

# MLOps

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Make ML systems reproducible, traceable, safely releasable and observable — so a model's behavior in production is known, and a bad model can be detected and rolled back quickly. Implements `rules/ml-quality.md` ML-30 to ML-53 and `rules/production-readiness.md`.

## Scope

**In scope:** tracking, registry, versioning, pipelines, CI/CD, monitoring, drift, retraining, rollback, cost governance, LLM observability.

**Out of scope:** serving runtimes, containers and cloud platforms (`model-deployment`); model development (`machine-learning`, `deep-learning`); application security (`ai-security`).

## When to Use

- First model going to production; multiple people training models.
- "Which model is in production and what data trained it?"
- Designing monitoring, drift alerts or retraining.

## Prerequisites

`machine-learning` (or `deep-learning`/`generative-ai`), `python-project-architecture`, `model-evaluation`.

## Learning Objectives

1. Track experiments with parameters, metrics, artifacts, data versions and code versions.
2. Register models and promote them through a gated process using aliases.
3. Build a reproducible training pipeline with data validation.
4. Implement CI/CD that tests code, data and models.
5. Detect data and prediction drift and define alert thresholds.
6. Define retraining and rollback procedures.

## Core Concepts

**Maturity path:** manual notebook → scripted training with tracking → automated pipeline with registry and gates → continuous training with monitoring-triggered retraining. Move up only as model count and change frequency justify it.

**Experiment tracking:** each run logs parameters, metrics, artifacts, git SHA, data version and environment (ML-31). MLflow is the default open-source choice; its documentation is split into classic ML (tracking, registry, deployment) and LLMs & agents (tracing, evaluation, prompt management).

**Model registry:** named models with versions; *aliases* (for example `champion`, `challenger`) point serving to a version, so promotion and rollback are alias changes, not redeployments of code (AR-31).

**Lineage and model cards:** for each version, record data snapshot, code, parameters, metrics with intervals, intended use, limitations and owners (ML-50).

**Data versioning:** content hashes or snapshot paths in object storage; tools such as DVC for file-based workflows; table snapshots/time travel in data warehouses.

**Promotion gate:** candidate must beat the baseline and not regress against the champion on the same held-out data (TE-34), plus pass fairness/slice checks where required.

**Monitoring layers** (ML-51): service (latency, errors, throughput), data (schema violations, missing rates, feature distributions), predictions (score distribution, class mix), outcomes (live metrics when labels arrive, often delayed), business KPIs, and cost.

**Drift:** *data drift* — input distribution changes; *concept drift* — the relationship between inputs and target changes; *prediction drift* — output distribution changes. Detect with Population Stability Index (PSI), Kolmogorov–Smirnov or chi-square tests, and domain-specific checks; statistical significance on large samples is not the same as material change, so alert on effect size.

**Retraining policy:** scheduled (weekly/monthly) or triggered (drift beyond threshold, performance drop); always through the same gated pipeline (ML-52).

## Implementation

Experiment tracking and registration with MLflow (verify API details against the MLflow docs for your version):

```python
import subprocess

import mlflow
from mlflow.models import infer_signature
from sklearn.metrics import average_precision_score

mlflow.set_experiment("churn")
with mlflow.start_run(run_name="hgb-2026-12-17") as run:
    mlflow.set_tags({"git_sha": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
                     "data_snapshot": "s3://ml-data/churn/2026-11-30/"})
    mlflow.log_params(search.best_params_ | {"seed": 42})
    model = search.best_estimator_
    pr_auc = average_precision_score(y_test, model.predict_proba(X_test)[:, 1])
    mlflow.log_metrics({"cv_pr_auc": search.best_score_, "test_pr_auc": pr_auc})
    mlflow.sklearn.log_model(model, name="model", signature=infer_signature(X_test, model.predict_proba(X_test)),
                             registered_model_name="churn-classifier")
```

(Older MLflow releases use `artifact_path=` instead of `name=` in `log_model`; follow your installed version.)

Promotion via aliases after the gate passes:

```python
from mlflow import MlflowClient

client = MlflowClient()
candidate = max(client.search_model_versions("name='churn-classifier'"), key=lambda v: int(v.version))
champion = client.get_model_version_by_alias("churn-classifier", "champion")
promotion_gate(metric_candidate=..., metric_current=..., metric_baseline=..., ci_low_vs_current=...)   # from model-evaluation
client.set_registered_model_alias("churn-classifier", "champion", candidate.version)
# rollback = set the alias back to champion.version
```

Serving code loads by alias, never "latest":

```python
model = mlflow.sklearn.load_model("models:/churn-classifier@champion")
```

Population Stability Index for drift monitoring:

```python
import numpy as np


def psi(expected: np.ndarray, actual: np.ndarray, bins: int = 10, eps: float = 1e-6) -> float:
    """PSI between a training (expected) and live (actual) numeric feature; ~<0.1 stable, 0.1–0.25 moderate, >0.25 large."""
    edges = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1)))
    e_counts = np.histogram(expected, edges)[0] / len(expected)
    a_counts = np.histogram(np.clip(actual, edges[0], edges[-1]), edges)[0] / len(actual)
    e_counts, a_counts = np.clip(e_counts, eps, None), np.clip(a_counts, eps, None)
    return float(np.sum((a_counts - e_counts) * np.log(a_counts / e_counts)))


def drift_report(train_df, live_df, features: list[str], threshold: float = 0.2) -> dict[str, float]:
    scores = {f: psi(train_df[f].dropna().to_numpy(), live_df[f].dropna().to_numpy()) for f in features}
    alerts = {f: s for f, s in scores.items() if s > threshold}
    if alerts:
        notify_owner("churn-classifier drift", alerts)        # page/ticket per runbook
    return scores
```

CI for ML (GitHub Actions sketch: code checks, tests, training smoke test, model gate):

```yaml
name: ml-ci
on: [pull_request]
jobs:
  checks:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
      - run: uv sync --locked
      - run: uv run ruff check . && uv run ruff format --check .
      - run: uv run mypy src
      - run: uv run pytest -q
      - run: uv run python -m churn.train --config configs/smoke.yaml      # tiny data, fast
      - run: uv run python -m churn.gate --candidate runs/smoke --baseline configs/baseline.json
```

(Pin action versions to the releases your organization approves.)

## Advanced Topics

- **Orchestrators** (Airflow, Prefect, Dagster, Kubeflow) once pipelines have many dependent steps, backfills and SLAs.
- **Feature stores** for shared, point-in-time-correct features online and offline.
- **Shadow and canary evaluation** of challengers on live traffic.
- **Delayed labels:** proxy metrics and label-join pipelines; estimate performance with importance weighting when labels lag.
- **LLM observability:** trace prompts, retrieval, tool calls, tokens and cost per request (MLflow tracing, OpenTelemetry); evaluation datasets run as a blocking CI gate (`llm-engineering`; `rules/ai-quality.md` AI-50, AI-53, AI-71).
- **Cost governance:** cost per prediction/request, GPU utilization, idle resource detection, budgets with alerts.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Serving "the latest model" | Load by alias/version (AR-31) |
| No data version recorded | Snapshot path or hash per run (ML-03) |
| Retraining by hand in a notebook | Scripted pipeline with the same gate (ML-32) |
| Drift alerts on p-values with huge samples | Effect-size metrics (PSI) and thresholds agreed with owners |
| Monitoring only latency and errors | Add data, prediction, outcome and cost monitoring (ML-51) |
| No rollback tested | Practice alias rollback (PR-40) |
| Alerts without owners or runbooks | Owner and runbook per alert (PR-23) |

## Best Practices

- Everything reproducible from git + data snapshot + lock file + config.
- One pipeline for scheduled and triggered retraining.
- Separate environments (dev/staging/prod) for registry stages and serving.

## Performance

- Batch drift computations on samples; schedule heavy monitoring jobs off-peak.
- Log only what you will use; high-cardinality metrics and full payload logging are expensive.

## Security

- Tracking servers and registries hold models and data references: authenticate, authorize per team, and restrict artifact store access (`rules/security.md`).
- Artifacts are executable for pickle-based flavors; only load from your registry (SE-10).
- Keep personal data out of logged parameters, tags and sample payloads (SE-21).

## Testing

- Pipeline tests on fixture data; gate logic unit tests; drift function tests with synthetic shifts; data validation tests that block bad data (P4 criteria in `context/projects/production.md`).

## Production

- Runbooks: drift alert, performance drop, failed retraining, rollback.
- Regular review of model cards and monitoring thresholds with business owners.

## Exercises

1. **(Beginner)** Track three training runs in MLflow and compare them in the UI.
2. **(Intermediate)** Register two versions, gate promotion with the evaluation from `model-evaluation`, and roll back with an alias.
3. **(Intermediate)** Simulate drift in one feature and tune PSI thresholds so it alerts without false alarms on normal weeks.
4. **(Advanced)** Build a CI pipeline that fails a PR when the candidate model regresses beyond tolerance.

## Mini Projects

End-to-end ML pipeline (`context/projects/production.md`, P4) and model serving platform (P1).

## Official Documentation

- MLflow: https://mlflow.org/docs/latest/ · tracking: https://mlflow.org/docs/latest/ml/tracking/ · model registry: https://mlflow.org/docs/latest/ml/model-registry/
- DVC: https://dvc.org/doc · Evidently: https://docs.evidentlyai.com/
- GitHub Actions: https://docs.github.com/en/actions · OpenTelemetry Python: https://opentelemetry.io/docs/languages/python/
- AWS Well-Architected ML Lens: https://docs.aws.amazon.com/wellarchitected/latest/machine-learning-lens/machine-learning-lens.html

Last verified: MLflow root verified 2026-12-17; subpages and others listed in `context/official-documentation.md`.

## Related Skills

- `model-deployment` — serving, containers and cloud.
- `model-evaluation` — promotion gate metrics.
- `machine-learning` — the training workflow being automated.
- `ai-security` — securing ML infrastructure.
