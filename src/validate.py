import pandas as pd

ALLOWED_TYPES = {"TRANSFER", "CASH_OUT"}

def validate_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Enforces corporate data quality checks before training or inference."""
    required_cols = {"step", "type", "amount", "oldbalanceOrg", "oldbalanceDest", "nameDest"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if df[list(required_cols)].isnull().any().any():
        raise ValueError("Null values detected in critical transaction fields.")

    if (df["amount"] <= 0).any():
        raise ValueError("Invalid transaction amount <= 0 detected.")

    if (df["oldbalanceOrg"] < 0).any() or (df["oldbalanceDest"] < 0).any():
        raise ValueError("Negative account balance detected.")

    invalid_types = set(df["type"].unique()) - ALLOWED_TYPES
    if invalid_types:
        raise ValueError(f"Unsupported transaction types for risk scoring: {invalid_types}")

    return df
