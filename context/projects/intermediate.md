# Intermediate Projects (Levels 3–6)

All ML projects must satisfy `../../rules/ml-quality.md`; acceptance criteria below add project-specific targets. Metrics thresholds are relative to a baseline because absolute targets depend on the dataset version.

## I1. Sales prediction

**Goal.** Predict weekly sales per store for the next 4 weeks.

**Data.** A public retail sales dataset with store, date, promotions and holidays (for example, the Rossmann Store Sales or Walmart M5 competition data), or the UCI Online Retail II transactions aggregated to weekly totals.

**Requirements.**
- Time-based split: train on the earliest periods, validate on the next, test on the most recent 8 weeks; no shuffling.
- Baselines: last-value and seasonal-naive (same week last year).
- Model: gradient boosting on lag, rolling and calendar features computed only from the past.
- Report WAPE and MAE overall and by store segment, with bootstrap intervals.

**Acceptance criteria.**
1. A leakage test proves every feature at time *t* uses data ≤ *t − horizon*.
2. The model beats seasonal-naive WAPE on the test window by a margin larger than the bootstrap interval.
3. The full run is reproducible from one command and logged (params, data hash, git SHA, metrics).
4. A short model card states intended use, limitations and segments where the model underperforms.

## I2. Customer segmentation

**Goal.** Segment customers for marketing using RFM (recency, frequency, monetary) and behavioral features.

**Data.** UCI Online Retail II.

**Requirements.**
- Cleaning: cancellations, negative quantities, missing customer IDs, outliers in monetary value (documented decisions).
- Features scaled (log transforms where skewed); k-means with k chosen by inertia, silhouette and business interpretability; compare with DBSCAN or a Gaussian mixture.
- Segment profiles with names, sizes and actionable descriptions.

**Acceptance criteria.**
1. Segments are stable: re-running with 5 seeds gives an adjusted Rand index ≥ 0.8 between runs (or the instability is reported and explained).
2. Each segment profile is backed by a table of feature statistics.
3. Clustering code is a tested module; the notebook only calls it.

## I3. Recommendation engine

**Goal.** Recommend items a user is likely to interact with next.

**Data.** MovieLens (GroupLens) "latest-small" or "100K".

**Requirements.**
- Leave-last-out or time-based split per user.
- Baselines: global popularity; item-item cosine similarity.
- Model: matrix factorization (implicit or explicit) or a nearest-neighbor approach with tuned parameters.
- Metrics: precision@10, recall@10, NDCG@10, catalog coverage; cold-start handling strategy documented.
- Serve top-N recommendations through a FastAPI endpoint with input validation.

**Acceptance criteria.**
1. The model beats popularity on NDCG@10 on the held-out interactions.
2. The API returns in under 100 ms p95 for 50 concurrent users on a laptop (measured).
3. Users not in training get popularity-based results, not an error.

## I4. Data analysis dashboard

**Goal.** A small analytics service and dashboard over a business dataset.

**Data.** UCI Online Retail II or the learner's own anonymized data.

**Requirements.**
- FastAPI backend with endpoints for KPIs (revenue, orders, average order value, retention by cohort), filters by date range and country, pagination.
- PostgreSQL with SQLAlchemy 2.0 and Alembic; heavy aggregations done in SQL with indexes, not in Python loops.
- Frontend: a simple page or a notebook-free dashboard tool; the learner's choice, justified.
- Authentication; each user sees only their organization's data.

**Acceptance criteria.**
1. Every endpoint has tests for success, validation errors, unauthenticated (401), and another organization's data (403/404).
2. KPI queries return in under 300 ms on 1M order lines (measured with `EXPLAIN ANALYZE` evidence).
3. Docker Compose brings up the full stack with one command; the API container runs as non-root.
