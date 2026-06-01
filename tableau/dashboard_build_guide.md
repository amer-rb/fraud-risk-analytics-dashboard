# Tableau Public Dashboard Build Guide

## Data File

Upload this file to Tableau Public web authoring:

`data/processed/paysim_tableau_ready.csv`

Because Tableau Public workbooks are public, use the PaySim public dataset or the generated sample. Do not upload private customer, banking, employer, or personal data.

The default pipeline keeps all confirmed fraud rows and samples legitimate rows. This keeps the browser upload easier to work with while preserving the fraud investigation story.

## Dashboard Title

Fraud Risk Analytics Dashboard: Detecting Suspicious Transaction Patterns

## Recommended Layout

Use a single dashboard with filters on the left and charts on the right.

Filters:

- Transaction day
- Transaction type
- Risk band
- Fraud status

KPI cards:

- Total transactions
- Confirmed fraud transactions
- Fraud rate
- Confirmed fraud value
- Average risk score

Charts:

- Fraud value by transaction type: bar chart
- Fraud trend by transaction day: line chart
- Risk band distribution: stacked bar chart or treemap
- Amount vs risk score: scatter plot
- Top high-risk transactions: table

## Suggested Calculated Fields

Fraud Rate:

```text
SUM([is_fraud]) / COUNT([step])
```

Fraud Value:

```text
SUM(IF [is_fraud] = 1 THEN [amount] ELSE 0 END)
```

Flagged Review Value:

```text
SUM(IF [risk_score] >= 75 THEN [amount] ELSE 0 END)
```

Investigation Priority:

```text
IF [risk_score] >= 75 THEN "Immediate Review"
ELSEIF [risk_score] >= 50 THEN "Monitor"
ELSE "Normal"
END
```

## Design Notes

- Use red only for confirmed fraud or critical risk.
- Keep legitimate transaction volume in neutral gray or blue.
- Format money fields as currency.
- Format fraud rate as a percentage.
- Add a transaction-level table for drilldown, but keep it below the main charts.
- In the dashboard description, explain that the risk score is rule-based and does not use the fraud label.

## Portfolio Screenshot Checklist

- Dashboard title is visible.
- KPI cards fit on one row or two clean rows.
- Filters are easy to find.
- At least one chart shows fraud value, not only fraud count.
- A viewer can answer: "Which transaction types create the most fraud exposure?"
- A viewer can answer: "Which risk flags are most useful for investigation?"
