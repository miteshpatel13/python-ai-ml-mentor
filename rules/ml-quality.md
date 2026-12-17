# ML Quality (`ML`)

Mandatory for every machine learning implementation, review and tutorial example that claims to produce a usable model.

## Data

- **ML-01 (MUST)** Know the data before modeling: source, collection period, unit of observation, label definition, known biases, and licensing or consent constraints. Write them down.
- **ML-02 (MUST)** Validate data on load: schema (columns, dtypes), ranges, missing-value rates, duplicates, and label distribution. Fail or alert on violations rather than silently continuing.
- **ML-03 (MUST)** Version the training data (a content hash, a snapshot path, or a data versioning tool) so every model can be traced to the exact data it saw.

## Splits and leakage

- **ML-10 (MUST)** Split into train, validation and test sets before any fitted preprocessing. The test set is used once, for the final estimate, never for model or threshold selection.
- **ML-11 (MUST)** Fit every data-dependent transform (scalers, imputers, encoders, feature selection, target encoding, oversampling) on training folds only. Use `Pipeline`/`ColumnTransformer` so cross-validation refits them per fold.
- **ML-12 (MUST)** Match the split to the data's structure: time-ordered splits (`TimeSeriesSplit`, no shuffling) for temporal data; grouped splits (`GroupKFold`) when rows share an entity (user, patient, store); stratification for imbalanced classes.
- **ML-13 (MUST)** Remove features that would not be available at prediction time (future information, post-outcome fields, IDs that encode the label) and deduplicate across splits.
- **ML-14 (SHOULD)** Treat a suspiciously high score as a leakage bug until proven otherwise; check feature importances and per-feature correlations with the target.

## Baselines and metrics

- **ML-20 (MUST)** Compare against a simple baseline (majority class, mean, seasonal naive, linear model) on the same split. A model that does not beat the baseline meaningfully is not shipped.
- **ML-21 (MUST)** Choose metrics from the business cost of errors, and state them before training: e.g. PR-AUC and recall at a fixed precision for rare positives, MAE/MAPE/WAPE for forecasts, calibrated probabilities when scores drive decisions. Accuracy alone is not acceptable for imbalanced problems.
- **ML-22 (MUST)** Report uncertainty: cross-validation mean and spread, or confidence intervals (bootstrap) on the test estimate.
- **ML-23 (SHOULD)** Evaluate on slices (segments, regions, devices, demographic groups where lawful) to find where the model fails; check fairness where decisions affect people.
- **ML-24 (SHOULD)** Choose decision thresholds on validation data from the cost of false positives and false negatives, not the default 0.5.

## Reproducibility

- **ML-30 (MUST)** Seed every source of randomness (Python `random`, NumPy `Generator`, framework seeds, `random_state` arguments) and record the seeds.
- **ML-31 (MUST)** Track each experiment: code version (git SHA), data version, parameters, metrics, environment (lock file), and artifacts — with an experiment tracker such as MLflow, or at minimum a structured log.
- **ML-32 (SHOULD)** A training run is a script or pipeline, not a notebook executed by hand, so it can be rerun.

## Explainability and validation

- **ML-40 (SHOULD)** Provide model explanations appropriate to the risk: coefficients or permutation importance for global behavior; SHAP or similar for individual decisions where people are affected. Explanations are diagnostics, not proof of causality.
- **ML-41 (MUST)** Never call a model production-ready because training finished. Production readiness requires `production-readiness.md` (PR) to pass.

## Operation

- **ML-50 (MUST)** Register each deployable model with version, lineage, metrics, intended use and known limitations (a model card).
- **ML-51 (MUST)** Monitor in production: input data drift and schema violations, prediction distribution, latency and errors, and — when labels arrive — live performance against the offline estimate. Define alert thresholds and an owner.
- **ML-52 (SHOULD)** Define a retraining policy (schedule or trigger) and a rollback path to the previous model version.
- **ML-53 (MUST)** Budget inference latency and resource use (memory, CPU/GPU, cost per prediction) and verify them under realistic load before release.
