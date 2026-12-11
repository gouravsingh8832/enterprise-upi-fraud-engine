import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

class FraudFeatureEngineer(BaseEstimator, TransformerMixin):
    """Shared feature engineering transformer for both offline training and online API."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        d = X.copy()
        d["type_cash_out"] = (d["type"] == "CASH_OUT").astype(int)
        d["hour_of_day"] = d["step"] % 24
        d["is_peak_fraud_window"] = d["hour_of_day"].isin([2, 3, 4, 5, 6]).astype(int)
        d["is_zero_orig_bal"] = (d["oldbalanceOrg"] == 0).astype(int)
        d["is_zero_dest_bal"] = (d["oldbalanceDest"] == 0).astype(int)

        # Clean drain ratio based on SQL EDA finding (avoids division explosion when balance = 0)
        d["orig_drain_ratio"] = np.where(
            d["oldbalanceOrg"] > 0,
            d["amount"] / d["oldbalanceOrg"],
            -1.0
        )
        # Exact balance match flag (fraudsters frequently transfer the exact wallet balance)
        d["is_exact_drain"] = (
            (d["oldbalanceOrg"] > 0) & (np.isclose(d["amount"], d["oldbalanceOrg"], atol=1.0))
        ).astype(int)

        d["dest_is_merchant"] = d["nameDest"].astype(str).str.startswith("M").astype(int)

        feature_cols = [
            "type_cash_out",
            "amount",
            "oldbalanceOrg",
            "oldbalanceDest",
            "hour_of_day",
            "is_peak_fraud_window",
            "is_zero_orig_bal",
            "is_zero_dest_bal",
            "orig_drain_ratio",
            "is_exact_drain",
            "dest_is_merchant",
        ]
        return d[feature_cols]
