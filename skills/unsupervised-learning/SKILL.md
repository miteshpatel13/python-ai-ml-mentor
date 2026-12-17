---
name: unsupervised-learning
description: Unsupervised learning — clustering with k-means, DBSCAN/HDBSCAN, hierarchical clustering and Gaussian mixtures; choosing k and validating clusters (silhouette, stability, business interpretability); dimensionality reduction with PCA, and t-SNE/UMAP for visualization only; anomaly detection with Isolation Forest and robust statistics; customer segmentation. Use for segmentation, finding structure without labels, reducing feature dimensions, or anomaly detection.
---

# Unsupervised Learning

> **Resource paths:** files named here (`rules/…`, `context/…`) are relative to the plugin root, `${CLAUDE_PLUGIN_ROOT}`, not to the project being worked on.

## Purpose

Find useful structure in unlabeled data — segments, compressed representations, anomalies — and validate it, since there is no label to tell you when you are wrong.

## Scope

**In scope:** clustering, dimensionality reduction, anomaly detection, validation of unsupervised results.

**Out of scope:** labeled prediction (`supervised-learning`); embeddings from neural models (`embeddings`); the general ML workflow (`machine-learning`).

## When to Use

- Customer or product segmentation.
- Too many correlated features; visualization of high-dimensional data.
- Fraud, fault or outlier detection without labels.

## Prerequisites

`machine-learning`, `mathematics-for-ml` (distances, eigenvectors), `feature-engineering` (scaling).

## Learning Objectives

1. Prepare features for distance-based methods (scaling, transforms).
2. Fit k-means and DBSCAN and explain their assumptions.
3. Choose and justify k with multiple criteria including stability.
4. Use PCA for compression and explain explained variance.
5. Detect anomalies and evaluate them with whatever labels or expert review exist.

## Core Concepts

**Distances depend on scale and representation.** Without scaling, the feature with the largest range dominates. Skewed amounts usually need a log transform.

**k-means** minimizes within-cluster squared distances; assumes roughly spherical, similarly sized clusters; sensitive to initialization (k-means++ and multiple `n_init` mitigate) and outliers.

**DBSCAN** groups dense regions (`eps` radius, `min_samples`) and labels sparse points as noise (−1); finds arbitrary shapes; struggles with varying densities (HDBSCAN handles those).

**Gaussian mixtures** give soft (probabilistic) membership and elliptical clusters; choose components with BIC.

**Hierarchical clustering** builds a dendrogram; useful for small data and for seeing structure at multiple levels.

**Validation without labels:** silhouette score (cohesion vs separation), Davies–Bouldin, stability across seeds/subsamples (adjusted Rand index), and above all whether segments are distinct and actionable for the business.

**PCA** projects onto orthogonal directions of maximum variance (see `mathematics-for-ml`). Use explained variance to choose components. **t-SNE/UMAP** preserve local neighborhoods for 2D visualization; distances and cluster sizes in their plots are not meaningful — never cluster on t-SNE output for decisions.

**Anomaly detection:** Isolation Forest isolates rare points with few random splits; Local Outlier Factor compares local density; robust z-scores for univariate signals. Anomaly ≠ fraud; scores need review and, where possible, labels to evaluate precision.

## Implementation

RFM segmentation with k-means and model selection:

```python
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

rfm = customers[["recency_days", "frequency", "monetary"]]
prep = make_pipeline(FunctionTransformer(np.log1p, feature_names_out="one-to-one"), StandardScaler())
Z = prep.fit_transform(rfm)

rows = []
for k in range(2, 9):
    km = KMeans(n_clusters=k, n_init=10, random_state=0).fit(Z)
    rows.append({"k": k, "inertia": km.inertia_, "silhouette": silhouette_score(Z, km.labels_, sample_size=10_000, random_state=0)})
print(pd.DataFrame(rows))

# stability across seeds (acceptance criterion in context/projects/intermediate.md I2)
labels = [KMeans(n_clusters=4, n_init=10, random_state=s).fit_predict(Z) for s in range(5)]
print("min ARI across seeds:", min(adjusted_rand_score(labels[0], l) for l in labels[1:]))

customers["segment"] = labels[0]
profile = customers.groupby("segment")[["recency_days", "frequency", "monetary"]].median()
profile["size"] = customers["segment"].value_counts().sort_index()
print(profile)
```

DBSCAN with an `eps` chosen from the k-distance plot:

```python
from sklearn.cluster import DBSCAN
from sklearn.neighbors import NearestNeighbors

k = 10
dists, _ = NearestNeighbors(n_neighbors=k).fit(Z).kneighbors(Z)
knee_candidates = np.sort(dists[:, -1])          # plot this; eps ≈ the "elbow"
db = DBSCAN(eps=0.5, min_samples=k).fit(Z)
print("clusters:", len(set(db.labels_) - {-1}), "noise share:", np.mean(db.labels_ == -1).round(3))
```

PCA with explained variance:

```python
from sklearn.decomposition import PCA

pca = make_pipeline(StandardScaler(), PCA(n_components=0.95, random_state=0)).fit(X_train)
print("components for 95% variance:", pca[-1].n_components_)
```

Anomaly detection:

```python
from sklearn.ensemble import IsolationForest

iso = IsolationForest(n_estimators=300, contamination="auto", random_state=0).fit(X_train)
scores = -iso.score_samples(X_new)                  # higher = more anomalous
review_queue = X_new.assign(anomaly_score=scores).nlargest(50, "anomaly_score")
```

## Advanced Topics

- **HDBSCAN** (`sklearn.cluster.HDBSCAN`, scikit-learn 1.3+) for varying densities without choosing `eps`.
- **Clustering on embeddings** from text or images (`embeddings`), with cosine distance.
- **Mini-batch k-means** for millions of rows.
- **Semi-supervised anomaly detection** when a few labeled anomalies exist; evaluate precision@k with expert review.
- **Feature weighting** to encode business priorities in segmentation.

## Common Mistakes

| Mistake | Fix |
|---|---|
| Clustering unscaled features | Transform skew, then scale |
| Choosing k by the elbow alone | Combine silhouette, stability and interpretability |
| Treating t-SNE/UMAP clusters as real groups | Visualization only |
| One-hot categorical features in k-means | Use k-prototypes, Gower distance, or embeddings |
| Single k-means run | `n_init` ≥ 10; check stability |
| Calling every anomaly fraud | Human review; measure precision |
| PCA fitted on all data before a supervised split | Fit inside the pipeline (`rules/ml-quality.md` ML-11) |

## Best Practices

- Define what an actionable segment looks like before clustering.
- Report segment profiles with sizes, medians and distinguishing features.
- Check stability over seeds and time windows; document instability (ML-22).
- Seed everything (ML-30).

## Performance

- k-means is roughly linear in n; DBSCAN depends on neighbor search (fine up to around 10⁵–10⁶ points in low dimensions); use `MiniBatchKMeans` and sampling for silhouette on large data.
- PCA with `svd_solver="randomized"` for large matrices.

## Security

- Segments can encode sensitive attributes indirectly (proxies for ethnicity or health); review segment use for fairness and legal constraints before targeting people (`rules/ml-quality.md` ML-23).
- Anomaly detectors can be evaded by adversaries who learn the normal profile; combine with rules and monitoring.

## Testing

- Deterministic labels with fixed seeds; tests that preprocessing handles zeros and missing values; stability tests as in the project acceptance criteria.

## Production

- Assign new customers to segments with the fitted pipeline (`predict`), not by re-clustering.
- Re-cluster on a schedule and map new clusters to old ones; monitor segment size drift.

## Exercises

1. **(Beginner)** Cluster a 2D synthetic dataset with k-means and DBSCAN; explain where each fails.
2. **(Intermediate)** Choose k for RFM segmentation with three criteria and justify the final choice.
3. **(Intermediate)** Use PCA to compress 50 features to 95% variance and compare a downstream model's score and speed.
4. **(Advanced)** Build an anomaly detector for transactions and evaluate precision@50 with a labeled sample.

## Mini Projects

Customer segmentation (`context/projects/intermediate.md`, I2).

## Official Documentation

- Clustering: https://scikit-learn.org/stable/modules/clustering.html
- Decomposition (PCA): https://scikit-learn.org/stable/modules/decomposition.html
- scikit-learn user guide: https://scikit-learn.org/stable/user_guide.html

Last verified: listed in `context/official-documentation.md`; scikit-learn root verified 2026-12-17.

## Related Skills

- `feature-engineering` — preparing features for distance methods.
- `supervised-learning` — when labels exist.
- `embeddings` — clustering text and images.
- `machine-learning` — workflow and governance.
