import os
import time
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel

MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/iforest.joblib"))
bundle = joblib.load(MODEL_PATH)
model = bundle["model"]
feature_cols = bundle["feature_cols"]

PREDICTIONS = Counter("predictions_total", "Nombre de predictions")
ANOMALIES = Counter("anomalies_total", "Nombre d'anomalies detectees")
LATENCY = Histogram("predict_latency_seconds", "Latence de /predict en secondes")

app = FastAPI(title="AIOps Sentinel API")


class Block(BaseModel):
    # Nombre d'occurrences de chaque template pour un bloc, ex: {"E5": 3, "E22": 1}
    counts: dict[str, float]


@app.get("/health")
def health():
    return {"status": "ok", "n_features": len(feature_cols)}


@app.post("/predict")
def predict(block: Block):
    with LATENCY.time():
        row = pd.DataFrame([{c: block.counts.get(c, 0) for c in feature_cols}])
        score = float(model.decision_function(row)[0])
        is_anomaly = bool(model.predict(row)[0] == -1)
    PREDICTIONS.inc()
    if is_anomaly:
        ANOMALIES.inc()
    return {"anomaly": is_anomaly, "score": score}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
