# Fraud Risk Analytics Project Brief

## Business Problem

Mobile money platforms process large transaction volumes, making manual fraud review unrealistic. The goal of this project is to identify suspicious transaction patterns, quantify fraud exposure, and give fraud analysts a dashboard for prioritizing high-risk activity.

## Dataset

This project is built for the PaySim mobile money transaction dataset. PaySim includes transaction types, amounts, origin and destination balances, fraud labels, and a built-in fraud flag.

Expected raw columns:

- `step`
- `type`
- `amount`
- `nameOrig`
- `oldbalanceOrg`
- `newbalanceOrig`
- `nameDest`
- `oldbalanceDest`
- `newbalanceDest`
- `isFraud`
- `isFlaggedFraud`

## Tools

- Python and pandas for data cleaning and feature engineering
- SQLite for SQL analysis
- Tableau Public web authoring for the dashboard
- GitHub for the project write-up

## Feature Engineering

The pipeline creates fields that make the dashboard easier to understand:

- `transaction_day`
- `transaction_hour`
- `risk_score`
- `risk_band`
- `fraud_status`
- `flag_high_amount`
- `flag_large_transfer_or_cashout`
- `flag_origin_account_emptied`
- `flag_new_or_zero_destination`
- `flag_origin_balance_mismatch`

The risk score is a rule-based prioritization score. It intentionally does not use the fraud label, so it can be explained as an investigation workflow rather than a model trained on the answer.

## Business Questions

1. Which transaction types drive the highest confirmed fraud value?
2. How much fraud exposure appears in high and critical risk bands?
3. Which rule-based flags capture the most confirmed fraud?
4. Are there periods where fraud activity spikes?
5. How many confirmed fraud transactions were missed by the built-in system flag?

## Recommended Portfolio Angle

Position this as an analyst project, not a machine learning project:

"I cleaned transaction data, engineered investigation flags, wrote SQL to quantify fraud exposure, and built a Tableau dashboard to help analysts prioritize suspicious transactions."
