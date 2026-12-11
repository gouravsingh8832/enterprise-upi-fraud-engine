import os
import sys
sys.path.append(os.path.abspath("."))

import duckdb
import joblib
import mlflow
import numpy as np
import lightgbm as lgb
from sklearn.pipeline import Pipeline
from sklearn.metrics import average_precision_score, precision_score, recall_score
from src.validate import validate_transactions
from src.features import FraudFeatureEngineer

os.makedirs("models", exist_ok=True)
os.makedirs("data/processed", exist_ok=True)

print("Loading TRANSFER and CASH_OUT transactions via DuckDB...")
con = duckdb.connect()
df = con.execute("""
    SELECT step, type, amount, oldbalanceOrg, oldbalanceDest, nameDest, isFraud
    FROM 'data/paysim.csv'
    WHERE type IN ('TRANSFER', 'CASH_OUT')
      AND amount > 0
""").df()

# Enforce data quality checks before splitting or training
validate_transactions(df)

# Chronological split to prevent future leakage
train_df = df[df["step"] <= 432].copy()
val_df = df[(df["step"] > 432) & (df["step"] <= 552)].copy()
test_df = df[df["step"] > 552].copy()

X_train, y_train = train_df.drop(columns=["isFraud"]), train_df["isFraud"].astype(int)
X_val, y_val = val_df.drop(columns=["isFraud"]), val_df["isFraud"].astype(int)
X_test, y_test = test_df.drop(columns=["isFraud"]), test_df["isFraud"].astype(int)

# Rule-based baseline on test set: drain ratio >= 0.90 during peak hours (2-6)
test_feats = FraudFeatureEngineer().transform(X_test)
rule_preds = (
    (test_feats["orig_drain_ratio"] >= 0.90) & (test_feats["is_peak_fraud_window"] == 1)
).astype(int)
rule_fn_cost = test_df.loc[(rule_preds == 0) & (y_test == 1), "amount"].sum()
rule_fp_cost = ((rule_preds == 1) & (y_test == 0)).sum() * 250.0
rule_total_cost = float(rule_fn_cost + rule_fp_cost)

mlflow.set_tracking_uri("sqlite:///mlflow.db")
mlflow.set_experiment("Enterprise_UPI_Fraud_Engine")

with mlflow.start_run(run_name="LightGBM_Cost_Optimized_V1"):
    neg, pos = (y_train == 0).sum(), (y_train == 1).sum()
    scale_weight = neg / pos

    pipeline = Pipeline([
        ("features", FraudFeatureEngineer()),
        ("clf", lgb.LGBMClassifier(
            n_estimators=250,
            learning_rate=0.05,
            num_leaves=31,
            scale_pos_weight=scale_weight,
            random_state=42,
            n_jobs=-1,
            verbose=-1
        ))
    ])

    print("Training LightGBM pipeline...")
    pipeline.fit(X_train, y_train)

    # Optimize threshold on validation set to minimize missed fraud + customer friction cost
    val_probs = pipeline.predict_proba(X_val)[:, 1]
    best_thresh = 0.50
    min_val_cost = float("inf")
    fp_penalty = 250.0

    for thresh in np.arange(0.10, 0.96, 0.05):
        preds = (val_probs >= thresh).astype(int)
        fn_cost = val_df.loc[(preds == 0) & (y_val == 1), "amount"].sum()
        fp_cost = ((preds == 1) & (y_val == 0)).sum() * fp_penalty
        total_cost = float(fn_cost + fp_cost)
        if total_cost < min_val_cost:
            min_val_cost = total_cost
            best_thresh = round(float(thresh), 2)

    # Evaluate on unseen test set
    test_probs = pipeline.predict_proba(X_test)[:, 1]
    test_pr_auc = float(average_precision_score(y_test, test_probs))
    test_preds = (test_probs >= best_thresh).astype(int)
    test_precision = float(precision_score(y_test, test_preds, zero_division=0))
    test_recall = float(recall_score(y_test, test_preds, zero_division=0))

    ml_fn_cost = test_df.loc[(test_preds == 0) & (y_test == 1), "amount"].sum()
    ml_fp_cost = ((test_preds == 1) & (y_test == 0)).sum() * fp_penalty
    ml_total_cost = float(ml_fn_cost + ml_fp_cost)
    net_savings = rule_total_cost - ml_total_cost

    mlflow.log_param("optimal_threshold", best_thresh)
    mlflow.log_param("fp_penalty_inr", fp_penalty)
    mlflow.log_metric("test_pr_auc", test_pr_auc)
    mlflow.log_metric("test_precision", test_precision)
    mlflow.log_metric("test_recall", test_recall)
    mlflow.log_metric("rule_baseline_cost", rule_total_cost)
    mlflow.log_metric("ml_model_cost", ml_total_cost)
    mlflow.log_metric("net_cost_savings", net_savings)

    joblib.dump({"pipeline": pipeline, "threshold": best_thresh}, "models/fraud_pipeline.pkl")

    print("\n=== TEST SET EVALUATION SUMMARY ===")
    print(f"Optimal Probability Threshold : {best_thresh:.2f}")
    print(f"Test PR-AUC                  : {test_pr_auc:.4f}")
    print(f"Test Precision               : {test_precision:.4f}")
    print(f"Test Recall                  : {test_recall:.4f}")
    print(f"Rule Baseline Total Cost     : {rule_total_cost:,.2f}")
    print(f"LightGBM Total Cost          : {ml_total_cost:,.2f}")
    print(f"Net Cost Reduction vs Rules  : {net_savings:,.2f}")
    print("Saved trained artifact to models/fraud_pipeline.pkl")
