"""Load processed PaySim exports into SQLite for SQL portfolio analysis."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
DB_PATH = ROOT / "paysim_fraud_analysis.db"


def main() -> None:
    csv_path = PROCESSED_DIR / "paysim_tableau_ready.csv"
    if not csv_path.exists():
        raise FileNotFoundError(
            "Processed CSV not found. Run scripts/prepare_paysim.py first."
        )

    df = pd.read_csv(csv_path)
    with sqlite3.connect(DB_PATH) as conn:
        df.to_sql("transactions", conn, if_exists="replace", index=False)

    print(f"Loaded {len(df):,} rows into {DB_PATH}")
    print("Table: transactions")


if __name__ == "__main__":
    main()
