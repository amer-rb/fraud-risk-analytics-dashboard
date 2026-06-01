"""Create a small PaySim-like sample file for local testing.

The real project should use the full PaySim CSV in data/raw. This sample keeps
the pipeline runnable before the full dataset is downloaded.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SAMPLE_PATH = RAW_DIR / "paysim_sample.csv"


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    rows = [
        [1, "PAYMENT", 9839.64, "C1231006815", 170136.00, 160296.36, "M1979787155", 0.00, 0.00, 0, 0],
        [1, "PAYMENT", 1864.28, "C1666544295", 21249.00, 19384.72, "M2044282225", 0.00, 0.00, 0, 0],
        [1, "TRANSFER", 181.00, "C1305486145", 181.00, 0.00, "C553264065", 0.00, 0.00, 1, 0],
        [1, "CASH_OUT", 181.00, "C840083671", 181.00, 0.00, "C38997010", 21182.00, 0.00, 1, 0],
        [2, "CASH_IN", 143129.34, "C905080434", 12000.00, 155129.34, "C476402209", 1000000.00, 856870.66, 0, 0],
        [3, "DEBIT", 5337.77, "C1670993182", 41720.00, 36382.23, "C1058634310", 41898.00, 47235.77, 0, 0],
        [8, "TRANSFER", 224606.64, "C1670993183", 224606.64, 0.00, "C1058634311", 0.00, 0.00, 1, 0],
        [8, "CASH_OUT", 224606.64, "C1670993184", 224606.64, 0.00, "C1058634312", 354678.92, 579285.56, 1, 0],
        [16, "TRANSFER", 10000000.00, "C9999999991", 19887819.06, 9887819.06, "C9999999992", 0.00, 0.00, 0, 1],
        [26, "CASH_OUT", 607193.64, "C1111111111", 10000.00, 0.00, "C2222222222", 45000.00, 652193.64, 0, 0],
        [48, "PAYMENT", 125.22, "C3333333333", 5000.00, 4874.78, "M4444444444", 0.00, 0.00, 0, 0],
        [72, "TRANSFER", 877418.88, "C5555555555", 877418.88, 0.00, "C6666666666", 0.00, 0.00, 1, 0],
    ]

    columns = [
        "step",
        "type",
        "amount",
        "nameOrig",
        "oldbalanceOrg",
        "newbalanceOrig",
        "nameDest",
        "oldbalanceDest",
        "newbalanceDest",
        "isFraud",
        "isFlaggedFraud",
    ]

    pd.DataFrame(rows, columns=columns).to_csv(SAMPLE_PATH, index=False)
    print(f"Wrote {SAMPLE_PATH}")


if __name__ == "__main__":
    main()
