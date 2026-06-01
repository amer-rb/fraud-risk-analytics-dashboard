"""Clean PaySim data and create Tableau-ready fraud analytics exports."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DEFAULT_INPUTS = [
    RAW_DIR / "PS_20174392719_1491204439457_log.csv",
    RAW_DIR / "paysim.csv",
    RAW_DIR / "paysim_sample.csv",
]


def find_input_path(input_path: str | None) -> Path:
    if input_path:
        path = Path(input_path).expanduser().resolve()
        if not path.exists():
            raise FileNotFoundError(f"Input file does not exist: {path}")
        return path

    for path in DEFAULT_INPUTS:
        if path.exists():
            return path

    raise FileNotFoundError(
        "No PaySim CSV found. Put the full PaySim file in data/raw, or run "
        "scripts/make_sample_paysim.py first."
    )


def clean_column_names(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {
        "nameOrig": "origin_account",
        "oldbalanceOrg": "old_balance_origin",
        "newbalanceOrig": "new_balance_origin",
        "nameDest": "destination_account",
        "oldbalanceDest": "old_balance_destination",
        "newbalanceDest": "new_balance_destination",
        "isFraud": "is_fraud",
        "isFlaggedFraud": "is_flagged_fraud",
    }
    return df.rename(columns=rename_map)


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["transaction_type"] = df["type"].str.upper().str.strip()
    df["transaction_day"] = ((df["step"] - 1) // 24 + 1).astype(int)
    df["transaction_hour"] = ((df["step"] - 1) % 24).astype(int)
    df["is_night_transaction"] = df["transaction_hour"].between(0, 5).astype(int)

    df["origin_balance_delta"] = df["old_balance_origin"] - df["new_balance_origin"]
    df["destination_balance_delta"] = (
        df["new_balance_destination"] - df["old_balance_destination"]
    )
    df["origin_balance_error"] = (
        df["origin_balance_delta"] - df["amount"]
    ).abs().round(2)
    df["destination_balance_error"] = (
        df["destination_balance_delta"] - df["amount"]
    ).abs().round(2)

    df["amount_percentile_by_type"] = (
        df.groupby("transaction_type")["amount"].rank(pct=True).round(4)
    )

    df["flag_high_amount"] = (df["amount_percentile_by_type"] >= 0.95).astype(int)
    df["flag_large_transfer_or_cashout"] = (
        df["transaction_type"].isin(["TRANSFER", "CASH_OUT"]) & (df["amount"] >= 200000)
    ).astype(int)
    df["flag_origin_account_emptied"] = (
        (df["old_balance_origin"] > 0)
        & (df["new_balance_origin"] <= 1)
        & (df["amount"] >= 1000)
    ).astype(int)
    df["flag_new_or_zero_destination"] = (
        (df["transaction_type"].isin(["TRANSFER", "CASH_OUT"]))
        & (df["old_balance_destination"] <= 0)
    ).astype(int)
    df["flag_origin_balance_mismatch"] = (
        (df["old_balance_origin"] > 0) & (df["origin_balance_error"] > 1)
    ).astype(int)

    risk_score = (
        df["flag_high_amount"] * 25
        + df["flag_large_transfer_or_cashout"] * 25
        + df["flag_origin_account_emptied"] * 20
        + df["flag_new_or_zero_destination"] * 15
        + df["flag_origin_balance_mismatch"] * 10
        + df["is_night_transaction"] * 5
    )
    df["risk_score"] = risk_score.clip(upper=100).astype(int)
    df["risk_band"] = pd.cut(
        df["risk_score"],
        bins=[-1, 24, 49, 74, 100],
        labels=["Low", "Medium", "High", "Critical"],
    ).astype(str)

    df["fraud_status"] = df["is_fraud"].map({0: "Legitimate", 1: "Fraud"})
    df["flagged_status"] = df["is_flagged_fraud"].map(
        {0: "Not System-Flagged", 1: "System-Flagged"}
    )

    return df.drop(columns=["type"])


def create_tableau_export(df: pd.DataFrame, max_rows: int) -> pd.DataFrame:
    """Create a Tableau-friendly extract while keeping all fraud rows."""
    if max_rows <= 0 or len(df) <= max_rows:
        return df

    fraud_rows = df[df["is_fraud"] == 1]
    legitimate_rows = df[df["is_fraud"] == 0]
    remaining_rows = max(max_rows - len(fraud_rows), 0)

    if remaining_rows == 0:
        return fraud_rows.sample(n=max_rows, random_state=42)

    legitimate_sample = legitimate_rows.sample(
        n=min(remaining_rows, len(legitimate_rows)),
        random_state=42,
    )

    return (
        pd.concat([fraud_rows, legitimate_sample], ignore_index=True)
        .sort_values(["step", "transaction_type", "amount"])
        .reset_index(drop=True)
    )


def write_exports(df: pd.DataFrame, tableau_max_rows: int) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    tableau_columns = [
        "step",
        "transaction_day",
        "transaction_hour",
        "transaction_type",
        "amount",
        "origin_account",
        "destination_account",
        "old_balance_origin",
        "new_balance_origin",
        "old_balance_destination",
        "new_balance_destination",
        "origin_balance_delta",
        "destination_balance_delta",
        "origin_balance_error",
        "destination_balance_error",
        "amount_percentile_by_type",
        "risk_score",
        "risk_band",
        "fraud_status",
        "flagged_status",
        "is_fraud",
        "is_flagged_fraud",
        "is_night_transaction",
        "flag_high_amount",
        "flag_large_transfer_or_cashout",
        "flag_origin_account_emptied",
        "flag_new_or_zero_destination",
        "flag_origin_balance_mismatch",
    ]

    tableau_df = create_tableau_export(df, tableau_max_rows)
    tableau_df[tableau_columns].to_csv(
        PROCESSED_DIR / "paysim_tableau_ready.csv",
        index=False,
    )

    daily_summary = (
        df.groupby(["transaction_day", "transaction_type"], as_index=False)
        .agg(
            transaction_count=("step", "count"),
            total_amount=("amount", "sum"),
            fraud_count=("is_fraud", "sum"),
            avg_risk_score=("risk_score", "mean"),
            system_flagged_count=("is_flagged_fraud", "sum"),
        )
        .round({"total_amount": 2, "avg_risk_score": 2})
    )
    daily_summary["fraud_rate"] = (
        daily_summary["fraud_count"] / daily_summary["transaction_count"]
    ).round(4)
    daily_summary.to_csv(PROCESSED_DIR / "daily_type_summary.csv", index=False)

    high_risk = df.sort_values(["risk_score", "amount"], ascending=[False, False]).head(500)
    high_risk[tableau_columns].to_csv(PROCESSED_DIR / "high_risk_transactions.csv", index=False)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", help="Path to the PaySim CSV file.")
    parser.add_argument(
        "--tableau-max-rows",
        type=int,
        default=250_000,
        help=(
            "Maximum rows for the Tableau-ready CSV. All fraud rows are kept, "
            "and legitimate rows are sampled. Use 0 to export every row."
        ),
    )
    args = parser.parse_args()

    input_path = find_input_path(args.input)
    df = pd.read_csv(input_path)
    df = clean_column_names(df)
    df = add_features(df)
    write_exports(df, args.tableau_max_rows)

    print(f"Input: {input_path}")
    print(f"Rows processed: {len(df):,}")
    print(f"Fraud rows: {int(df['is_fraud'].sum()):,}")
    print(f"Tableau export max rows: {args.tableau_max_rows:,}")
    print(f"Output: {PROCESSED_DIR / 'paysim_tableau_ready.csv'}")


if __name__ == "__main__":
    main()
