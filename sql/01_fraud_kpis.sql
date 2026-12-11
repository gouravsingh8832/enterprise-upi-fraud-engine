-- Query 1: Transaction Volume & Fraud Concentration by Payment Type
SELECT 
    type,
    COUNT(*) AS total_txns,
    SUM(isFraud) AS fraud_txns,
    ROUND(100.0 * SUM(isFraud) / COUNT(*), 4) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN isFraud = 1 THEN amount ELSE 0 END), 2) AS fraud_loss_amount,
    ROUND(AVG(CASE WHEN isFraud = 1 THEN amount END), 2) AS avg_fraud_txn_size
FROM 'data/paysim.csv'
GROUP BY type
ORDER BY fraud_txns DESC;

-- Query 2: Hourly Fraud Spike Pattern (Time-of-Day Risk)
SELECT 
    step % 24 AS hour_of_day,
    COUNT(*) AS total_txns,
    SUM(isFraud) AS fraud_txns,
    ROUND(100.0 * SUM(isFraud) / COUNT(*), 4) AS fraud_rate_pct
FROM 'data/paysim.csv'
WHERE type IN ('TRANSFER', 'CASH_OUT')
GROUP BY 1
ORDER BY fraud_rate_pct DESC;
