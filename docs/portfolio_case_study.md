# Fraud Risk Analytics Dashboard

## Project Summary

I analyzed the PaySim mobile money transaction dataset to identify suspicious transaction patterns and prioritize high-risk activity for fraud review. The project uses Python for cleaning and feature engineering, SQL for analysis, and a dashboard for communicating fraud exposure.

## Business Problem

Mobile money platforms process millions of transactions, so fraud teams need a practical way to identify which transactions deserve review first. This project answers:

- Which transaction types create the highest fraud exposure?
- How much confirmed fraud value is present?
- Which risk flags are most useful for prioritizing review?
- How does fraud activity change over time?

## Dataset

The analysis uses PaySim, a synthetic mobile money transaction dataset. It includes transaction type, amount, origin and destination balances, fraud labels, and system fraud flags.

## Tools Used

- Python and pandas for data cleaning and feature engineering
- SQLite for SQL analysis
- HTML/CSS/JavaScript dashboard for portfolio presentation
- Tableau Public workflow notes for optional publishing

## Key Metrics

- Total transactions analyzed: 6,362,620
- Confirmed fraud transactions: 8,213
- Fraud rate: 0.13%
- Confirmed fraud value: $12.06B
- Average risk score: 16.23

## Main Findings

1. Fraud exposure is concentrated in two transaction types.

   TRANSFER produced $6.07B in confirmed fraud value, while CASH_OUT produced $5.99B.

2. Fraud is rare overall, but financially significant.

   The full dataset fraud rate is 0.13%, but the confirmed fraud value is $12.06B. This makes fraud prioritization important even when the transaction count is small relative to total volume.

3. Rule-based flags can create a practical investigation queue.

   The dashboard uses flags for high amounts, large transfer/cash-out activity, emptied origin accounts, new or zero-balance destinations, and balance mismatches. These flags are combined into a simple risk score.

## Recommendations

- Prioritize real-time monitoring for TRANSFER and CASH_OUT transactions.
- Route high-value transfer and cash-out activity into an analyst review queue when the origin account is emptied or the destination account has a zero starting balance.
- Track fraud value, not only fraud count, because a small number of transactions can represent a large financial exposure.
- Use the risk score as a triage tool, then validate it with analyst feedback before using it operationally.

## Resume Bullet

Built a fraud risk analytics dashboard using Python, SQL, and PaySim transaction data; engineered rule-based risk flags, analyzed 6.3M+ transactions, and identified TRANSFER and CASH_OUT activity as the primary drivers of confirmed fraud exposure.
