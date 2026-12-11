# Enterprise UPI & Digital Payment Fraud Risk Engine

**[🚀 Launch Live Risk Operations Dashboard](https://enterprise-upi-fraud-engine-ffgtxpuisbjtzsyovgmkq2.streamlit.app/)** | **[📂 GitHub Repository](https://github.com/gouravsingh8832/enterprise-upi-fraud-engine)**


An end-to-end, low-latency fraud detection and risk operations system built on **6.36 million+ digital payment transactions** (PaySim). Designed to mirror production FinTech risk infrastructure—combining SQL warehouse analytics, strict schema validation, cost-matrix threshold optimization, a sub-50ms FastAPI scoring service, and a live SHAP explainability dashboard.

---

## Key Business & Analytical Findings (SQL Layer)
1. **100% Fraud Concentration in Two Channels:** Across 6,362,620 transactions, all **8,213 confirmed fraud cases** occur strictly in TRANSFER (4,097) and CASH_OUT (4,116). Filtering out PAYMENT, CASH_IN, and DEBIT eliminates 56% of traffic immediately with zero missed fraud.
2. **Off-Peak Midnight Surge:** Between **2:00 AM and 6:00 AM**, overall traffic drops while automated account-takeover attempts continue—pushing the hourly fraud concentration to **19.4% - 57.9%**.
3. **Account Drain Pattern:** Fraudulent transfers overwhelmingly target accounts with positive balances (99.5% have oldbalanceOrg > 0) and empty the entire wallet (orig_drain_ratio near 1.0).

---

## System Architecture
    Raw Transactions (6.36M rows)
           |
           v
    [1] DuckDB SQL Analytics (sql/01_fraud_kpis.sql) --> Hourly KPI Summary
           |
           v
    [2] Schema & Data Quality Gate (src/validate.py)
           |
           v
    [3] Scikit-Learn Pipeline (src/features.py + LightGBM) --> MLflow Tracking (mlflow.db)
           |                                                   Cost-Matrix Threshold Cutoff
           +----------------------------------+
           v                                  v
    [4] FastAPI Scoring Service         [5] Streamlit Risk Ops Console
        POST /score (< 40ms SLA)            Live Simulator + SHAP Waterfall
        + Deterministic Rule Fallback       + Executive Fraud Analytics

---

## Repository Structure
    enterprise-upi-fraud-engine/
    |-- data/
    |   |-- processed/
    |       |-- hourly_kpi_summary.csv   # Lightweight pre-aggregated KPIs for dashboard
    |-- models/
    |   |-- fraud_pipeline.pkl           # Serialized Scikit-Learn Pipeline + optimal threshold
    |-- sql/
    |   |-- 01_fraud_kpis.sql            # DuckDB analytical SQL queries
    |-- src/
    |   |-- run_sql_report.py            # SQL exploration & KPI summary generator
    |   |-- validate.py                  # Data quality & schema enforcement
    |   |-- features.py                  # Shared offline/online feature transformer
    |   |-- train.py                     # Chronological split, LightGBM training & cost optimization
    |   |-- api.py                       # Real-time FastAPI scoring service with fallback
    |-- tests/
    |   |-- test_pipeline.py             # Automated Pytest suite (API latency, validation, edge cases)
    |-- app.py                           # Streamlit Risk Operations & SHAP Explainability app
    |-- requirements.txt

---

## Quickstart (Run Locally)
    # 1. Clone and activate virtual environment
    git clone [https://github.com/](https://github.com/)gouravsingh8832/enterprise-upi-fraud-engine.git
    cd enterprise-upi-fraud-engine
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt

    # 2. Launch the Interactive Risk Ops & SHAP Dashboard
    streamlit run app.py

    # 3. Launch the Real-Time Scoring API ([http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs))
    uvicorn src.api:app --reload

    # 4. Run Automated Tests
    python -m pytest -v

