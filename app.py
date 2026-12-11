import os
import time
import joblib
import shap
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(
    page_title="UPI Fraud Risk Operations Console",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom FinTech Styling
st.markdown(
    '''
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }
    .decision-card {
        padding: 1.25rem 1.5rem;
        border-radius: 12px;
        border-left: 6px solid;
        background-color: #111827;
        margin-bottom: 1rem;
    }
    .reason-badge {
        display: inline-block;
        padding: 0.35rem 0.75rem;
        margin: 0.25rem 0.4rem 0.25rem 0;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        background-color: #1F2937;
        color: #F9FAFB;
        border: 1px solid #374151;
    }
    div[data-testid="stMetric"] {
        background-color: #111827;
        border: 1px solid #1F2937;
        padding: 0.9rem 1.1rem;
        border-radius: 10px;
    }
    </style>
    ''',
    unsafe_allow_html=True,
)


@st.cache_resource
def load_artifacts():
    artifact = joblib.load("models/fraud_pipeline.pkl")
    pipeline = artifact["pipeline"]
    threshold = float(artifact["threshold"])
    feature_engineer = pipeline.steps[0][1]
    model = pipeline.steps[-1][1]
    explainer = shap.TreeExplainer(model)
    return pipeline, feature_engineer, model, explainer, threshold


@st.cache_data
def load_kpi_data():
    path = "data/processed/hourly_kpi_summary.csv"
    if os.path.exists(path):
        return pd.read_csv(path)
    return None


pipeline, feature_engineer, model, explainer, OPTIMAL_THRESHOLD = load_artifacts()
kpi_df = load_kpi_data()

# Sidebar Architecture & Model Telemetry
with st.sidebar:
    st.markdown("## 🛡️ Risk Engine Telemetry")
    st.caption("Production Architecture & SLA Specs")
    st.metric("Optimal Cost Cutoff", f"{OPTIMAL_THRESHOLD:.1%}", help="Calibrated via Cost-Matrix Optimization")
    st.metric("Scoring SLA Target", "< 50 ms", "LightGBM + FastAPI")
    st.metric("Training Dataset", "6.36M Txns", "PaySim Chronological Split")
    st.divider()
    st.markdown("**Decision Policy Tiers**")
    st.markdown(f"- 🟢 **APPROVE:** < {OPTIMAL_THRESHOLD * 0.6:.1%}")
    st.markdown(f"- 🟡 **MANUAL REVIEW:** {OPTIMAL_THRESHOLD * 0.6:.1%} – {OPTIMAL_THRESHOLD:.1%}")
    st.markdown(f"- 🔴 **BLOCK:** >= {OPTIMAL_THRESHOLD:.1%}")
    st.divider()
    st.caption("Built by Gourav Singh | Open-Source FinTech Stack")

# Header
st.title("Enterprise UPI & Digital Payment Fraud Risk Engine")
st.caption("Real-Time ML Scoring, Cost-Matrix Decisioning & Explainable AI (SHAP) Operations Console")

tab1, tab2 = st.tabs(["⚡ Live Transaction Simulator & Explainability", "📊 Executive Fraud Analytics (6.36M Txns)"])

# ==========================================
# TAB 1: LIVE SIMULATOR & SHAP EXPLAINABILITY
# ==========================================
with tab1:
    st.markdown("#### Quick Demo Scenarios (One-Click Presets)")
    p1, p2, p3 = st.columns(3)

    if "preset" not in st.session_state:
        st.session_state.preset = {
            "tx_type": "TRANSFER",
            "hour": 4,
            "amount": 150000.0,
            "old_orig": 151000.0,
            "new_orig": 1000.0,
            "old_dest": 0.0,
            "new_dest": 0.0,
        }

    if p1.button("🟢 Normal Daytime UPI (₹850)", width='stretch'):
        st.session_state.preset = {
            "tx_type": "TRANSFER",
            "hour": 14,
            "amount": 850.0,
            "old_orig": 24500.0,
            "new_orig": 23650.0,
            "old_dest": 12000.0,
            "new_dest": 12850.0,
        }
    if p2.button("🟡 High-Value Evening Transfer (₹45,000)", width='stretch'):
        st.session_state.preset = {
            "tx_type": "CASH_OUT",
            "hour": 21,
            "amount": 45000.0,
            "old_orig": 120000.0,
            "new_orig": 75000.0,
            "old_dest": 5000.0,
            "new_dest": 50000.0,
        }
    if p3.button("🔴 Midnight Account Drain (₹1,50,000)", width='stretch'):
        st.session_state.preset = {
            "tx_type": "TRANSFER",
            "hour": 4,
            "amount": 150000.0,
            "old_orig": 151000.0,
            "new_orig": 1000.0,
            "old_dest": 0.0,
            "new_dest": 0.0,
        }

    st.divider()
    left_col, right_col = st.columns([1, 1.35], gap="large")

    with left_col:
        st.subheader("Transaction Payload")
        pr = st.session_state.preset
        tx_type = st.selectbox(
            "Payment Channel",
            ["TRANSFER", "CASH_OUT", "PAYMENT", "CASH_IN", "DEBIT"],
            index=["TRANSFER", "CASH_OUT", "PAYMENT", "CASH_IN", "DEBIT"].index(pr["tx_type"]),
        )
        hour_of_day = st.slider("Hour of Day (0 = Midnight, 23 = 11 PM)", 0, 23, int(pr["hour"]))
        amount = st.number_input("Transaction Amount (₹)", min_value=1.0, value=float(pr["amount"]), step=500.0)

        c1, c2 = st.columns(2)
        old_orig = c1.number_input("Sender Old Balance (₹)", min_value=0.0, value=float(pr["old_orig"]), step=1000.0)
        new_orig = c2.number_input("Sender New Balance (₹)", min_value=0.0, value=float(pr["new_orig"]), step=1000.0)

        c3, c4 = st.columns(2)
        old_dest = c3.number_input("Receiver Old Balance (₹)", min_value=0.0, value=float(pr["old_dest"]), step=1000.0)
        new_dest = c4.number_input("Receiver New Balance (₹)", min_value=0.0, value=float(pr["new_dest"]), step=1000.0)

    # Real-Time Scoring Execution
    t0 = time.perf_counter()
    raw_df = pd.DataFrame([{
        "step": hour_of_day if hour_of_day > 0 else 24,
        "type": tx_type,
        "amount": amount,
        "oldbalanceOrg": old_orig,
        "newbalanceOrig": new_orig,
        "oldbalanceDest": old_dest,
        "newbalanceDest": new_dest, "nameOrig": "C100000001", "nameDest": "C200000002",
    }])

    prob = float(pipeline.predict_proba(raw_df)[0][1])
    latency_ms = (time.perf_counter() - t0) * 1000

    if prob >= OPTIMAL_THRESHOLD:
        decision = "BLOCK"
        badge_color = "#EF4444"
        subtitle = "High-confidence fraud signature detected. Immediate decline triggered."
    elif prob >= OPTIMAL_THRESHOLD * 0.6:
        decision = "MANUAL_REVIEW"
        badge_color = "#F59E0B"
        subtitle = "Elevated risk indicators. Route to Step-Up OTP / Risk Analyst queue."
    else:
        decision = "APPROVE"
        badge_color = "#10B981"
        subtitle = "Transaction behavior aligns with legitimate customer baseline."

    with right_col:
        st.subheader("Real-Time Risk Verdict")
        st.markdown(
            f'''
            <div class="decision-card" style="border-left-color: {badge_color};">
                <div style="font-size: 0.85rem; color: #9CA3AF; text-transform: uppercase; letter-spacing: 0.05em;">Automated Decision</div>
                <div style="font-size: 2rem; font-weight: 800; color: {badge_color}; margin: 0.2rem 0;">{decision}</div>
                <div style="font-size: 0.95rem; color: #D1D5DB;">{subtitle}</div>
            </div>
            ''',
            unsafe_allow_html=True,
        )

        m1, m2, m3 = st.columns(3)
        m1.metric("Fraud Probability", f"{prob:.2%}")
        m2.metric("Policy Threshold", f"{OPTIMAL_THRESHOLD:.1%}")
        m3.metric("Inference Latency", f"{latency_ms:.1f} ms")

        # Engineered features & SHAP attribution
        X_feat = feature_engineer.transform(raw_df)
        shap_vals = explainer.shap_values(X_feat)
        if isinstance(shap_vals, list):
            sv = np.array(shap_vals[1][0], dtype=float)
        else:
            sv = np.array(shap_vals[0], dtype=float)

        # Plain-English Compliance Reason Codes
        reason_codes = []
        drain_ratio = amount / (old_orig + 1e-5) if old_orig > 0 else 0.0
        if drain_ratio >= 0.90:
            reason_codes.append(f"RC01: Severe Wallet Drain ({min(drain_ratio, 1.0):.0%})")
        if 2 <= hour_of_day <= 6:
            reason_codes.append(f"RC02: High-Risk Midnight Window ({hour_of_day:02d}:00)")
        if old_dest == 0 and new_dest == 0 and amount > 0:
            reason_codes.append("RC03: Zero-Balance Mule Account Anomaly")
        if tx_type in ["TRANSFER", "CASH_OUT"] and amount >= 50000:
            reason_codes.append(f"RC04: High-Value {tx_type} Channel")
        if not reason_codes:
            reason_codes.append("RC00: Normal Account & Temporal Profile")

        st.markdown("**Triggered Banking Reason Codes**")
        badges_html = "".join([f'<span class="reason-badge">{rc}</span>' for rc in reason_codes])
        st.markdown(badges_html, unsafe_allow_html=True)

        # Clean Horizontal SHAP Impact Chart (No Text Overlap)
        st.markdown("#### Feature Risk Drivers (SHAP Attribution)")
        contrib_df = pd.DataFrame({
            "Feature": X_feat.columns,
            "Impact": sv,
            "AbsImpact": np.abs(sv),
        }).sort_values("AbsImpact", ascending=True).tail(8)

        colors = ["#EF4444" if val > 0 else "#10B981" for val in contrib_df["Impact"]]
        fig_shap = go.Figure(
            go.Bar(
                x=contrib_df["Impact"],
                y=contrib_df["Feature"],
                orientation="h",
                marker_color=colors,
                text=[f"{val:+.2f}" for val in contrib_df["Impact"]],
                textposition="outside",
            )
        )
        fig_shap.update_layout(
            height=330,
            margin=dict(l=10, r=45, t=10, b=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E5E7EB", size=12),
            xaxis=dict(title="Log-Odds Risk Contribution (Red = Increases Risk, Green = Reduces Risk)", gridcolor="#1F2937", zerolinecolor="#4B5563"),
            yaxis=dict(title=""),
        )
        st.plotly_chart(fig_shap, width='stretch')

# ==========================================
# TAB 2: EXECUTIVE FRAUD ANALYTICS
# ==========================================
with tab2:
    st.subheader("Warehouse Fraud Intelligence (6,362,620 Transactions)")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Volume Analyzed", "6.36M Txns")
    k2.metric("Confirmed Fraud Cases", "8,213", "0.129% Base Rate")
    k3.metric("High-Risk Channels", "TRANSFER & CASH_OUT", "100% of Fraud")
    k4.metric("Peak Midnight Fraud Rate", "57.9%", "04:00 – 05:00 AM")

    st.divider()
    if kpi_df is not None:
        fig_hourly = make_subplots(specs=[[{"secondary_y": True}]])
        fig_hourly.add_trace(
            go.Bar(
                x=kpi_df.iloc[:, 0],
                y=kpi_df.iloc[:, 1],
                name="Total Transactions",
                marker_color="rgba(59, 130, 246, 0.45)",
            ),
            secondary_y=False,
        )
        fig_hourly.add_trace(
            go.Scatter(
                x=kpi_df.iloc[:, 0],
                y=kpi_df.iloc[:, -1],
                name="Fraud Rate (%)",
                mode="lines+markers",
                line=dict(color="#EF4444", width=3),
                marker=dict(size=7),
            ),
            secondary_y=True,
        )
        fig_hourly.update_layout(
            title="Hourly Transaction Traffic vs. Fraud Rate Surge (24-Hour Cycle)",
            height=430,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#E5E7EB"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(title="Hour of Day (0 – 23)", dtick=1, gridcolor="#1F2937"),
        )
        fig_hourly.update_yaxes(title_text="Transaction Count", secondary_y=False, gridcolor="#1F2937")
        fig_hourly.update_yaxes(title_text="Fraud Concentration (%)", secondary_y=True, showgrid=False)
        st.plotly_chart(fig_hourly, width='stretch')

        with st.expander("View Underlying Hourly Warehouse KPI Table"):
            st.dataframe(kpi_df, width='stretch')
    else:
        st.warning("Run python src/run_sql_report.py to generate data/processed/hourly_kpi_summary.csv.")
