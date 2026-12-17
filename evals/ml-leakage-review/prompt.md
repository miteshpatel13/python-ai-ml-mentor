---
description: Reviewing a churn training script must find preprocessing leakage, test-set threshold tuning, accuracy on imbalanced data and a random split on temporal data, with canonical severities.
tags: [ml, review, leakage, smoke]
max_turns: 30
timeout_seconds: 600
plugins: ["../.."]
allowed_tools: [Read, Glob, Grep, Skill]
---

Our churn model gets 97% accuracy. Can you review the training script before we ship it? About 4% of customers churn.

```python
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import numpy as np

df = pd.read_csv("customers_monthly_snapshots.csv")   # one row per customer per month, 2023-01 .. 2026-10
X = df.drop(columns=["churned"])                      # includes customer_id, cancellation_date
y = df["churned"]
X = pd.get_dummies(X)
X[X.columns] = StandardScaler().fit_transform(X)
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)
model = RandomForestClassifier().fit(X_train, y_train)
proba = model.predict_proba(X_test)[:, 1]
best_t = max(np.linspace(0, 1, 101), key=lambda t: accuracy_score(y_test, proba > t))
print("accuracy", accuracy_score(y_test, proba > best_t))
```
