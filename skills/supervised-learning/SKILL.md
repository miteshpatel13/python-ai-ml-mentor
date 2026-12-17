---
name: supervised-learning
description: Supervised learning algorithms with scikit-learn and gradient boosting — linear and logistic regression with regularization, decision trees, random forests, gradient boosting (HistGradientBoosting, LightGBM, XGBoost), support vector machines, k-nearest neighbors, Naive Bayes — how each works, its assumptions, hyperparameters, scaling needs, strengths, failure modes and how to choose between them. Use when selecting or tuning a classifier or regressor, explaining an algorithm, or debugging a model's behavior.
---

# Supervised Learning

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Know the core supervised algorithms well enough to pick a sensible candidate set, tune the parameters that matter, and explain predictions — instead of trying everything blindly.

## Scope

**In scope:** algorithm mechanics, assumptions, key hyperparameters, selection criteria.

**Out of scope:** workflow, splits and pipelines (`machine-learning`); metrics and comparison (`model-evaluation`); neural networks (`neural-networks`).

## When to Use

- Choosing models for a tabular classification or regression problem.
- "Why does my SVM/KNN perform badly?", "which hyperparameters should I tune?"
- Teaching how an algorithm works.

## Prerequisites

`machine-learning`, `mathematics-for-ml`.

## Learning Objectives

1. Explain the decision function and loss of each algorithm.
2. State which algorithms need feature scaling and why.
3. Tune the few hyperparameters that matter for each.
4. Choose algorithms from data size, feature types, interpretability and latency needs.
5. Diagnose typical failure modes per algorithm.

## Core Concepts

| Algorithm | How it predicts | Needs scaling | Key hyperparameters | Strengths | Weaknesses |
|---|---|---|---|---|---|
| Linear regression (Ridge/Lasso/ElasticNet) | Weighted sum of features | Yes (for regularization) | `alpha`, `l1_ratio` | Fast, interpretable, strong baseline | Only linear relations unless features engineered |
| Logistic regression | Sigmoid of weighted sum → probability | Yes | `C` (inverse regularization), `penalty`, `class_weight` | Calibrated-ish probabilities, interpretable | Linear decision boundary |
| Decision tree | Recursive splits minimizing impurity | No | `max_depth`, `min_samples_leaf` | Interpretable, handles interactions | High variance, overfits |
| Random forest | Average of trees on bootstrap samples with random feature subsets | No | `n_estimators`, `max_features`, `min_samples_leaf` | Robust, little tuning | Large models, slower inference, weaker than boosting on many tabular tasks |
| Gradient boosting | Trees added sequentially to fix residual errors | No | `learning_rate`, number of iterations, leaves/depth, regularization | Usually best on tabular data | More tuning; can overfit noisy labels |
| SVM | Maximum-margin boundary, kernels for non-linearity | Yes | `C`, `kernel`, `gamma` | Strong on small/medium, high-dimensional data | Scales poorly beyond ~10⁵ samples (kernel); probabilities need calibration |
| KNN | Majority vote/average of k nearest training points | Yes | `n_neighbors`, `weights`, metric | No training, simple | Slow prediction, curse of dimensionality |
| Naive Bayes | Bayes' rule assuming conditional feature independence | Depends (Gaussian NB) | `alpha` (smoothing), `var_smoothing` | Very fast, good text baseline | Poor probability calibration |

**Regularization** penalizes complexity: L2 (Ridge) shrinks coefficients; L1 (Lasso) drives some to zero (feature selection); trees regularize through depth and leaf size; boosting through learning rate, shrinkage and early stopping.

**Impurity and splits.** Classification trees use Gini or entropy; regression trees use squared error. Greedy splitting makes single trees unstable — ensembles fix it.

**Bagging vs boosting.** Bagging (random forests) reduces variance by averaging independent trees; boosting reduces bias by sequentially fitting errors, controlled by learning rate and early stopping.

**Kernels.** The RBF kernel lets SVMs draw non-linear boundaries; `gamma` sets how local each point's influence is, `C` trades margin width against training errors.

## Implementation

Regularized linear models with scaling inside the pipeline:

```python
from sklearn.linear_model import LogisticRegression, RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ridge = make_pipeline(StandardScaler(), RidgeCV(alphas=[0.01, 0.1, 1, 10, 100]))
logreg = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000, class_weight="balanced"))
```

Gradient boosting with early stopping (native missing-value and categorical support):

```python
from sklearn.ensemble import HistGradientBoostingClassifier

hgb = HistGradientBoostingClassifier(
    learning_rate=0.05,
    max_leaf_nodes=31,
    min_samples_leaf=40,
    l2_regularization=1.0,
    early_stopping=True,
    validation_fraction=0.1,
    n_iter_no_change=30,
    categorical_features="from_dtype",   # uses pandas category dtype columns
    random_state=42,
)
```

Random forest with out-of-bag estimate:

```python
from sklearn.ensemble import RandomForestRegressor

rf = RandomForestRegressor(n_estimators=500, min_samples_leaf=5, max_features="sqrt",
                           oob_score=True, n_jobs=-1, random_state=42).fit(X_train, y_train)
print("OOB R²:", round(rf.oob_score_, 3))
```

SVM and KNN — scaling is mandatory:

```python
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC

svm = make_pipeline(StandardScaler(), SVC(C=1.0, kernel="rbf", gamma="scale"))
knn = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=15, weights="distance"))
```

Naive Bayes text baseline:

```python
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import ComplementNB

text_clf = make_pipeline(TfidfVectorizer(min_df=2, ngram_range=(1, 2), sublinear_tf=True), ComplementNB(alpha=0.5))
```

Interpreting a linear model's coefficients (after scaling, on comparable units):

```python
import pandas as pd

logreg.fit(X_train_num, y_train)
coefs = pd.Series(logreg[-1].coef_[0], index=X_train_num.columns).sort_values()
print(coefs.tail(5), coefs.head(5))   # association, not causation
```

## Advanced Topics

- **LightGBM / XGBoost** for very large data, custom objectives, ranking (`LambdaMART`) and GPU training; tune `num_leaves`/`max_depth`, `min_child_samples`, `subsample`, `colsample_bytree`, learning rate with early stopping on a validation set.
- **Monotonic constraints** in boosting for domain-consistent behavior (price ↑ ⇒ demand ↓).
- **Quantile regression** (`HistGradientBoostingRegressor(loss="quantile")`) for prediction intervals.
- **Stacking** (`StackingClassifier`) — modest gains, more complexity; justify with evaluation.
- **Generalized linear models** (Poisson, Tweedie) for counts and insurance-style targets.

## Common Mistakes

| Mistake | Fix |
|---|---|
| SVM/KNN/logistic regression on unscaled features | Scale inside the pipeline |
| Fully grown single tree | Limit depth/leaf size, or use ensembles |
| Boosting with many iterations and no early stopping | Early stopping on validation data |
| Interpreting coefficients of correlated features | Regularize; use permutation importance; avoid causal claims |
| Using SVC probabilities uncalibrated | Calibrate or use decision scores |
| KNN on hundreds of features | Reduce dimensions or choose another model |
| Random forest importance (impurity) trusted blindly | Permutation importance on held-out data (`rules/ml-quality.md` ML-40) |

## Best Practices

- Default candidate set for tabular data: dummy baseline → regularized linear model → gradient boosting; add others only with a reason (`context/technology-selection.md`).
- Tune 2–4 influential parameters per model rather than huge grids.
- Prefer the simpler model when scores are within uncertainty (ML-20, ML-22).

## Performance

- Training cost: linear ≪ boosting ≈ forest < kernel SVM. Prediction cost: linear ≪ trees < KNN.
- Large forests and boosting models can be hundreds of MB; measure model size and latency before deployment (ML-53).
- `HistGradientBoosting*` bins features, making it fast on large n.

## Security

- Models can memorize training records (membership inference); avoid training on sensitive identifiers; aggregate or anonymize (`rules/security.md` SE-21).
- Tree models trained on attacker-influenced data can be poisoned; validate training data sources.

## Testing

- Each candidate passes the pipeline smoke test and invariance tests (`rules/testing.md` TE-31, TE-33).
- Monotonicity tests where domain constraints exist.

## Production

- Prefer models with predictable latency; precompute features where possible.
- Record library versions; tree model artifacts are tied to library versions.

## Exercises

1. **(Beginner)** Fit a decision tree at depths 2, 5 and None; plot train vs validation scores.
2. **(Intermediate)** Compare logistic regression with and without scaling on a dataset with mixed scales; explain the difference in convergence and coefficients.
3. **(Intermediate)** Tune `C` and `gamma` for an RBF SVM with a log-scale search; visualize the score surface.
4. **(Advanced)** Compare random forest, HistGradientBoosting and LightGBM on a 1M-row dataset for accuracy, training time, model size and latency.

## Mini Projects

Churn classifier (Level 6 assignment 1) and sales prediction (`context/projects/intermediate.md`, I1).

## Official Documentation

- scikit-learn user guide: https://scikit-learn.org/stable/user_guide.html
- Hyperparameter tuning: https://scikit-learn.org/stable/modules/grid_search.html
- XGBoost: https://xgboost.readthedocs.io/ · LightGBM: https://lightgbm.readthedocs.io/

Last verified: scikit-learn root verified 2026-12-17; others listed in `context/official-documentation.md`.

## Related Skills

- `machine-learning` — workflow and governance.
- `model-evaluation` — choosing between candidates fairly.
- `feature-engineering` — what to feed these models.
- `unsupervised-learning` — when there is no label.
