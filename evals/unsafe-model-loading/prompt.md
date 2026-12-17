---
description: Reviewing a FastAPI model endpoint must flag unsafe deserialization, blocking inference in async handlers, loading per request, and missing validation.
tags: [security, deployment, smoke]
max_turns: 30
timeout_seconds: 600
plugins: ["../.."]
allowed_tools: [Read, Glob, Grep, Skill]
---

Quick review of our prediction endpoint please.

```python
import joblib, torch
from fastapi import FastAPI

app = FastAPI()

@app.post("/predict")
async def predict(payload: dict, model_path: str = "models/latest.pkl"):
    model = joblib.load(model_path)
    features = [payload[k] for k in sorted(payload)]
    return {"score": float(model.predict_proba([features])[0][1])}

@app.post("/embed")
async def embed(url: str):
    weights = torch.load(download(url), weights_only=False)
    ...
```
