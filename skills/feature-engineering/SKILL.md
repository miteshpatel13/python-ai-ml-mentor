---
name: feature-engineering
description: Feature engineering for ML without leakage — numeric transforms and scaling, encoding categoricals (one-hot, ordinal, target encoding with cross-fitting), missing-value indicators, date/time and cyclical features, lag and rolling window features with point-in-time correctness, aggregates per entity, text and interaction features, feature selection (filter, embedded, permutation-based), ColumnTransformer and custom transformers, and sharing feature code between training and serving. Use when designing features, choosing encoders or scalers, building time-series features, or reviewing feature code for leakage and training/serving skew.
---

# Feature Engineering

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Turn raw data into informative model inputs that are available at prediction time, computed identically in training and serving, and free of leakage. Good features usually matter more than the algorithm.

## Scope

**In scope:** transforms, encoders, scaling, temporal features, aggregates, selection, scikit-learn transformer design, training/serving consistency.

**Out of scope:** data cleaning (`data-science`); learned representations from neural networks (`embeddings`, `deep-learning`); the overall workflow (`machine-learning`).

## When to Use

- Designing inputs for a tabular model.
- High-cardinality categoricals, time series, entity histories.
- Reviewing feature code for leakage or skew.

## Prerequisites

`pandas` (groupby, merges, time series), `machine-learning` (splits and pipelines).

## Learning Objectives

1. Choose scalers and encoders appropriate to the model family.
2. Build time-based features using only information available at prediction time.
3. Apply target encoding without leaking the target.
4. Implement custom transformers that fit inside pipelines.
5. Select features with methods that do not overfit.
6. Share feature code between training and serving.

## Core Concepts

**Point-in-time correctness.** For each training row with timestamp *t*, a feature may use only data that would have been known at *t* (minus any reporting delay). Violations are the most common leakage in business ML (`rules/ml-quality.md` ML-13).

**Scaling** matters for distance-based and gradient-based models (linear, SVM, KNN, neural networks), not for trees. `StandardScaler` (mean/std), `RobustScaler` (median/IQR, outlier-resistant), `MinMaxScaler`. Log or Yeo-Johnson transforms reduce skew.

**Categorical encoding.**
| Encoder | Use when |
|---|---|
| One-hot | Low cardinality; linear models |
| Ordinal | Ordered categories, or tree models with integer codes |
| Native categorical support | `HistGradientBoosting*`, LightGBM with category dtype |
| Target encoding (`TargetEncoder`, scikit-learn 1.3+) | High cardinality; uses internal cross-fitting in `fit_transform` to avoid leakage |
| Hashing | Very high cardinality / streaming; accepts collisions |

**Missingness can be informative:** add indicators (`SimpleImputer(add_indicator=True)`).

**Dates and cycles:** extract day of week, month, holiday flags, time since events; encode cyclical values with sine/cosine so 23:00 is near 00:00.

**Aggregates per entity** (customer's order count in the last 90 days) must be computed as of each row's timestamp, not over the whole dataset.

**Feature selection** after splitting: filter methods (mutual information), embedded (L1, tree importances), wrapper (RFE), and permutation importance on validation data. Selection done on the full dataset leaks.

**Training/serving skew:** two implementations of the same feature drift apart. One feature module used by both (`rules/architecture.md` AR-30).

## Implementation

`ColumnTransformer` with model-appropriate preprocessing:

```python
from sklearn.compose import ColumnTransformer, make_column_selector
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, PowerTransformer, StandardScaler, TargetEncoder

numeric = make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                        PowerTransformer(method="yeo-johnson"), StandardScaler())
low_card = OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20)
high_card = TargetEncoder(target_type="binary", random_state=0)   # cross-fitted inside fit_transform

preprocess = ColumnTransformer([
    ("num", numeric, make_column_selector(dtype_include="number")),
    ("low", low_card, ["plan", "region"]),
    ("high", high_card, ["merchant_id"]),
]).set_output(transform="pandas")
```

Custom transformer (fits inside pipelines, learns only in `fit`):

```python
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin


class CyclicalDateFeatures(BaseEstimator, TransformerMixin):
    """Adds day-of-week and hour sine/cosine features from a datetime column."""

    def __init__(self, column: str = "event_time") -> None:
        self.column = column

    def fit(self, X: pd.DataFrame, y: object = None) -> "CyclicalDateFeatures":
        return self   # stateless

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        ts = pd.to_datetime(X[self.column])
        out = X.drop(columns=[self.column]).copy()
        for name, values, period in (("dow", ts.dt.dayofweek, 7), ("hour", ts.dt.hour, 24)):
            out[f"{name}_sin"] = np.sin(2 * np.pi * values / period)
            out[f"{name}_cos"] = np.cos(2 * np.pi * values / period)
        return out   # a DataFrame, so column names flow on to the next step
```

Point-in-time entity aggregates with `merge_asof`:

```python
import pandas as pd

# labels: one row per (customer_id, as_of) we want to predict for
orders = orders.sort_values("ordered_at")
labels = labels.sort_values("as_of")

orders["cum_orders"] = orders.groupby("customer_id").cumcount() + 1
orders["cum_spend"] = orders.groupby("customer_id")["amount"].cumsum()

features = pd.merge_asof(
    labels, orders[["customer_id", "ordered_at", "cum_orders", "cum_spend"]],
    left_on="as_of", right_on="ordered_at", by="customer_id",
    direction="backward", allow_exact_matches=False,      # strictly before as_of
)
features[["cum_orders", "cum_spend"]] = features[["cum_orders", "cum_spend"]].fillna(0)
```

Lag/rolling features for forecasting with a forecast horizon:

```python
H = 7  # predicting 7 days ahead: features may only use data up to t - H
g = sales.sort_values("date").groupby("store_id")["units"]
sales["lag_h"] = g.shift(H)
sales["roll28_mean_h"] = g.transform(lambda s: s.shift(H).rolling(28, min_periods=7).mean())
```

A leakage test worth keeping (`rules/testing.md` TE-30):

```python
def test_features_do_not_use_future_data() -> None:
    base = build_features(orders, labels)
    future_orders = orders.assign(amount=orders["amount"].where(orders["ordered_at"] < CUTOFF, 1e9))
    changed = build_features(future_orders, labels[labels["as_of"] <= CUTOFF])
    pd.testing.assert_frame_equal(base[base["as_of"] <= CUTOFF].reset_index(drop=True),
                                  changed.reset_index(drop=True))
```

Permutation-based selection on validation data:

```python
from sklearn.inspection import permutation_importance

result = permutation_importance(model, X_val, y_val, scoring="average_precision", n_repeats=10, random_state=0)
ranked = sorted(zip(X_val.columns, result.importances_mean, result.importances_std), key=lambda r: -r[1])
```

## Advanced Topics

- **Feature stores** (offline/online stores with point-in-time joins) when many models share features in real time.
- **Interaction and polynomial features** for linear models (`PolynomialFeatures`, `SplineTransformer`).
- **Text features:** TF-IDF, then embeddings (`embeddings`) for semantic similarity.
- **Geospatial features:** distances, H3 cells, haversine.
- **Delayed labels and reporting lag:** shift features by the data's real availability delay.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Rolling windows including the current or future rows | `shift` before rolling; respect horizon |
| Entity aggregates over the full dataset | Point-in-time joins (`merge_asof`) |
| Target encoding on full data | `TargetEncoder` inside the pipeline (cross-fitting) |
| Feature selection before splitting | Select inside CV or on training data only (ML-11) |
| Different feature code in serving | One shared module (AR-30) |
| One-hot on 50,000 categories | Target/hash encoding or native categorical support |
| Scaling for tree models "just because" | Unnecessary; spend effort elsewhere |
| IDs used as numeric features | Drop or encode meaningfully; check for label leakage (ML-14) |

## Best Practices

- Write each feature's definition, source, availability time and owner.
- Prefer a few strong, explainable features over hundreds of weak ones.
- Keep transforms inside pipelines; set `set_output(transform="pandas")` for traceable names.
- Test features for leakage and unseen values.

## Performance

- Vectorize feature computations; avoid `groupby().apply` with Python lambdas on large data where `transform` with built-ins works (`rules/performance.md` PE-20).
- Precompute heavy aggregates in batch and serve them from a fast store for real-time inference.

## Security

- Features derived from personal data inherit its sensitivity; avoid protected attributes and their proxies where decisions affect people unless lawful and reviewed (ML-23, `rules/security.md` SE-21).
- Validate external inputs used to compute features at serving time (SE-01).

## Testing

- Unit tests per feature with hand-computed expectations, including empty histories, NaN, unseen categories and boundary timestamps (TE-30).
- A leakage test like the one above for every temporal feature set.

## Production

- Version feature definitions with the model; log feature distributions for drift monitoring (ML-51).
- Handle missing or late upstream data explicitly (defaults, flags, or abstain).

## Exercises

1. **(Beginner)** Add cyclical hour features and compare a linear model with raw vs cyclical encoding.
2. **(Intermediate)** Compare one-hot, target encoding and native categorical support on a high-cardinality column.
3. **(Intermediate)** Build customer 90-day aggregates point-in-time correct; write the leakage test.
4. **(Advanced)** Diagnose a model whose validation score drops 20 points in production; find the training/serving skew in provided code.

## Mini Projects

Sales prediction features (`context/projects/intermediate.md`, I1) and demand forecasting features (`context/projects/advanced.md`, A1), each with a leakage test.

## Official Documentation

- Preprocessing: https://scikit-learn.org/stable/modules/preprocessing.html
- Pipelines and ColumnTransformer: https://scikit-learn.org/stable/modules/compose.html
- Feature selection: https://scikit-learn.org/stable/modules/feature_selection.html
- Permutation importance: https://scikit-learn.org/stable/modules/permutation_importance.html
- pandas user guide: https://pandas.pydata.org/docs/user_guide/index.html

Last verified: listed in `context/official-documentation.md`; scikit-learn root verified 2026-12-17.

## Related Skills

- `pandas` — the data manipulation underneath.
- `machine-learning` — where features enter the pipeline.
- `model-evaluation` — measuring feature impact.
- `mlops` — feature versioning and drift monitoring.
