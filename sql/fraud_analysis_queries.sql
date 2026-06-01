-- Fraud Risk Analytics Dashboard
-- Dataset: PaySim mobile money simulation
-- Table expected: transactions

-- 1. Portfolio headline KPIs
SELECT
    COUNT(*) AS total_transactions,
    ROUND(SUM(amount), 2) AS total_transaction_value,
    SUM(is_fraud) AS confirmed_fraud_transactions,
    ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS confirmed_fraud_value,
    ROUND(AVG(risk_score), 2) AS average_risk_score
FROM transactions;

-- 2. Fraud rate and value by transaction type
SELECT
    transaction_type,
    COUNT(*) AS transaction_count,
    ROUND(SUM(amount), 2) AS total_value,
    SUM(is_fraud) AS fraud_count,
    ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_value,
    ROUND(AVG(risk_score), 2) AS avg_risk_score
FROM transactions
GROUP BY transaction_type
ORDER BY fraud_value DESC;

-- 3. Risk band performance
SELECT
    risk_band,
    COUNT(*) AS transaction_count,
    SUM(is_fraud) AS fraud_count,
    ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_value,
    ROUND(AVG(amount), 2) AS avg_transaction_amount
FROM transactions
GROUP BY risk_band
ORDER BY
    CASE risk_band
        WHEN 'Critical' THEN 1
        WHEN 'High' THEN 2
        WHEN 'Medium' THEN 3
        ELSE 4
    END;

-- 4. Daily fraud trend
SELECT
    transaction_day,
    COUNT(*) AS transaction_count,
    SUM(is_fraud) AS fraud_count,
    ROUND(100.0 * SUM(is_fraud) / COUNT(*), 2) AS fraud_rate_pct,
    ROUND(SUM(CASE WHEN is_fraud = 1 THEN amount ELSE 0 END), 2) AS fraud_value
FROM transactions
GROUP BY transaction_day
ORDER BY transaction_day;

-- 5. Which rule-based flags capture the most confirmed fraud?
SELECT
    'High amount' AS risk_flag,
    SUM(flag_high_amount) AS flagged_count,
    SUM(CASE WHEN flag_high_amount = 1 THEN is_fraud ELSE 0 END) AS fraud_count,
    ROUND(100.0 * SUM(CASE WHEN flag_high_amount = 1 THEN is_fraud ELSE 0 END) / NULLIF(SUM(flag_high_amount), 0), 2) AS fraud_rate_pct
FROM transactions
UNION ALL
SELECT
    'Large transfer or cash-out',
    SUM(flag_large_transfer_or_cashout),
    SUM(CASE WHEN flag_large_transfer_or_cashout = 1 THEN is_fraud ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN flag_large_transfer_or_cashout = 1 THEN is_fraud ELSE 0 END) / NULLIF(SUM(flag_large_transfer_or_cashout), 0), 2)
FROM transactions
UNION ALL
SELECT
    'Origin account emptied',
    SUM(flag_origin_account_emptied),
    SUM(CASE WHEN flag_origin_account_emptied = 1 THEN is_fraud ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN flag_origin_account_emptied = 1 THEN is_fraud ELSE 0 END) / NULLIF(SUM(flag_origin_account_emptied), 0), 2)
FROM transactions
UNION ALL
SELECT
    'New or zero destination',
    SUM(flag_new_or_zero_destination),
    SUM(CASE WHEN flag_new_or_zero_destination = 1 THEN is_fraud ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN flag_new_or_zero_destination = 1 THEN is_fraud ELSE 0 END) / NULLIF(SUM(flag_new_or_zero_destination), 0), 2)
FROM transactions
UNION ALL
SELECT
    'Origin balance mismatch',
    SUM(flag_origin_balance_mismatch),
    SUM(CASE WHEN flag_origin_balance_mismatch = 1 THEN is_fraud ELSE 0 END),
    ROUND(100.0 * SUM(CASE WHEN flag_origin_balance_mismatch = 1 THEN is_fraud ELSE 0 END) / NULLIF(SUM(flag_origin_balance_mismatch), 0), 2)
FROM transactions
ORDER BY fraud_count DESC;

-- 6. Highest-risk transactions for investigation drilldown
SELECT
    step,
    transaction_day,
    transaction_hour,
    transaction_type,
    origin_account,
    destination_account,
    amount,
    risk_score,
    risk_band,
    fraud_status,
    flagged_status,
    flag_high_amount,
    flag_large_transfer_or_cashout,
    flag_origin_account_emptied,
    flag_new_or_zero_destination,
    flag_origin_balance_mismatch
FROM transactions
ORDER BY risk_score DESC, amount DESC
LIMIT 50;

-- 7. System flag gap: fraud that was not caught by PaySim's built-in flag
SELECT
    transaction_type,
    COUNT(*) AS unflagged_fraud_count,
    ROUND(SUM(amount), 2) AS unflagged_fraud_value,
    ROUND(AVG(risk_score), 2) AS avg_risk_score
FROM transactions
WHERE is_fraud = 1
  AND is_flagged_fraud = 0
GROUP BY transaction_type
ORDER BY unflagged_fraud_value DESC;
