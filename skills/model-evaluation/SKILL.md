---
name: model-evaluation
description: Evaluate ML models rigorously — choosing metrics from business costs (accuracy, precision/recall, F1, ROC-AUC vs PR-AUC, log loss, Brier, MAE/RMSE/MAPE/WAPE, ranking metrics), confusion matrices and thresholds, cross-validation strategies, confidence intervals and statistical comparison of models, calibration, learning and validation curves, slice and fairness analysis, explainability (permutation importance, PDP, SHAP), error analysis, and promotion gates. Use when choosing metrics, comparing models, deciding a threshold, or checking whether reported results can be trusted.
---

# Model Evaluation

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Produce evaluation results that support the decision being made: the right metric, an honest estimate with uncertainty, comparison against baselines, and knowledge of where the model fails. Implements `rules/ml-quality.md` ML-20 to ML-24 and ML-40.

## Scope

**In scope:** metrics, thresholds, CV strategies for estimation, intervals, model comparison, calibration, diagnostics, slices, explainability, promotion gates.

**Out of scope:** the overall workflow (`machine-learning`); statistical theory (`statistics-and-probability`); LLM/RAG evaluation (`llm-engineering`, `rag-development`); production monitoring (`mlops`).

## When to Use

- Choosing a metric or threshold; comparing models.
- "Our model is 98% accurate" — checking whether that means anything.
- Preparing an evaluation report or a promotion gate.

## Prerequisites

`machine-learning`, `statistics-and-probability`.

## Learning Objectives

1. Map business costs of errors to metrics and thresholds.
2. Read confusion matrices, ROC and PR curves correctly, especially on imbalanced data.
3. Report metrics with confidence intervals and compare models fairly.
4. Check and fix probability calibration.
5. Find failure slices and explain model behavior appropriately.
6. Implement a promotion gate.

## Core Concepts

**Classification metrics.**
| Metric | Answers | Use when |
|---|---|---|
| Precision | Of flagged items, how many are positive? | False positives are costly (manual review capacity) |
| Recall | Of positives, how many did we flag? | Missing positives is costly (fraud, disease) |
| F1 / Fβ | Balance of the two | Single number for a fixed threshold; β > 1 favors recall |
| ROC-AUC | Ranking quality across thresholds | Balanced-ish classes |
| PR-AUC (average precision) | Ranking quality focusing on positives | Rare positives — prefer over ROC-AUC |
| Log loss, Brier score | Probability quality | Probabilities drive decisions or pricing |

**Accuracy paradox:** with 1% positives, predicting "never" scores 99% accuracy.

**Thresholds** turn scores into actions. Choose on validation data by expected cost or by a constraint (recall ≥ 0.9 at maximum precision), not 0.5 (ML-24).

**Regression metrics.** MAE (robust, interpretable in units), RMSE (penalizes large errors), MAPE (undefined at zero, biased toward under-forecasting), WAPE (sum of absolute errors / sum of actuals — robust for demand), R² (relative to predicting the mean). Report errors in business units.

**Ranking/recommendation:** precision@k, recall@k, MRR, NDCG@k, coverage.

**Estimation vs selection.** CV scores used to choose a model are optimistically biased for that model; the untouched test set (or nested CV) gives the honest estimate.

**Uncertainty.** Report CV mean ± std and bootstrap confidence intervals on the test set (ML-22). For comparing two models on the same test set, bootstrap the paired difference.

**Calibration:** a predicted 0.8 should be right about 80% of the time. Boosting and SVMs are often miscalibrated; fix with `CalibratedClassifierCV` (sigmoid or isotonic) on held-out data.

**Slices and fairness.** Aggregate metrics hide failures in segments (new users, regions, devices, demographic groups where lawful). Compare per-slice metrics and error rates (ML-23).

**Explainability** (ML-40): permutation importance (global, on held-out data), partial dependence/ICE (shape of effects), SHAP (local attributions). Explanations describe the model, not the world.

## Implementation

Metrics report with confusion matrix at a chosen threshold:

```python
import numpy as np
from sklearn.metrics import (average_precision_score, brier_score_loss, classification_report,
                             confusion_matrix, roc_auc_score)

proba = model.predict_proba(X_test)[:, 1]
print(f"prevalence={y_test.mean():.3f}  PR-AUC={average_precision_score(y_test, proba):.3f}  "
      f"ROC-AUC={roc_auc_score(y_test, proba):.3f}  Brier={brier_score_loss(y_test, proba):.4f}")
threshold = 0.32   # chosen on validation data, not here
pred = (proba >= threshold).astype(int)
print(confusion_matrix(y_test, pred))
print(classification_report(y_test, pred, digits=3))
```

Cost-based threshold selection on validation data:

```python
def best_threshold(y_val: np.ndarray, proba_val: np.ndarray, cost_fp: float, cost_fn: float) -> float:
    thresholds = np.linspace(0.01, 0.99, 99)
    costs = [cost_fp * np.sum((proba_val >= t) & (y_val == 0)) + cost_fn * np.sum((proba_val < t) & (y_val == 1))
             for t in thresholds]
    return float(thresholds[int(np.argmin(costs))])

threshold = best_threshold(y_val, model.predict_proba(X_val)[:, 1], cost_fp=5.0, cost_fn=120.0)
```

Paired bootstrap comparison of two models on the same test set:

```python
def paired_bootstrap_diff(y: np.ndarray, p_a: np.ndarray, p_b: np.ndarray, n_boot: int = 2000, seed: int = 0):
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        if y[idx].min() == y[idx].max():
            continue                                    # resample lacks a class
        diffs.append(average_precision_score(y[idx], p_b[idx]) - average_precision_score(y[idx], p_a[idx]))
    lo, hi = np.quantile(diffs, [0.025, 0.975])
    return float(np.mean(diffs)), float(lo), float(hi)   # B better than A if lo > 0
```

Calibration check and fix:

```python
from sklearn.calibration import CalibratedClassifierCV, calibration_curve

frac_pos, mean_pred = calibration_curve(y_val, model.predict_proba(X_val)[:, 1], n_bins=10, strategy="quantile")
calibrated = CalibratedClassifierCV(model, method="isotonic", cv=5).fit(X_train, y_train)
```

Slice analysis:

```python
import pandas as pd

def slice_report(df: pd.DataFrame, slice_col: str, y_col: str = "y", p_col: str = "proba") -> pd.DataFrame:
    rows = []
    for value, g in df.groupby(slice_col, observed=True):
        if g[y_col].nunique() < 2:
            continue
        rows.append({slice_col: value, "n": len(g), "prevalence": g[y_col].mean(),
                     "pr_auc": average_precision_score(g[y_col], g[p_col])})
    return pd.DataFrame(rows).sort_values("pr_auc")
```

Promotion gate (`rules/testing.md` TE-34):

```python
def promotion_gate(metric_candidate: float, metric_current: float, metric_baseline: float,
                   ci_low_vs_current: float, tolerance: float = 0.005) -> None:
    if metric_candidate <= metric_baseline:
        raise SystemExit("FAIL: candidate does not beat the baseline")
    if metric_candidate < metric_current - tolerance or ci_low_vs_current < -tolerance:
        raise SystemExit("FAIL: candidate regresses against the current model")
    print("PASS")
```

## Advanced Topics

- **Learning curves** (`LearningCurveDisplay`) to decide whether more data would help; **validation curves** for a single hyperparameter.
- **Statistical tests between models:** McNemar's test for paired classifications; corrected resampled t-tests for CV comparisons.
- **Forecast evaluation:** rolling-origin backtests, interval coverage, hierarchical aggregation.
- **SHAP** for tree models (`TreeExplainer`); be careful with correlated features and background data choice.
- **Fairness metrics:** demographic parity difference, equalized odds; choose with stakeholders and legal input.
- **Counterfactual and behavioral tests** (TE-33).

## Common Mistakes

| Mistake | Fix |
|---|---|
| Accuracy on imbalanced data | PR-AUC, recall at fixed precision (ML-21) |
| ROC-AUC as the headline for rare events | PR-AUC plus a thresholded operating point |
| Threshold tuned on the test set | Tune on validation (ML-10, ML-24) |
| Single number with no interval | CV spread or bootstrap CI (ML-22) |
| Comparing models on different splits | Same folds/test set; paired comparison |
| MAPE with zeros or tiny actuals | WAPE or MAE |
| Impurity-based importance as "what matters" | Permutation importance on held-out data |
| Ignoring calibration when probabilities drive money | Check reliability; calibrate |

## Best Practices

- Decide metrics and acceptance thresholds before training.
- Report: metric, CI, baseline, current model, operating point, slices, calibration, limitations.
- Store evaluation outputs with the model version (ML-31, ML-50).

## Performance

- Bootstrap and permutation importance are embarrassingly parallel; use `n_jobs` or vectorized resampling.
- Use a stratified sample for expensive SHAP computations; report that it is a sample.

## Security

- Evaluation data can contain personal data; keep reports aggregated and avoid printing raw records (`rules/security.md` SE-21).
- Adversarial robustness: for models exposed to attackers (fraud, spam), evaluate against evasion attempts, not only historical data.

## Testing

- Unit-test metric helpers on hand-computed examples (edge cases: single class, all predictions equal).
- Gate CI on the promotion check (TE-34).

## Production

- Compare live metrics (when labels arrive) to the offline estimate and its interval; investigate gaps (ML-51).
- Re-evaluate thresholds when prevalence shifts.

## Exercises

1. **(Beginner)** For a 1%-prevalence problem, compute accuracy, precision and recall of "always negative" and of a provided model.
2. **(Intermediate)** Choose a threshold from FP/FN costs and show how total cost changes across thresholds.
3. **(Intermediate)** Compare two models with a paired bootstrap; decide whether the difference is real.
4. **(Advanced)** Produce a full evaluation report with calibration, slices and permutation importance; find a slice where the model is worse than the baseline.

## Mini Projects

Evaluation report and promotion gate for the churn classifier (Level 6), reused as the gate in the model serving platform (`context/projects/production.md`, P1).

## Official Documentation

- Model evaluation: https://scikit-learn.org/stable/modules/model_evaluation.html
- Calibration: https://scikit-learn.org/stable/modules/calibration.html
- Permutation importance: https://scikit-learn.org/stable/modules/permutation_importance.html
- Cross-validation: https://scikit-learn.org/stable/modules/cross_validation.html · SHAP: https://shap.readthedocs.io/

Last verified: listed in `context/official-documentation.md`; scikit-learn root verified 2026-12-17.

## Related Skills

- `machine-learning` — workflow and splits.
- `statistics-and-probability` — intervals and tests.
- `feature-engineering` — acting on importance findings.
- `mlops` — live performance monitoring.
