import os
import duckdb

os.makedirs("data/processed", exist_ok=True)
con = duckdb.connect()

print("\n=== 1. FRAUD CONCENTRATION BY TRANSACTION TYPE ===")
q1 = con.execute("""
    SELECT 
        type,
        COUNT(*) AS total_txns,
        SUM(isFraud) AS fraud_txns,
        ROUND(100.0 * SUM(isFraud) / COUNT(*), 4) AS fraud_rate_pct,
        ROUND(SUM(CASE WHEN isFraud = 1 THEN amount ELSE 0 END), 2) AS fraud_loss_amount
    FROM 'data/paysim.csv'
    GROUP BY type
    ORDER BY fraud_txns DESC
""").df()
print(q1.to_string(index=False))

print("\n=== 2. TOP 5 HIGHEST-RISK HOURS (TRANSFER & CASH_OUT) ===")
q2 = con.execute("""
    SELECT 
        step % 24 AS hour_of_day,
        COUNT(*) AS total_txns,
        SUM(isFraud) AS fraud_txns,
        ROUND(100.0 * SUM(isFraud) / COUNT(*), 4) AS fraud_rate_pct
    FROM 'data/paysim.csv'
    WHERE type IN ('TRANSFER', 'CASH_OUT')
    GROUP BY 1
    ORDER BY fraud_rate_pct DESC
    LIMIT 5
""").df()
print(q2.to_string(index=False))

print("\n=== 3. ACCOUNT DRAIN RATIO COMPARISON (FRAUD VS LEGIT) ===")
q3 = con.execute("""
    SELECT 
        isFraud,
        COUNT(*) AS txn_count,
        ROUND(AVG(amount / (oldbalanceOrg + 1.0)), 4) AS avg_drain_ratio,
        ROUND(AVG(CASE WHEN oldbalanceOrg = 0 THEN 1.0 ELSE 0.0 END) * 100, 2) AS pct_zero_orig_balance
    FROM 'data/paysim.csv'
    WHERE type IN ('TRANSFER', 'CASH_OUT')
    GROUP BY isFraud
""").df()
print(q3.to_string(index=False))

# Save lightweight KPI summary for the future dashboard
kpi_export = con.execute("""
    SELECT 
        type,
        step % 24 AS hour_of_day,
        COUNT(*) AS total_txns,
        SUM(isFraud) AS fraud_txns,
        ROUND(SUM(CASE WHEN isFraud = 1 THEN amount ELSE 0 END), 2) AS fraud_volume
    FROM 'data/paysim.csv'
    GROUP BY 1, 2
""").df()
kpi_export.to_csv("data/processed/hourly_kpi_summary.csv", index=False)
print("\nSaved lightweight summary to data/processed/hourly_kpi_summary.csv")
