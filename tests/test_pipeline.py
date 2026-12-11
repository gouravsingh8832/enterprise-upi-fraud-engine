import os
import sys
sys.path.append(os.path.abspath("."))

import pytest
import pandas as pd
from fastapi.testclient import TestClient
from src.api import app
from src.validate import validate_transactions

client = TestClient(app)

def test_high_risk_drain_transaction():
    payload = {
        "step": 5,
        "type": "TRANSFER",
        "amount": 150000.0,
        "oldbalanceOrg": 151000.0,
        "oldbalanceDest": 1000.0,
        "nameDest": "C112233"
    }
    res = client.post("/score", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["decision"] in ["BLOCK", "MANUAL_REVIEW"]
    assert data["latency_ms"] < 200

def test_normal_daytime_transaction_approved():
    payload = {
        "step": 14,
        "type": "CASH_OUT",
        "amount": 1500.0,
        "oldbalanceOrg": 85000.0,
        "oldbalanceDest": 12000.0,
        "nameDest": "C556677"
    }
    res = client.post("/score", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["decision"] == "APPROVE"

def test_invalid_transaction_type_rejected():
    payload = {
        "step": 10,
        "type": "PAYMENT",
        "amount": 500.0,
        "oldbalanceOrg": 2000.0,
        "oldbalanceDest": 100.0,
        "nameDest": "M112233"
    }
    res = client.post("/score", json=payload)
    assert res.status_code == 422

def test_schema_validation_blocks_zero_amount():
    bad_df = pd.DataFrame([{
        "step": 10,
        "type": "TRANSFER",
        "amount": 0.0,
        "oldbalanceOrg": 5000.0,
        "oldbalanceDest": 0.0,
        "nameDest": "C998877"
    }])
    with pytest.raises(ValueError, match="Invalid transaction amount"):
        validate_transactions(bad_df)
