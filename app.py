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

st.markdown(
    '''
    <style>
    .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; }
    .decision-card {
        padding: 1.3rem 1.5rem;
        border-radius: 12px;
        border: 1px solid #1F2937;
        border-left: 6px solid;
        background: linear-gradient(135deg, #111827 0%, #0F172A 100%);
        margin-bottom: 1rem;
    }
    .reason-badge {
        display: inline-block;
        padding: 0.4rem 0.8rem;
        margin: 0.25rem 0.45rem 0.35rem 0;
        border-radius: 6px;
        font-size: 0.85rem;
        font-weight: 600;
        background-color: #1E293B;
        color: #F8FAFC;
        border: 1px solid #334155;
    }
    div[data-testid="stMetric"] {
        background-color: #111827;
        border: 1px solid #1F2937;
        padding: 0.85rem 1rem;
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


def format_feature_label(col_name, val):
    mapping = {
        "orig_drain_ratio": f"Sender Wallet Drain ({val:.0%})",
        "amount": f"Transfer Amount (₹{val:,.0f})",
        "oldbalanceOrg": f"Sender Pre-Txn Balance (₹{val:,.0f})",
        "newbalanceOrig": f"Sender Post-Txn Balance (₹{val:,.0f})",
        "oldbalanceDest": f"Receiver Pre-Txn Balance (₹{val:,.0f})",
        "newbalanceDest": f"Receiver Post-Txn Balance (₹{val:,.0f})",
        "hour_of_day": f"Transaction Hour ({int(val):02d}:00)",
        "is_off_hours": f"Off-Peak Midnight Window ({'Yes' if val == 1 else 'No'})",
        "is_zero_dest_bal": f"Zero-Balance Receiver ({'Yes' if val == 1 else 'No'})",
        "is_exact_drain": f"Exact Account Emptied ({'Yes' if val == 1 else 'No'})",
        "dest_is_merchant": f"Merchant Account ({'Yes' if val == 1 else 'No'})",
        "orig_balance_diff": f"Sender Ledger Delta (₹{val:,.0f})",
        "dest_balance_diff": f"Receiver Ledger Delta (₹{val:,.0f})",
        "orig_error_bal": f"Sender Ledger Discrepancy (₹{val:,.0f})",
        "dest_error_bal": f"Receiver Ledger Discrepancy (₹{val:,.0f})",
        "amount_to_old_orig_ratio": f"Amount-to-Balance Ratio ({val:.2f}x)",
    }
    if col_name in mapping:
        return mapping[col_name]
    clean = col_name.replace("_", " ").title()
    return f"{clean} ({val:.2f})" if isinstance(val, float) else f"{clean} ({val})"


pipeline, feature_engineer, model, explainer, OPTIMAL_THRESHOLD = load_artifacts()
kpi_df = load_kpi_data()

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

st.title("Enterprise UPI & Digital Payment Fraud Risk Engine")
st.caption("Real-Time ML Scoring, Cost-Matrix Decisioning & Explainable AI (SHAP) Operations Console")

tab1, tab2 = st.tabs(["⚡ Live Transaction Simulator & Explainability", "📊 Executive Fraud Analytics (6.36M Txns)"])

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

    if p1.button("🟢 Normal Daytime UPI (₹850)", width="stretch"):
        st.session_state.preset = {
            "tx_type": "TRANSFER",
            "hour": 14,
            "amount": 850.0,
            "old_orig": 24500.0,
            "new_orig": 23650.0,
            "old_dest": 12000.0,
            "new_dest": 12850.0,
        }
    if p2.button("🟡 High-Value Evening Transfer (₹45,000)", width="stretch"):
        st.session_state.preset = {
            "tx_type": "CASH_OUT",
            "hour": 21,
            "amount": 45000.0,
            "old_orig": 120000.0,
            "new_orig": 75000.0,
            "old_dest": 5000.0,
            "new_dest": 50000.0,
        }
    if p3.button("🔴 Midnight Account Drain (₹1,50,000)", width="stretch"):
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
    left_col, right_col = st.columns([1.05, 1.15], gap="large")

    with left_col:
        st.subheader("1. Transaction Payload")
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

    t0 = time.perf_counter()
    raw_df = pd.DataFrame([{
        "step": hour_of_day if hour_of_day > 0 else 24,
        "type": tx_type,
        "amount": amount,
        "oldbalanceOrg": old_orig,
        "newbalanceOrig": new_orig,
        "oldbalanceDest": old_dest,
        "newbalanceDest": new_dest,
        "nameOrig": "C100000001",
        "nameDest": "C200000002",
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
        st.subheader("2. Real-Time Risk Verdict")
        review_cutoff = OPTIMAL_THRESHOLD * 0.6
        marker_pct = min(max(prob * 100, 1.5), 98.5)
        block_pct = OPTIMAL_THRESHOLD * 100
        review_pct = review_cutoff * 100

        st.markdown(
            f'''
            <div class="decision-card" style="border-left-color: {badge_color};">
                <div style="display:flex; justify-content:space-between; align-items:center;">
                    <div>
                        <div style="font-size: 0.78rem; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.06em;">Automated Policy Decision</div>
                        <div style="font-size: 2.1rem; font-weight: 800; color: {badge_color}; line-height: 1.2; margin: 0.25rem 0;">{decision}</div>
                    </div>
                    <div style="text-align:right;">
                        <div style="font-size: 0.78rem; color: #94A3B8; text-transform: uppercase;">Risk Score</div>
                        <div style="font-size: 1.8rem; font-weight: 700; color: #F8FAFC;">{prob:.2%}</div>
                    </div>
                </div>
                <div style="font-size: 0.95rem; color: #CBD5E1; margin-bottom: 1rem;">{subtitle}</div>
                <div style="position:relative; height:12px; border-radius:999px; background: linear-gradient(90deg, #10B981 0%, #10B981 {review_pct}%, #F59E0B {review_pct}%, #F59E0B {block_pct}%, #EF4444 {block_pct}%, #EF4444 100%);">
                    <div style="position:absolute; top:-4px; left:{marker_pct}%; transform:translateX(-50%); width:20px; height:20px; border-radius:50%; background:#FFFFFF; border:3px solid {badge_color}; box-shadow:0 0 8px rgba(0,0,0,0.8);"></div>
                </div>
                <div style="display:flex; justify-content:space-between; font-size:0.75rem; color:#94A3B8; margin-top:0.4rem;">
                    <span>0% Safe</span>
                    <span>Review ({review_cutoff:.1%})</span>
                    <span>Block ({OPTIMAL_THRESHOLD:.1%})</span>
                    <span>100% Fraud</span>
                </div>
            </div>
            ''',
            unsafe_allow_html=True,
        )

        m1, m2, m3 = st.columns(3)
        m1.metric("Fraud Probability", f"{prob:.2%}")
        m2.metric("Policy Cutoff", f"{OPTIMAL_THRESHOLD:.1%}")
        m3.metric("Inference Latency", f"{latency_ms:.1f} ms")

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

        st.markdown("**Triggered Banking Compliance Reason Codes**")
        badges_html = "".join([f'<span class="reason-badge">{rc}</span>' for rc in reason_codes])
        st.markdown(badges_html, unsafe_allow_html=True)

    # =========================================================================
    # FULL-WIDTH SECTION 3: LARGE, SCROLL-LOCKED SHAP EXPLAINABILITY PANEL
    # =========================================================================
    st.divider()
    st.subheader("3. Model Explainability — Top Risk & Safety Drivers (SHAP)")
    st.caption("Full-width feature attribution showing exactly why the LightGBM risk engine scored this transaction the way it did.")

    X_feat = feature_engineer.transform(raw_df)
    shap_vals = explainer.shap_values(X_feat)
    if isinstance(shap_vals, list):
        sv = np.array(shap_vals[1][0], dtype=float)
    else:
        sv = np.array(shap_vals[0], dtype=float)

    total_abs = np.sum(np.abs(sv)) + 1e-9
    rel_impact_pct = (sv / total_abs) * 100.0
    row_vals = X_feat.iloc[0].to_dict()
    readable_labels = [format_feature_label(col, row_vals[col]) for col in X_feat.columns]

    contrib_df = pd.DataFrame({
        "Label": readable_labels,
        "ImpactPct": rel_impact_pct,
        "RawSHAP": sv,
        "AbsImpact": np.abs(rel_impact_pct),
    }).sort_values("AbsImpact", ascending=True).tail(6)

    max_span = max(float(contrib_df["AbsImpact"].max()) * 1.28, 20.0)
    bar_colors = ["#EF4444" if v > 0 else "#10B981" for v in contrib_df["ImpactPct"]]

    fig_shap = go.Figure(
        go.Bar(
            x=contrib_df["ImpactPct"],
            y=contrib_df["Label"],
            orientation="h",
            width=0.58,
            marker=dict(color=bar_colors, line=dict(width=0)),
            text=[f"  +{v:.1f}% Risk" if v > 0 else f"-{abs(v):.1f}% Safe  " for v in contrib_df["ImpactPct"]],
            textposition="outside",
            textfont=dict(size=14, color="#F8FAFC"),
            cliponaxis=False, hovertemplate="<b>%{y}</b><br>Decision Impact: <b>%{text}</b><extra></extra>",
        )
    )
    fig_shap.add_vline(x=0, line_width=2, line_color="#64748B")
    fig_shap.update_layout(
        height=430,
        margin=dict(l=20, r=110, t=20, b=45),
        paper_bgcolor="#0F172A",
        plot_bgcolor="#111827",
        font=dict(color="#F1F5F9", size=14),
        dragmode=False,
        xaxis=dict(
            title="Decision Impact Share (← Reduces Fraud Risk | Increases Fraud Risk →)",
            range=[-max_span, max_span],
            ticksuffix="%",
            gridcolor="#1E293B",
            zeroline=False,
            fixedrange=True,
            tickfont=dict(size=13),
        ),
        yaxis=dict(
            title="",
            fixedrange=True,
            tickfont=dict(size=14, color="#F8FAFC"),
        ),
    )
    st.plotly_chart(fig_shap, width="stretch", config={"displayModeBar": False, "scrollZoom": False})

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
            height=450,
            paper_bgcolor="#0F172A",
            plot_bgcolor="#111827",
            font=dict(color="#E2E8F0", size=13),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            xaxis=dict(title="Hour of Day (0 – 23)", dtick=1, gridcolor="#1E293B", fixedrange=True),
        )
        fig_hourly.update_yaxes(title_text="Transaction Count", secondary_y=False, gridcolor="#1E293B", fixedrange=True)
        fig_hourly.update_yaxes(title_text="Fraud Concentration (%)", secondary_y=True, showgrid=False, fixedrange=True)
        st.plotly_chart(fig_hourly, width="stretch", config={"displayModeBar": False})

        with st.expander("View Underlying Hourly Warehouse KPI Table"):
            st.dataframe(kpi_df, width="stretch")
    else:
        st.warning("Run python src/run_sql_report.py to generate data/processed/hourly_kpi_summary.csv.")
