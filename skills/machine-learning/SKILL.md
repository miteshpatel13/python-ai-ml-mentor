---
name: machine-learning
description: The end-to-end machine learning workflow (curriculum Level 6) — AI vs ML vs DL, problem framing, supervised/unsupervised/reinforcement learning overview, data splitting by structure (time, groups, stratification), baselines, leakage-safe scikit-learn Pipelines, model selection with cross-validation, bias-variance and over/underfitting, hyperparameter optimization, evaluation, persistence and handoff to deployment, governed by ML quality rules. Use when starting any ML task, deciding whether ML is needed, structuring a training script, or reviewing an ML project end to end.
---

# Machine Learning Workflow

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Run ML projects in an order that produces trustworthy models: frame, split, baseline, pipeline, validate, tune, evaluate once, package. This skill is the backbone; the algorithm and evaluation skills plug into it. It enforces `rules/ml-quality.md`.

## Scope

**In scope:** framing, workflow, splits, baselines, pipelines, model selection, tuning strategy, bias–variance, persistence, ML-specific governance.

**Out of scope:** individual algorithms (`supervised-learning`, `unsupervised-learning`); metrics and statistical comparison (`model-evaluation`); feature design (`feature-engineering`); neural networks (`deep-learning`); deployment (`model-deployment`, `mlops`).

## When to Use

- Any new prediction, classification, ranking, forecasting or clustering task.
- "Should we use ML for this?"
- Reviewing a training script or notebook before trusting its numbers.

## Prerequisites

`pandas`, `numpy`, `statistics-and-probability`, `mathematics-for-ml`.

## Learning Objectives

1. Decide whether ML is appropriate and define target, unit and prediction time.
2. Choose a split strategy that matches the data's structure.
3. Build a leakage-safe `Pipeline` with `ColumnTransformer`.
4. Compare candidate models against baselines with cross-validation.
5. Diagnose overfitting/underfitting with learning and validation curves.
6. Tune hyperparameters without contaminating the test set, and package the result.

## Core Concepts

**AI ⊃ ML ⊃ DL.** AI is the broad goal of intelligent behavior (including rules and search); ML learns patterns from data; deep learning is ML with multi-layer neural networks. Use the least complex approach that meets requirements.

**Learning types.** Supervised (labeled targets: classification, regression), unsupervised (structure: clustering, dimensionality reduction, anomaly detection), reinforcement learning (an agent learns actions from rewards in an environment — powerful but rarely the right first tool for business data).

**Framing.** Target definition, prediction time (what is known when predicting), unit (customer, order, store-day), horizon, the action taken on the prediction, and the cost of each error type.

**Splits** (`rules/ml-quality.md` ML-10, ML-12): train/validation/test; the test set estimates final performance once. Time-ordered data → train on past, validate on future. Repeated entities → group splits. Imbalanced classes → stratify.

**Leakage** (ML-11, ML-13): information unavailable at prediction time entering training or evaluation — fitting scalers on all data, target encoding outside folds, future features, duplicates across splits. It inflates metrics and the model fails in production.

**Baselines** (ML-20): `DummyClassifier`/`DummyRegressor`, seasonal naive for time series, a simple linear model. Without a baseline, a metric has no meaning.

**Bias–variance.** Underfitting (high bias): poor training and validation scores → more capacity, better features. Overfitting (high variance): good training, poor validation → regularization, more data, simpler model. Learning curves show which.

**Pipelines.** A scikit-learn `Pipeline` chains preprocessing and model so `fit` learns transforms on training folds only and `predict` applies them consistently — the main leakage defense and the unit you deploy.

## Implementation

End-to-end classification workflow:

```python
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
df = pd.read_parquet("data/churn_snapshot_2026-11-30.parquet")        # versioned snapshot (ML-03)
target = "churned_next_30d"
numeric = ["tenure_months", "monthly_charges", "support_tickets_90d"]
categorical = ["plan", "payment_method", "region"]
X, y = df[numeric + categorical], df[target]

# 1) hold out the test set first (ML-10)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)

# 2) preprocessing inside the pipeline (ML-11)
preprocess = ColumnTransformer([
    ("num", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)),
                      ("scale", StandardScaler())]), numeric),
    ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20), categorical),
])

candidates = {
    "baseline": DummyClassifier(strategy="prior"),
    "logreg": LogisticRegression(max_iter=2000, class_weight="balanced"),
    "hgb": HistGradientBoostingClassifier(random_state=SEED),
}
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

# 3) compare on training data only, with uncertainty (ML-20, ML-22)
for name, model in candidates.items():
    pipe = Pipeline([("prep", preprocess), ("model", model)])
    scores = cross_validate(pipe, X_train, y_train, cv=cv, scoring="average_precision", n_jobs=-1)
    print(f"{name:9s} PR-AUC {scores['test_score'].mean():.3f} ± {scores['test_score'].std():.3f}")

# 4) fit the chosen model on all training data, evaluate ONCE on test
final = Pipeline([("prep", preprocess), ("model", HistGradientBoostingClassifier(random_state=SEED))])
final.fit(X_train, y_train)
test_pr_auc = average_precision_score(y_test, final.predict_proba(X_test)[:, 1])
print(f"test PR-AUC {test_pr_auc:.3f}  (prevalence {y_test.mean():.3f})")
```

Time-aware split for temporal data:

```python
from sklearn.model_selection import TimeSeriesSplit

df = df.sort_values("snapshot_date")
tscv = TimeSeriesSplit(n_splits=5, gap=1)   # gap guards against adjacency leakage
for train_idx, val_idx in tscv.split(df):
    assert df.iloc[train_idx]["snapshot_date"].max() < df.iloc[val_idx]["snapshot_date"].min()
```

Grouped split when customers appear multiple times:

```python
from sklearn.model_selection import StratifiedGroupKFold

cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
scores = cross_validate(final, X_train, y_train, groups=df.loc[X_train.index, "customer_id"], cv=cv,
                        scoring="average_precision")
```

Hyperparameter search on training data:

```python
from scipy.stats import loguniform, randint
from sklearn.model_selection import RandomizedSearchCV

search = RandomizedSearchCV(
    final,
    param_distributions={
        "model__learning_rate": loguniform(0.01, 0.3),
        "model__max_leaf_nodes": randint(15, 127),
        "model__l2_regularization": loguniform(1e-4, 10),
    },
    n_iter=40, cv=cv, scoring="average_precision", random_state=SEED, n_jobs=-1,
)
search.fit(X_train, y_train)
print(search.best_params_, round(search.best_score_, 3))
```

Persisting with metadata (load only trusted artifacts — `rules/security.md` SE-10):

```python
import json
import subprocess
from pathlib import Path

import joblib
import sklearn

out = Path("artifacts/churn/2026-12-17")
out.mkdir(parents=True, exist_ok=True)
joblib.dump(search.best_estimator_, out / "model.joblib")
(out / "metadata.json").write_text(json.dumps({
    "git_sha": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
    "data_snapshot": "data/churn_snapshot_2026-11-30.parquet",
    "sklearn_version": sklearn.__version__,
    "cv_pr_auc": round(search.best_score_, 4),
    "seed": SEED,
}, indent=2))
```

## Advanced Topics

- **Nested cross-validation** for an unbiased estimate when tuning on small data.
- **Threshold tuning** (`TunedThresholdClassifierCV`, available since scikit-learn 1.5) from a cost function on validation data (ML-24).
- **Probability calibration** (`CalibratedClassifierCV`) when scores drive decisions.
- **Imbalance:** class weights first; resampling only inside CV (imbalanced-learn pipelines).
- **Reinforcement learning:** Markov decision processes, policies, rewards; try Gymnasium environments to learn concepts; prefer bandits for simple online decision problems.
- **Experiment tracking with MLflow** (`mlops`).
- **Model cards** documenting intended use and limitations (ML-50).

## Common Mistakes

| Mistake | Fix |
|---|---|
| Preprocessing fitted before splitting | Everything inside a `Pipeline` (ML-11) |
| Random split on time-series or repeated entities | `TimeSeriesSplit`, group splits (ML-12) |
| Tuning or threshold selection on the test set | Validation folds only; test once (ML-10) |
| No baseline | Dummy and simple models first (ML-20) |
| Accuracy on imbalanced data | PR-AUC, recall at precision, cost-based metrics (ML-21) |
| Suspiciously high score accepted | Treat as leakage until proven otherwise (ML-14) |
| Unseeded runs, untracked data | Seeds, data hash, git SHA (ML-30, ML-31) |
| "Training done = production ready" | Production readiness checklist (ML-41) |

## Best Practices

- Write framing, metric and baseline before modeling.
- Run training as a script with a config, not by hand in a notebook (ML-32).
- Prefer the simplest model within the uncertainty of the best one.
- Record every run.

## Performance

- `HistGradientBoosting*` is fast for large tabular data and handles missing values natively.
- Use `n_jobs=-1` for CV and search; cache pipeline transforms (`Pipeline(memory=...)`) for expensive preprocessing during search.
- Successive halving (`HalvingRandomSearchCV`, experimental) or Optuna for expensive searches.

## Security

- Load model artifacts only from trusted, versioned storage; `joblib`/`pickle` execute code on load (`rules/security.md` SE-10).
- Training data may contain personal data: minimize, document basis for use (SE-21).
- Consider data poisoning when training on user-generated data; validate and monitor inputs.

## Testing

- Pipeline smoke test on tiny data, unseen-category test, determinism test (`rules/testing.md` TE-30 to TE-32).
- Promotion gate comparing candidate vs current vs baseline (TE-34).

## Production

- Hand off with: pipeline artifact, metadata, model card, evaluation report, input schema, expected latency — then `mlops`/`model-deployment` take over.
- Plan monitoring and retraining before launch (ML-51, ML-52).

## Exercises

1. **(Beginner)** Train a baseline and a logistic regression on a scikit-learn dataset; explain why both numbers matter.
2. **(Intermediate)** Show leakage: scale before splitting, measure inflated CV; fix with a pipeline.
3. **(Intermediate)** Plot learning curves for a decision tree at three depths; label underfit/overfit.
4. **(Advanced)** Implement nested CV for a gradient boosting model and compare its estimate with non-nested CV.

## Mini Projects

Sales prediction, customer segmentation and recommendation engine (`context/projects/intermediate.md`, I1–I3).

## Official Documentation

- scikit-learn: https://scikit-learn.org/stable/ · user guide: https://scikit-learn.org/stable/user_guide.html
- Common pitfalls: https://scikit-learn.org/stable/common_pitfalls.html
- Pipelines: https://scikit-learn.org/stable/modules/compose.html · Cross-validation: https://scikit-learn.org/stable/modules/cross_validation.html
- Tuning: https://scikit-learn.org/stable/modules/grid_search.html · Persistence: https://scikit-learn.org/stable/model_persistence.html
- Gymnasium (RL): https://gymnasium.farama.org/

Last verified: scikit-learn root verified 2026-12-17 (1.10); subpages listed in `context/official-documentation.md`.

## Related Skills

- `supervised-learning`, `unsupervised-learning` — algorithms.
- `feature-engineering` — features without leakage.
- `model-evaluation` — metrics, intervals, calibration, slices.
- `mlops` — tracking, registry, deployment, monitoring.
