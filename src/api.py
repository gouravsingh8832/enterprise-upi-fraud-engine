import os
import sys
import time
sys.path.append(os.path.abspath("."))

import joblib
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(
    title="Enterprise UPI Fraud Scoring API",
    description="Real-time low-latency fraud risk scoring service with deterministic compliance fallback.",
    version="1.0.0"
)

artifact = joblib.load("models/fraud_pipeline.pkl")
pipeline = artifact["pipeline"]
OPTIMAL_THRESH = artifact["threshold"]

class TransactionRequest(BaseModel):
    step: int = Field(..., ge=1, le=744, description="Simulation hour (1 to 744)")
    type: str = Field(..., pattern="^(TRANSFER|CASH_OUT)$", description="Must be TRANSFER or CASH_OUT")
    amount: float = Field(..., gt=0, description="Transaction amount (> 0)")
    oldbalanceOrg: float = Field(..., ge=0, description="Sender balance before transaction")
    oldbalanceDest: float = Field(..., ge=0, description="Recipient balance before transaction")
    nameDest: str = Field(..., min_length=2, description="Recipient account ID (M... for merchant, C... for customer)")

@app.get("/health")
def health_check():
    return {"status": "healthy", "optimal_threshold": OPTIMAL_THRESH}

@app.post("/score")
def score_transaction(txn: TransactionRequest):
    start = time.perf_counter()
    try:
        df = pd.DataFrame([txn.model_dump()])
        prob = float(pipeline.predict_proba(df)[0][1])

        if prob >= OPTIMAL_THRESH:
            decision = "BLOCK"
        elif prob >= (OPTIMAL_THRESH * 0.5):
            decision = "MANUAL_REVIEW"
        else:
            decision = "APPROVE"

        source = "ML_LGBM_V1"
    except Exception:
        # Deterministic compliance fallback if ML inference fails
        prob = 1.0 if txn.amount > 200000 else 0.0
        decision = "MANUAL_REVIEW" if txn.amount > 200000 else "APPROVE"
        source = "RULE_FALLBACK"

    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    return {
        "fraud_probability": round(prob, 4),
        "decision": decision,
        "threshold_used": OPTIMAL_THRESH,
        "model_source": source,
        "latency_ms": latency_ms
    }
