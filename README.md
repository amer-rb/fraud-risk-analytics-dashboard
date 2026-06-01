# Fraud Risk Analytics Dashboard

Portfolio project using Python, SQL, and Tableau Public to analyze suspicious transaction patterns in the PaySim mobile money dataset.

## Finished Deliverables

- Saved dashboard: `dashboard/index.html`
- Portfolio case study: `docs/portfolio_case_study.md`
- Tableau build notes: `tableau/dashboard_build_guide.md`
- SQL analysis queries: `sql/fraud_analysis_queries.sql`

## Project Goal

Identify high-risk transaction behavior, quantify confirmed fraud exposure, and build a dashboard that helps fraud analysts prioritize investigation work.

## Why This Project Works

PaySim is stronger than many fraud datasets for a data analyst portfolio because it has business-readable fields: transaction type, transaction amount, balances, fraud labels, and system flags. That makes the Tableau story easier to explain than a dataset full of anonymized columns.

## Folder Structure

```text
fraud-risk-analytics-dashboard/
  data/
    raw/             # Put the PaySim CSV here
    processed/       # Cleaned Tableau and SQL exports
  docs/
    project_brief.md
    portfolio_case_study.md
  dashboard/
    index.html
  scripts/
    make_sample_paysim.py
    prepare_paysim.py
    load_sqlite.py
    build_portfolio_dashboard.py
  sql/
    fraud_analysis_queries.sql
  tableau/
    dashboard_build_guide.md
```

## How To Run

1. Put the PaySim CSV in `data/raw/`.

   Accepted default filenames:

   - `PS_20174392719_1491204439457_log.csv`
   - `paysim.csv`

2. Install dependencies if needed:

   ```bash
   pip install -r requirements.txt
   ```

3. Create the Tableau-ready file:

   ```bash
   python scripts/prepare_paysim.py
   ```

   By default, the script keeps every fraud transaction and samples legitimate
   transactions so the Tableau CSV stays manageable. To change the Tableau file
   size, use:

   ```bash
   python scripts/prepare_paysim.py --tableau-max-rows 100000
   ```

   To export every row, use `--tableau-max-rows 0`. This can create a very large
   file, so the sampled export is better for most portfolio dashboards.

4. Load the processed data into SQLite:

   ```bash
   python scripts/load_sqlite.py
   ```

5. Use the SQL queries in `sql/fraud_analysis_queries.sql`.

6. Build the saved portfolio dashboard and case study:

   ```bash
   python scripts/build_portfolio_dashboard.py
   ```

7. Open `dashboard/index.html` in your browser.

8. Optional: upload `data/processed/paysim_tableau_ready.csv` to Tableau Public web authoring and follow `tableau/dashboard_build_guide.md`.

## No Dataset Yet?

Run the sample generator first:

```bash
python scripts/make_sample_paysim.py
python scripts/prepare_paysim.py
python scripts/load_sqlite.py
```

The sample is only for testing the pipeline. Use the full PaySim dataset for the actual portfolio dashboard.

## Key Fields Created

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

## Dashboard Questions

- Which transaction types create the largest fraud exposure?
- Which risk bands contain the highest fraud rate?
- Which fraud flags are most useful for investigation?
- How much confirmed fraud was missed by the built-in system flag?
- Which transactions should be reviewed first?

## Dashboard Interactions

The saved dashboard includes sidebar transaction-focus buttons for `All Types`, `Transfer`, and `Cashout`. Selecting a transaction type updates the KPI cards, risk-band chart, fraud-flag chart, daily trend, and high-risk transaction review queue. The comparison charts still show all transaction types so viewers can see that `Payment`, `Cash-in`, and `Debit` had no confirmed fraud in this dataset.

## Portfolio Summary

This project demonstrates data cleaning, feature engineering, SQL analysis, dashboard design, and business recommendation writing for a fraud operations use case.
