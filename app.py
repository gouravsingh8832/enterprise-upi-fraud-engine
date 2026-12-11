import os
import sys
sys.path.append(os.path.abspath("."))

import joblib
import shap
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

st.set_page_config(page_title="Enterprise UPI Fraud Risk Engine", layout="wide")
st.title("Enterprise UPI & Digital Payment Fraud Risk Engine")
st.caption("Real-Time LightGBM Scoring • Cost-Matrix Threshold Optimization • SHAP Compliance Explainability")

@st.cache_resource
def load_artifacts():
    artifact = joblib.load("models/fraud_pipeline.pkl")
    kpi_df = pd.read_csv("data/processed/hourly_kpi_summary.csv")
    return artifact["pipeline"], artifact["threshold"], kpi_df

pipeline, optimal_thresh, kpi_df = load_artifacts()

tab1, tab2 = st.tabs(["Real-Time Scorer & SHAP Audit", "Executive Fraud Analytics"])

with tab1:
    col1, col2 = st.columns([1, 1.3], gap="large")

    with col1:
        st.subheader("Simulate Incoming Transaction")
        txn_type = st.selectbox("Transaction Type", ["TRANSFER", "CASH_OUT"])
        amount = st.number_input("Transaction Amount (₹)", min_value=1.0, value=150000.0, step=1000.0)
        old_orig = st.number_input("Sender Pre-Transaction Balance (₹)", min_value=0.0, value=150000.0, step=1000.0)
        old_dest = st.number_input("Recipient Pre-Transaction Balance (₹)", min_value=0.0, value=0.0, step=1000.0)
        hour = st.slider("Hour of Day (0 = Midnight, 23 = 11 PM)", 0, 23, 5)
        is_merchant = st.checkbox("Recipient is a Verified Merchant Account (M...)")

    # Build raw input matching training schema (use hour 3 or 4 if hour == 0 so step >= 1)
    sim_step = 480 + hour
    input_df = pd.DataFrame([{
        "step": sim_step,
        "type": txn_type,
        "amount": float(amount),
        "oldbalanceOrg": float(old_orig),
        "oldbalanceDest": float(old_dest),
        "nameDest": "M123456" if is_merchant else "C987654"
    }])

    prob = float(pipeline.predict_proba(input_df)[0][1])

    with col2:
        st.subheader("Automated Risk Decision & Explainability")
        m1, m2, m3 = st.columns(3)
        m1.metric("Fraud Probability", f"{prob * 100:.2f}%")
        m2.metric("Cost-Optimal Cutoff", f"{optimal_thresh * 100:.0f}%")
        drain_pct = (amount / old_orig * 100) if old_orig > 0 else 0.0
        m3.metric("Wallet Drain Ratio", f"{drain_pct:.1f}%")

        if prob >= optimal_thresh:
            st.error("DECISION: BLOCK TRANSACTION & TRIGGER 2FA VERIFICATION")
        elif prob >= (optimal_thresh * 0.5):
            st.warning("DECISION: ROUTE TO MANUAL RISK ANALYST QUEUE")
        else:
            st.success("DECISION: APPROVE TRANSACTION")

        st.markdown("**SHAP Feature Contribution (Why the model made this decision):**")
        transformed_features = pipeline.named_steps["features"].transform(input_df)
        explainer = shap.TreeExplainer(pipeline.named_steps["clf"])
        shap_values = explainer(transformed_features)

        fig, ax = plt.subplots(figsize=(7, 3.5))
        shap.plots.waterfall(shap_values[0], show=False)
        st.pyplot(fig, clear_figure=True)

with tab2:
    st.subheader("Historical Fraud Concentration Across 6.36M Transactions")
    total_txns = int(kpi_df["total_txns"].sum())
    total_frauds = int(kpi_df["fraud_txns"].sum())
    total_loss = float(kpi_df["fraud_volume"].sum())

    k1, k2, k3 = st.columns(3)
    k1.metric("Total Transactions Analyzed", f"{total_txns:,}")
    k2.metric("Confirmed Fraud Cases", f"{total_frauds:,}")
    k3.metric("Total Simulated Fraud Volume", f"₹{total_loss:,.0f}")

    st.markdown("**Fraudulent Transactions by Hour of Day (Off-Peak Midnight Spike)**")
    hourly = kpi_df.groupby("hour_of_day")[["total_txns", "fraud_txns", "fraud_volume"]].sum().reset_index()
    st.bar_chart(hourly.set_index("hour_of_day")["fraud_txns"])

    st.markdown("**Breakdown by Transaction Type & Hour**")
    st.dataframe(kpi_df, use_container_width=True)
