---
name: pandas
description: pandas for data manipulation — Series and DataFrame, loading CSV/Parquet/SQL with dtypes, indexing with loc/iloc, Copy-on-Write semantics (the only mode in pandas 3) and the default string dtype, missing values, groupby/agg/transform, merge and join validation, reshaping (pivot, melt), time series (resample, rolling, time zones), categoricals, method chaining, memory optimization, and when to switch to Polars or DuckDB. Use when cleaning, transforming or aggregating tabular data, debugging SettingWithCopy/chained-assignment issues, or reviewing pandas code.
---

# pandas

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Manipulate tabular data correctly and efficiently. Most data bugs in ML projects — silent duplicates after a merge, misaligned indexes, wrong time zones, chained assignment — are pandas bugs.

## Scope

**In scope:** pandas API usage, semantics and performance; version differences between 2.x and 3.x.

**Out of scope:** the analysis workflow and EDA method (`data-science`); statistics (`statistics-and-probability`); feature design for models (`feature-engineering`); array math (`numpy`).

## When to Use

- Loading, cleaning, joining, aggregating or reshaping tabular data.
- Warnings or bugs around copies and assignment; slow `apply`.
- Time-series resampling and rolling windows.

## Prerequisites

`python-foundation`, `numpy` (dtypes, broadcasting, boolean masks). Basic SQL helps for joins and groupby.

## Learning Objectives

1. Load data with explicit dtypes, parse dates, and validate the result.
2. Select and assign with `loc`/`iloc` correctly under Copy-on-Write.
3. Use `groupby` with `agg` (reduce) vs `transform` (broadcast back).
4. Merge with `validate=` and indicator columns to catch key problems.
5. Handle time series: time zones, resampling, rolling windows without look-ahead.
6. Reduce memory with categoricals, downcasting and Parquet.

## Core Concepts

**Index alignment.** Arithmetic between Series aligns on index labels, not position. Misaligned indexes produce `NaN` silently. Reset or align indexes deliberately.

**Copy-on-Write (CoW).** In pandas 3.0, CoW is the default and only mode: any DataFrame or Series derived from another behaves as a copy, and modifying it never changes the original. Chained assignment (`df["a"][mask] = 1`) never works under CoW. Always assign with one `loc` call: `df.loc[mask, "a"] = 1`. On pandas 2.x, enable CoW (`pd.options.mode.copy_on_write = True`) to get the same semantics before upgrading.

**String dtype.** pandas 3.0 infers strings as `dtype: str` rather than `object`; missing values are `NaN`. For code that must run on 2.x and 3.x, check with `pd.api.types.is_string_dtype`.

**Missing values.** `NaN` for floats; nullable extension types (`Int64`, `boolean`, `Float64`) use `pd.NA`. `isna()` detects both.

**groupby** splits by keys, applies, combines. `agg` reduces to one row per group; `transform` returns a result aligned to the original rows (for group-relative features); `apply` is flexible and slow.

**Merges** can duplicate rows (many-to-many) or drop them (inner join). `validate="one_to_one"`/`"many_to_one"` raises when keys violate expectations; `indicator=True` shows unmatched rows.

## Implementation

Load with explicit types and validate:

```python
import pandas as pd

orders = pd.read_csv(
    "orders.csv",
    dtype={"order_id": "string", "customer_id": "string", "country": "category", "quantity": "Int32"},
    parse_dates=["ordered_at"],
)
orders["ordered_at"] = orders["ordered_at"].dt.tz_localize("UTC")   # if timestamps are UTC without offset

assert orders["order_id"].is_unique, "duplicate order IDs"
assert (orders["quantity"].dropna() > 0).all(), "non-positive quantities"
print(orders.isna().mean().sort_values(ascending=False).head())      # missingness per column
```

Correct assignment (works on 2.x and 3.x):

```python
orders.loc[orders["country"] == "UK", "vat_rate"] = 0.20      # single loc call
high_value = orders[orders["amount"] > 1000].copy()            # explicit independent frame (clear intent)
high_value["flag"] = True                                       # never affects `orders`
```

Group-level features with `transform` vs reductions with `agg`:

```python
orders["customer_avg_amount"] = orders.groupby("customer_id")["amount"].transform("mean")

summary = (
    orders.groupby(["country", pd.Grouper(key="ordered_at", freq="MS")], observed=True)
    .agg(revenue=("amount", "sum"), orders=("order_id", "nunique"), avg_qty=("quantity", "mean"))
    .reset_index()
)
```

Safe merges:

```python
customers = pd.read_parquet("customers.parquet", columns=["customer_id", "segment", "signup_date"])
enriched = orders.merge(customers, on="customer_id", how="left", validate="many_to_one", indicator=True)
unmatched = enriched["_merge"].eq("left_only").sum()
if unmatched:
    print(f"{unmatched} orders without a customer record")
enriched = enriched.drop(columns="_merge")
```

Time series without look-ahead:

```python
daily = (orders.set_index("ordered_at")["amount"].resample("D").sum())
features = pd.DataFrame({
    "sales": daily,
    "lag_7": daily.shift(7),                                  # value 7 days ago
    "rolling_28_mean": daily.shift(1).rolling(28).mean(),     # only past days, excludes today
})
```

Method chaining for readable pipelines:

```python
clean = (
    raw.rename(columns=str.lower)
    .drop_duplicates(subset="order_id")
    .assign(amount=lambda d: d["unit_price"] * d["quantity"])
    .query("amount > 0")
)
```

## Advanced Topics

- **`pd.merge_asof`** for point-in-time joins (latest value before each timestamp) — essential for leakage-free features.
- **Window functions:** `groupby(...).rolling(...)`, `expanding`, `ewm`.
- **Categoricals** for memory and speed; `observed=True` in groupby to avoid exploding empty categories.
- **PyArrow-backed dtypes** for faster strings and better interoperability.
- **Out-of-core:** chunked reading, Polars lazy frames, DuckDB SQL on Parquet (`context/technology-selection.md`).
- **Schema validation** with pandera at module boundaries (`rules/type-safety.md` TS-31).

## Common Mistakes

| Mistake | Fix |
|---|---|
| Chained assignment `df["a"][m] = v` | `df.loc[m, "a"] = v` |
| Merge silently multiplies rows | `validate=` and row-count checks |
| Rolling features including the current/future row | `shift(1)` before rolling; `merge_asof` for point-in-time |
| Naive and aware timestamps mixed | Localize/convert to UTC at load |
| `iterrows`/`apply(axis=1)` for arithmetic | Vectorized column operations (`rules/performance.md` PE-20) |
| `inplace=True` everywhere | Reassign; it does not save memory and blocks chaining |
| Reading all columns as `object` | Explicit dtypes; Parquet |
| `df.dropna()` without looking at what is dropped | Measure missingness and decide per column |
| groupby on categoricals producing empty combos | `observed=True` |

## Best Practices

- Validate shape, uniqueness, ranges and missingness right after loading (`rules/ml-quality.md` ML-02).
- Write transformations as pure functions `DataFrame -> DataFrame` with tests.
- Keep raw data immutable; write derived data to new files.
- Prefer Parquet for intermediate data.

## Performance

- Vectorize; use `category` for low-cardinality strings; downcast numerics; select only needed columns (PE-21, PE-22).
- `groupby` with built-in aggregations (strings like `"sum"`) is much faster than Python lambdas.
- For data near memory limits, use chunks, Polars or DuckDB.

## Security

- `pd.read_pickle` executes code from untrusted files; use Parquet/CSV for external data (`rules/security.md` SE-10).
- `DataFrame.query`/`eval` with user-controlled strings can be abused; never pass untrusted expressions.
- When writing CSVs opened in spreadsheets, neutralize cells starting with `=`, `+`, `-`, `@` (CSV/formula injection).
- Mask personal data in printed outputs and notebooks (SE-21).

## Testing

- Use `pd.testing.assert_frame_equal` for transformations with small hand-built frames, including NaN, empty frames and duplicated keys (`rules/testing.md` TE-30).
- Test that merges keep row counts as expected.

## Production

- Pin the pandas major version; upgrading 2.x → 3.x changes copy and string semantics — follow the official migration guide and run tests with CoW enabled first.
- Log row counts and null rates at each pipeline stage.

## Exercises

1. **(Beginner)** Load a CSV with explicit dtypes and report missingness and duplicates.
2. **(Intermediate)** Find and fix a merge that duplicates revenue; prove it with `validate=`.
3. **(Intermediate)** Build lag and rolling features for daily sales without look-ahead; write a test that fails if look-ahead is introduced.
4. **(Advanced)** Rewrite a slow `apply`-based cohort retention calculation with vectorized groupby; measure the speed-up.

## Mini Projects

Customer segmentation data preparation (`context/projects/intermediate.md`, I2): clean UCI Online Retail II and compute RFM features with documented decisions and tests.

## Official Documentation

- pandas: https://pandas.pydata.org/docs/ · user guide: https://pandas.pydata.org/docs/user_guide/index.html
- pandas 3.0 migration (CoW, string dtype): https://pandas.pydata.org/docs/user_guide/migration.html
- Scaling to large datasets: https://pandas.pydata.org/docs/user_guide/scale.html
- pandera: https://pandera.readthedocs.io/ · Polars: https://docs.pola.rs/

Last verified: pandas docs and migration guide verified 2026-12-17 (3.1 docs); others listed in `context/official-documentation.md`.

## Related Skills

- `numpy` — the array layer underneath.
- `data-science` — the analysis workflow.
- `feature-engineering` — turning columns into model features safely.
- `python-performance` — profiling data code.
