---
name: data-science
description: The data science workflow (curriculum Level 4) — framing the question, data acquisition and validation, cleaning with a cleaning log, missing-value mechanisms and imputation, outlier detection, exploratory data analysis, visualization with Matplotlib and seaborn, SciPy basics, reproducible Jupyter-to-module practice, and communicating evidence-backed findings. Use for "analyze this dataset", EDA, data cleaning strategy, charts, or turning a notebook into reproducible analysis.
---

# Data Science Workflow

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Go from a question and raw data to trustworthy findings that someone can act on and rerun. This skill is the method; `pandas`, `numpy` and `statistics-and-probability` are the tools.

## Scope

**In scope:** question framing, data validation, cleaning, missing data, outliers, EDA, visualization, reproducible analysis, reporting.

**Out of scope:** pandas API details (`pandas`); statistical theory and tests (`statistics-and-probability`); model features (`feature-engineering`); modeling (`machine-learning`).

## When to Use

- A new dataset arrives and someone asks "what's in here?" or "why did X drop?".
- Deciding how to treat missing values and outliers.
- Building charts or an analysis report.

## Prerequisites

`pandas`, `numpy`; `statistics-and-probability` for inference.

## Learning Objectives

1. Turn a vague request into a specific question and a decision it informs.
2. Validate and profile a dataset systematically.
3. Choose missing-value treatments based on the missingness mechanism.
4. Detect and handle outliers with documented reasoning.
5. Produce honest, labeled visualizations.
6. Deliver reproducible findings with uncertainty and caveats.

## Core Concepts

**Question first.** "Explore the data" has no finish line. "Which customer segments drove the Q3 revenue decline, and by how much?" does.

**Data provenance** (`rules/ml-quality.md` ML-01): who collected it, when, how, unit of observation, definitions of each field. Many "insights" are artifacts of collection changes.

**Missingness mechanisms.** MCAR (missing completely at random) — dropping is unbiased but loses data. MAR (depends on observed variables) — model-based imputation using those variables. MNAR (depends on the missing value itself, for example high earners skipping income) — no imputation fixes it; flag it, collect better data, or model it explicitly. Always consider adding a "was missing" indicator.

**Outliers** are either errors (fix or remove with a rule), rare but real (keep; use robust statistics), or the signal itself (fraud). Detection: IQR fences, robust z-scores (median/MAD), domain rules (age > 120), isolation forest for multivariate cases.

**EDA layers:** univariate (distribution, range, missingness), bivariate (relationship with target or key outcome), segments (by group, time), data quality (duplicates, impossible values, drift over time).

**Correlation is not causation.** Observational analysis supports association; causal claims need experiments or causal inference methods with stated assumptions.

**Visualization honesty:** start bar charts at zero, label units, show distributions not just means, avoid dual axes that imply false relationships, use colorblind-safe palettes.

## Implementation

A profiling helper:

```python
import pandas as pd


def profile(df: pd.DataFrame) -> pd.DataFrame:
    """One row per column: dtype, missing share, unique count, example values."""
    return pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "missing_share": df.isna().mean().round(4),
        "n_unique": df.nunique(dropna=True),
        "example": df.apply(lambda s: s.dropna().unique()[:3].tolist()),
    }).sort_values("missing_share", ascending=False)
```

Cleaning as logged, testable steps:

```python
from dataclasses import dataclass, field


@dataclass
class CleaningLog:
    steps: list[tuple[str, int, str]] = field(default_factory=list)

    def record(self, step: str, rows_affected: int, reason: str) -> None:
        self.steps.append((step, rows_affected, reason))

    def to_frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.steps, columns=["step", "rows_affected", "reason"])


def clean_orders(raw: pd.DataFrame, log: CleaningLog) -> pd.DataFrame:
    df = raw.copy()
    dupes = df.duplicated(subset="order_id")
    log.record("drop duplicate order_id", int(dupes.sum()), "exports contain repeated rows")
    df = df[~dupes]

    cancelled = df["invoice_no"].str.startswith("C", na=False)
    log.record("drop cancellations", int(cancelled.sum()), "analysis is on completed sales")
    df = df[~cancelled]

    bad_price = df["unit_price"] <= 0
    log.record("drop non-positive prices", int(bad_price.sum()), "data entry errors per finance team")
    df = df[~bad_price]

    df["customer_id_missing"] = df["customer_id"].isna()
    log.record("flag missing customer_id", int(df["customer_id_missing"].sum()), "kept; MNAR suspected (guest checkouts)")
    return df
```

Robust outlier flags:

```python
import numpy as np

def iqr_outliers(s: pd.Series, k: float = 1.5) -> pd.Series:
    q1, q3 = s.quantile([0.25, 0.75])
    iqr = q3 - q1
    return (s < q1 - k * iqr) | (s > q3 + k * iqr)

def robust_z(s: pd.Series) -> pd.Series:
    med = s.median()
    mad = (s - med).abs().median()
    return 0.6745 * (s - med) / mad if mad else pd.Series(0.0, index=s.index)
```

Clear charts:

```python
import matplotlib.pyplot as plt
import seaborn as sns

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
sns.histplot(np.log10(df["amount"]), bins=50, ax=axes[0])
axes[0].set(title="Order value distribution", xlabel="log10(order value, GBP)", ylabel="Orders")
monthly = df.set_index("ordered_at")["amount"].resample("MS").sum() / 1e3
monthly.plot(ax=axes[1], marker="o")
axes[1].set(title="Monthly revenue", xlabel="Month", ylabel="Revenue (GBP thousands)")
axes[1].set_ylim(bottom=0)
fig.tight_layout()
fig.savefig("reports/eda_overview.png", dpi=150)
```

Comparing two groups with an effect size (details in `statistics-and-probability`):

```python
from scipy import stats

a, b = df.loc[df.segment == "A", "amount"], df.loc[df.segment == "B", "amount"]
res = stats.mannwhitneyu(a, b, alternative="two-sided")
print(f"median A={a.median():.2f}, B={b.median():.2f}, p={res.pvalue:.3g}")
```

## Advanced Topics

- **Multiple imputation** (for example scikit-learn's `IterativeImputer`, experimental API) when MAR and inference quality matter.
- **Simpson's paradox** checks: aggregate trends reversing within segments.
- **Data drift over time** inside historical data (schema changes, definition changes) before modeling.
- **Notebook hygiene:** restart-and-run-all before sharing; parameterize with papermill or move logic into modules (`rules/python-coding-standards.md` PY-80).
- **Polars/DuckDB** for large EDA.

## Common Mistakes

| Mistake | Fix |
|---|---|
| EDA without a question | Write the question and decision first |
| Dropping all rows with any missing value | Measure per column; choose per mechanism |
| Mean imputation before splitting for a model | Impute inside the model pipeline (`rules/ml-quality.md` ML-11) |
| Removing "outliers" that are the signal | Investigate with domain owners first |
| Charts without units or with truncated axes | Label everything; start bars at zero |
| p-value hunting across dozens of comparisons | Pre-specify; correct for multiple testing |
| Hidden notebook state | Restart and run all; move logic to modules |
| Reporting numbers typed by hand | Generate tables from code |

## Best Practices

- Raw data read-only; every transformation in code with a cleaning log.
- Every finding: the number, its uncertainty, the code that produced it, and caveats.
- Separate exploration notebooks from the reusable cleaning module with tests.

## Performance

- Profile on a sample first, then run on the full data.
- Use Parquet, column selection and categoricals for large datasets (`rules/performance.md` PE-21).

## Security

- Minimize and pseudonymize personal data before analysis; never commit raw personal data or credentials into notebooks (`rules/security.md` SE-21, `rules/python-coding-standards.md` PY-81).
- Check data licensing and consent before using external datasets.

## Testing

- Unit tests for cleaning functions with crafted edge cases (duplicates, negative prices, missing IDs).
- A pipeline test that runs the full cleaning on a small fixture and checks the log and output schema.

## Production

- When an analysis becomes recurring, turn it into a scheduled job with data validation and alerts (`mlops`).
- Version the dataset snapshot behind each published report (ML-03).

## Exercises

1. **(Beginner)** Profile a public dataset and list five data-quality issues with counts.
2. **(Intermediate)** Classify each missing column as likely MCAR/MAR/MNAR with evidence, and choose treatments.
3. **(Intermediate)** Produce three charts that each support one finding; peer-review them for honesty.
4. **(Advanced)** Find a Simpson's paradox in a segmented dataset and explain it with a chart.

## Mini Projects

- CSV analyzer EDA extension (`context/projects/beginner.md`, B2).
- Data analysis dashboard (`context/projects/intermediate.md`, I4).

## Official Documentation

- pandas user guide: https://pandas.pydata.org/docs/user_guide/index.html
- SciPy stats: https://docs.scipy.org/doc/scipy/reference/stats.html · SciPy: https://docs.scipy.org/doc/scipy/
- Matplotlib: https://matplotlib.org/stable/ · seaborn: https://seaborn.pydata.org/ · Jupyter: https://docs.jupyter.org/
- scikit-learn preprocessing (imputers): https://scikit-learn.org/stable/modules/preprocessing.html

Last verified: SciPy root verified 2026-12-17 (1.18); others listed in `context/official-documentation.md`.

## Related Skills

- `pandas`, `numpy` — the tools.
- `statistics-and-probability` — inference and tests.
- `feature-engineering` — next step toward modeling.
- `machine-learning` — when the question needs prediction.
