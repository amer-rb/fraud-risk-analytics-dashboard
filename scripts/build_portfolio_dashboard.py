"""Build a saved HTML dashboard and portfolio case study from PaySim outputs."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
DASHBOARD_DIR = ROOT / "dashboard"
DOCS_DIR = ROOT / "docs"


def money_short(value: float) -> str:
    abs_value = abs(value)
    if abs_value >= 1_000_000_000:
        return f"${value / 1_000_000_000:.2f}B"
    if abs_value >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    if abs_value >= 1_000:
        return f"${value / 1_000:.2f}K"
    return f"${value:,.0f}"


def number_short(value: float) -> str:
    abs_value = abs(value)
    if abs_value >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    if abs_value >= 1_000:
        return f"{value / 1_000:.1f}K"
    return f"{value:,.0f}"


def pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    transactions_path = PROCESSED_DIR / "paysim_tableau_ready.csv"
    daily_path = PROCESSED_DIR / "daily_type_summary.csv"
    high_risk_path = PROCESSED_DIR / "high_risk_transactions.csv"

    missing = [
        str(path)
        for path in [transactions_path, daily_path, high_risk_path]
        if not path.exists()
    ]
    if missing:
        raise FileNotFoundError(
            "Missing processed files. Run scripts/prepare_paysim.py first: "
            + ", ".join(missing)
        )

    transactions = pd.read_csv(transactions_path)
    daily = pd.read_csv(daily_path)
    high_risk = pd.read_csv(high_risk_path)
    return transactions, daily, high_risk


def build_metrics(
    transactions: pd.DataFrame, daily: pd.DataFrame, high_risk: pd.DataFrame
) -> dict:
    fraud_rows = transactions[transactions["is_fraud"] == 1].copy()

    full_type_counts = (
        daily.groupby("transaction_type", as_index=False)
        .agg(
            transaction_count=("transaction_count", "sum"),
            total_value=("total_amount", "sum"),
        )
    )
    fraud_by_type = (
        fraud_rows.groupby("transaction_type", as_index=False)
        .agg(
            fraud_count=("is_fraud", "sum"),
            fraud_value=("amount", "sum"),
            avg_risk_score=("risk_score", "mean"),
        )
    )
    type_summary = full_type_counts.merge(
        fraud_by_type, on="transaction_type", how="left"
    ).fillna({"fraud_count": 0, "fraud_value": 0, "avg_risk_score": 0})
    type_summary["fraud_rate"] = (
        type_summary["fraud_count"] / type_summary["transaction_count"]
    )
    type_summary = type_summary.sort_values("fraud_value", ascending=False)

    risk_band_order = ["Low", "Medium", "High", "Critical"]
    flag_labels = {
        "flag_high_amount": "High amount",
        "flag_large_transfer_or_cashout": "Large transfer/cash-out",
        "flag_origin_account_emptied": "Origin account emptied",
        "flag_new_or_zero_destination": "New/zero destination",
        "flag_origin_balance_mismatch": "Origin balance mismatch",
    }

    def summarize_segment(transaction_type: str | None = None) -> dict:
        if transaction_type:
            daily_scope = daily[daily["transaction_type"] == transaction_type]
            fraud_scope = fraud_rows[fraud_rows["transaction_type"] == transaction_type]
            high_risk_scope = high_risk[high_risk["transaction_type"] == transaction_type]
        else:
            daily_scope = daily
            fraud_scope = fraud_rows
            high_risk_scope = high_risk

        total_transactions = int(daily_scope["transaction_count"].sum())
        total_value = float(daily_scope["total_amount"].sum())
        fraud_count = int(fraud_scope["is_fraud"].sum())
        fraud_value = float(fraud_scope["amount"].sum())
        fraud_rate = fraud_count / total_transactions if total_transactions else 0
        avg_risk_score = (
            float(
                (daily_scope["avg_risk_score"] * daily_scope["transaction_count"]).sum()
                / total_transactions
            )
            if total_transactions
            else 0
        )

        fraud_by_risk = (
            fraud_scope.groupby("risk_band", as_index=False)
            .agg(fraud_count=("is_fraud", "sum"), fraud_value=("amount", "sum"))
            .set_index("risk_band")
            .reindex(risk_band_order)
            .fillna(0)
            .reset_index()
        )
        fraud_by_risk["fraud_share"] = (
            fraud_by_risk["fraud_count"] / fraud_count if fraud_count else 0
        )

        daily_fraud = (
            fraud_scope.groupby("transaction_day", as_index=False)
            .agg(fraud_count=("is_fraud", "sum"), fraud_value=("amount", "sum"))
        )
        daily_volume = (
            daily_scope.groupby("transaction_day", as_index=False)
            .agg(transaction_count=("transaction_count", "sum"))
        )
        daily_trend = daily_volume.merge(
            daily_fraud, on="transaction_day", how="left"
        ).fillna({"fraud_count": 0, "fraud_value": 0})
        daily_trend["fraud_rate"] = (
            daily_trend["fraud_count"] / daily_trend["transaction_count"]
        )

        top_flags = []
        for flag, label in flag_labels.items():
            flagged = fraud_scope[fraud_scope[flag] == 1]
            top_flags.append(
                {
                    "flag": label,
                    "fraud_count": int(flagged["is_fraud"].sum()),
                    "fraud_value": float(flagged["amount"].sum()),
                    "fraud_capture": (
                        float(flagged["is_fraud"].sum()) / fraud_count
                        if fraud_count
                        else 0
                    ),
                }
            )
        top_flags = sorted(top_flags, key=lambda item: item["fraud_count"], reverse=True)

        top_transactions = (
            high_risk_scope[
                [
                    "transaction_type",
                    "amount",
                    "risk_score",
                    "risk_band",
                    "fraud_status",
                    "origin_account",
                    "destination_account",
                ]
            ]
            .head(12)
            .to_dict(orient="records")
        )

        return {
            "kpis": {
                "total_transactions": total_transactions,
                "total_value": total_value,
                "fraud_count": fraud_count,
                "fraud_value": fraud_value,
                "fraud_rate": fraud_rate,
                "avg_risk_score": avg_risk_score,
            },
            "risk_summary": fraud_by_risk.to_dict(orient="records"),
            "daily_trend": daily_trend.to_dict(orient="records"),
            "top_flags": top_flags,
            "top_transactions": top_transactions,
            "formatted": {
                "total_transactions": f"{total_transactions:,}",
                "total_value": money_short(total_value),
                "fraud_count": f"{fraud_count:,}",
                "fraud_value": money_short(fraud_value),
                "fraud_rate": pct(fraud_rate),
                "avg_risk_score": f"{avg_risk_score:.2f}",
            },
        }

    segments = {"All": summarize_segment()}
    for transaction_type in sorted(daily["transaction_type"].unique()):
        segments[transaction_type] = summarize_segment(transaction_type)

    return {
        "kpis": segments["All"]["kpis"],
        "type_summary": type_summary.to_dict(orient="records"),
        "risk_summary": segments["All"]["risk_summary"],
        "daily_trend": segments["All"]["daily_trend"],
        "top_flags": segments["All"]["top_flags"],
        "top_transactions": segments["All"]["top_transactions"],
        "formatted": segments["All"]["formatted"],
        "segments": segments,
    }


def write_dashboard(metrics: dict) -> Path:
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DASHBOARD_DIR / "index.html"
    data_json = json.dumps(metrics)

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Fraud Risk Analytics Dashboard</title>
  <style>
    :root {{
      --ink: #4a4f58;
      --muted: #6c7280;
      --line: #d9dee8;
      --panel: #ffffff;
      --page: #eef3fb;
      --rail: #e4ecf8;
      --fraud: #c43d3d;
      --safe: #dbe4f2;
      --accent: #6697f6;
      --accent-strong: #4f86ee;
      --accent-soft: #edf4ff;
      --success: #18a118;
      --warning: #5f6f89;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--page);
      color: var(--ink);
    }}
    .app-shell {{
      display: grid;
      grid-template-columns: 156px minmax(0, 1fr);
      min-height: 100vh;
    }}
    .side-rail {{
      position: sticky;
      top: 0;
      height: 100vh;
      background: var(--rail);
      border-right: 1px solid #d5deec;
      box-shadow: 8px 0 28px rgba(44, 65, 101, 0.08);
      display: flex;
      flex-direction: column;
      padding: 30px 18px;
      gap: 16px;
    }}
    .rail-title {{
      color: #7a8391;
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.14em;
      line-height: 1.45;
      text-transform: uppercase;
      margin-bottom: 4px;
    }}
    .dashboard {{
      width: min(1220px, 100%);
      margin: 0 auto;
      padding: 42px 32px 38px;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      gap: 28px;
      align-items: flex-start;
      margin-bottom: 26px;
    }}
    .eyebrow {{
      margin: 0 0 8px;
      color: var(--muted);
      font-size: 15px;
      font-weight: 400;
      letter-spacing: 0;
    }}
    .eyebrow strong {{
      font-weight: 700;
    }}
    h1 {{
      margin: 0 0 30px;
      font-size: 29px;
      font-weight: 300;
      letter-spacing: 0.04em;
      color: #575b61;
    }}
    .subtitle {{
      margin: 0;
      color: var(--muted);
      font-size: 14px;
    }}
    .header-tools {{
      display: flex;
      flex-direction: column;
      align-items: flex-end;
      gap: 24px;
      padding-top: 24px;
      min-width: 420px;
    }}
    .last-updated {{
      color: var(--muted);
      font-size: 11px;
      white-space: nowrap;
    }}
    .last-updated::before {{
      content: "";
      width: 5px;
      height: 5px;
      border-radius: 50%;
      background: var(--success);
      display: inline-block;
      margin-right: 6px;
      vertical-align: 1px;
    }}
    .segmented {{
      display: grid;
      gap: 10px;
    }}
    .segmented button {{
      appearance: none;
      border: 0;
      background: rgba(255, 255, 255, 0.55);
      color: #333942;
      border-radius: 10px;
      width: 100%;
      padding: 11px 12px;
      font: inherit;
      font-size: 13px;
      font-weight: 700;
      text-align: left;
      cursor: pointer;
      box-shadow: inset 0 0 0 1px rgba(137, 149, 166, 0.16);
      transition: background 0.15s ease, box-shadow 0.15s ease, color 0.15s ease;
    }}
    .segmented button:hover {{
      background: #fff;
    }}
    .segmented button.active {{
      background: var(--accent);
      color: #fff;
      font-weight: 700;
      box-shadow: 0 2px 6px rgba(102, 151, 246, 0.45);
    }}
    .focus-note {{
      color: var(--muted);
      font-size: 12px;
      line-height: 1.35;
      border-left: 3px solid var(--accent);
      padding-left: 12px;
      max-width: 380px;
    }}
    .kpis {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 20px;
      margin-bottom: 20px;
    }}
    .card, .chart, .table-card {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 14px;
      box-shadow: none;
    }}
    .card {{
      overflow: hidden;
      padding: 20px 24px;
      min-height: 96px;
    }}
    .card .label {{
      color: var(--muted);
      font-size: 9px;
      letter-spacing: 0.22em;
      text-transform: uppercase;
      margin-bottom: 14px;
    }}
    .card .value {{
      font-size: 25px;
      font-weight: 300;
      line-height: 1.05;
      color: #53575d;
    }}
    .card .note {{
      margin-top: 8px;
      font-size: 11px;
      color: var(--muted);
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 20px;
      align-items: start;
    }}
    .chart {{
      padding: 22px 20px 18px;
      min-height: 372px;
    }}
    .chart.wide {{
      grid-column: 1 / -1;
    }}
    .chart h2, .table-card h2 {{
      margin: 0 0 4px;
      font-size: 13px;
      font-weight: 700;
      text-align: center;
      letter-spacing: 0;
      color: #545961;
    }}
    .chart p, .table-card p {{
      margin: 0 0 16px;
      font-size: 12px;
      color: var(--muted);
      line-height: 1.35;
      text-align: center;
    }}
    svg {{
      display: block;
      width: 100%;
      height: auto;
      overflow: visible;
    }}
    .axis, .tick {{
      stroke: #d6dce5;
      stroke-width: 1;
    }}
    .axis-label, .chart-label {{
      fill: var(--muted);
      font-size: 12px;
    }}
    .value-label {{
      fill: var(--ink);
      font-size: 12px;
      font-weight: 650;
    }}
    .legend {{
      display: flex;
      gap: 14px;
      align-items: center;
      margin-top: 8px;
      color: var(--muted);
      font-size: 12px;
    }}
    .legend span {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}
    .swatch {{
      width: 11px;
      height: 11px;
      border-radius: 2px;
      display: inline-block;
    }}
    .insights {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 20px;
      margin: 20px 0;
    }}
    .insight {{
      padding: 18px 20px;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 14px;
      box-shadow: none;
    }}
    .insight:nth-child(2) {{
      border-left-color: var(--fraud);
    }}
    .insight:nth-child(3) {{
      border-left-color: var(--warning);
    }}
    .insight strong {{
      display: block;
      margin-bottom: 6px;
      font-size: 14px;
    }}
    .insight p {{
      margin: 0;
      color: #344054;
      font-size: 13px;
      line-height: 1.4;
    }}
    .table-card {{
      grid-column: 1 / -1;
      padding: 22px 20px 18px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }}
    th, td {{
      border-bottom: 1px solid var(--line);
      padding: 10px 8px;
      text-align: left;
      vertical-align: middle;
    }}
    th {{
      color: var(--muted);
      font-size: 12px;
      font-weight: 700;
      background: #f4f7fb;
    }}
    tbody tr:hover {{
      background: #f9fafb;
    }}
    td.num, th.num {{
      text-align: right;
    }}
    footer {{
      margin-top: 18px;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
    }}
    @media (max-width: 980px) {{
      .app-shell {{
        grid-template-columns: 1fr;
      }}
      .side-rail {{
        display: none;
      }}
      .dashboard {{
        padding: 22px;
      }}
      .kpis, .grid, .insights {{
        grid-template-columns: 1fr;
      }}
      header {{
        display: block;
      }}
      .header-tools {{
        align-items: flex-start;
        min-width: 0;
      }}
    }}
  </style>
</head>
<body>
  <div class="app-shell">
    <aside class="side-rail" aria-label="Dashboard navigation">
      <div class="rail-title">Transaction Focus</div>
      <div class="segmented" id="typeControls"></div>
    </aside>
  <main class="dashboard">
    <header>
      <div>
        <h1>Fraud Risk Analytics Dashboard</h1>
        <p class="eyebrow">Welcome, <strong>Guest!</strong></p>
        <p class="subtitle">PaySim transaction analysis using Python, SQL, and a rule-based investigation score.</p>
      </div>
      <div class="header-tools">
        <div class="last-updated">Generated: June 01, 2026</div>
        <div class="focus-note" id="focusNote"></div>
      </div>
    </header>

    <section class="kpis" id="kpis"></section>

    <section class="insights">
      <div class="insight">
        <strong>Fraud is highly concentrated</strong>
        <p>Confirmed fraud appears in Transfer and Cash-out activity, making those transaction types the first monitoring priority.</p>
      </div>
      <div class="insight">
        <strong>Fraud value is material</strong>
        <p>The confirmed fraud exposure is over $12B in the PaySim simulation, giving the dashboard a clear business impact story.</p>
      </div>
      <div class="insight">
        <strong>Risk rules create a review queue</strong>
        <p>The rule-based flags help prioritize unusual amounts, emptied origin accounts, and risky transfer/cash-out patterns.</p>
      </div>
    </section>

    <section class="grid">
      <article class="chart">
        <h2>Fraud Value by Transaction Type</h2>
        <p>Transfer and Cash-out represent the confirmed fraud exposure in the dataset.</p>
        <div id="fraudValueByType"></div>
      </article>

      <article class="chart">
        <h2>Fraud Rate by Transaction Type</h2>
        <p>Fraud count divided by the full transaction volume for each type.</p>
        <div id="fraudRateByType"></div>
      </article>

      <article class="chart">
        <h2>Confirmed Fraud by Risk Band</h2>
        <p>Distribution of confirmed fraud across the engineered risk bands.</p>
        <div id="fraudByRisk"></div>
      </article>

      <article class="chart">
        <h2>Most Useful Fraud Flags</h2>
        <p>Rule flags ranked by the share of confirmed fraud transactions they capture.</p>
        <div id="flagCapture"></div>
      </article>

      <article class="chart wide">
        <h2>Daily Fraud Trend</h2>
        <p>Confirmed fraud activity over PaySim simulation days.</p>
        <div id="dailyTrend"></div>
      </article>

      <article class="table-card">
        <h2>Top High-Risk Transactions</h2>
        <p>Sample of transactions that would be prioritized for analyst review.</p>
        <div id="topTransactions"></div>
      </article>
    </section>

    <footer>
      Data note: headline transaction volume uses the full PaySim processed summary. Fraud counts and fraud value use the Tableau-ready extract, which preserves all confirmed fraud rows while sampling legitimate transactions for dashboard performance.
    </footer>
  </main>
  </div>

  <script>
    const metrics = {data_json};

    const formatMoney = value => {{
      const abs = Math.abs(value);
      if (abs >= 1e9) return "$" + (value / 1e9).toFixed(2) + "B";
      if (abs >= 1e6) return "$" + (value / 1e6).toFixed(2) + "M";
      if (abs >= 1e3) return "$" + (value / 1e3).toFixed(1) + "K";
      return "$" + value.toLocaleString();
    }};
    const formatNum = value => value.toLocaleString(undefined, {{ maximumFractionDigits: 0 }});
    const formatPct = value => (value * 100).toFixed(2) + "%";
    const typeLabels = {{
      All: "All Types",
      TRANSFER: "Transfer",
      CASH_OUT: "Cash-out",
      CASH_IN: "Cash-in",
      PAYMENT: "Payment",
      DEBIT: "Debit"
    }};
    const typeLabel = type => typeLabels[type] || type;
    let currentType = "All";

    function currentSegment() {{
      return metrics.segments[currentType] || metrics.segments.All;
    }}

    function renderControls() {{
      const preferredOrder = ["All", "TRANSFER", "CASH_OUT"];
      const controlLabels = {{
        All: "All Types",
        TRANSFER: "Transfer",
        CASH_OUT: "Cashout"
      }};
      const available = Object.keys(metrics.segments);
      const ordered = preferredOrder.filter(type => available.includes(type));
      document.getElementById("typeControls").innerHTML = ordered.map(type => `
        <button type="button" class="${{type === currentType ? "active" : ""}}" data-type="${{type}}">
          ${{controlLabels[type] || typeLabel(type)}}
        </button>
      `).join("");
      document.querySelectorAll("#typeControls button").forEach(button => {{
        button.addEventListener("click", () => {{
          currentType = button.dataset.type;
          renderDashboard();
        }});
      }});
    }}

    function renderFocusNote(segment) {{
      const label = currentType === "All" ? "all transaction types" : typeLabel(currentType);
      document.getElementById("focusNote").textContent =
        `Showing ${{label}}. This focus updates the KPIs, risk bands, fraud flags, daily trend, and high-risk review queue.`;
    }}

    function renderKpis(segment) {{
      const f = segment.formatted;
      const cards = [
        ["Total Transactions", f.total_transactions, "Full PaySim dataset"],
        ["Confirmed Fraud", f.fraud_count, "Labeled fraud rows"],
        ["Fraud Rate", f.fraud_rate, "Full dataset rate"],
        ["Fraud Value", f.fraud_value, "Confirmed exposure"],
        ["Avg Risk Score", f.avg_risk_score, "Weighted average"]
      ];
      document.getElementById("kpis").innerHTML = cards.map(([label, value, note]) => `
        <div class="card">
          <div class="label">${{label}}</div>
          <div class="value">${{value}}</div>
          <div class="note">${{note}}</div>
        </div>
      `).join("");
    }}

    function barChart(el, data, options) {{
      const width = 640;
      const height = 310;
      const margin = {{ top: 18, right: 32, bottom: 66, left: 86 }};
      const plotW = width - margin.left - margin.right;
      const plotH = height - margin.top - margin.bottom;
      const max = Math.max(...data.map(d => d.value), 1);
      const barW = plotW / data.length * 0.62;
      const gap = plotW / data.length;
      const rows = data.map((d, i) => {{
        const h = d.value / max * plotH;
        const x = margin.left + i * gap + (gap - barW) / 2;
        const y = margin.top + plotH - h;
        return `
          <rect x="${{x}}" y="${{y}}" width="${{barW}}" height="${{h}}" fill="${{d.color || options.color}}" opacity="${{d.opacity ?? 1}}" stroke="${{d.stroke || "none"}}" stroke-width="3" rx="3"></rect>
          <text x="${{x + barW / 2}}" y="${{Math.max(14, y - 7)}}" class="value-label" text-anchor="middle">${{d.labelValue}}</text>
          <text x="${{x + barW / 2}}" y="${{margin.top + plotH + 24}}" class="chart-label" text-anchor="middle">${{d.label}}</text>
        `;
      }}).join("");
      const ticks = [0, 0.25, 0.5, 0.75, 1].map(t => {{
        const y = margin.top + plotH - t * plotH;
        return `
          <line x1="${{margin.left}}" y1="${{y}}" x2="${{margin.left + plotW}}" y2="${{y}}" class="tick"></line>
          <text x="${{margin.left - 10}}" y="${{y + 4}}" class="axis-label" text-anchor="end">${{options.tick(max * t)}}</text>
        `;
      }}).join("");
      document.getElementById(el).innerHTML = `
        <svg viewBox="0 0 ${{width}} ${{height}}" role="img" aria-label="${{options.title}}">
          ${{ticks}}
          <line x1="${{margin.left}}" y1="${{margin.top + plotH}}" x2="${{margin.left + plotW}}" y2="${{margin.top + plotH}}" class="axis"></line>
          ${{rows}}
        </svg>
      `;
    }}

    function horizontalBarChart(el, data, options) {{
      const width = 640;
      const height = 310;
      const margin = {{ top: 18, right: 92, bottom: 30, left: 186 }};
      const plotW = width - margin.left - margin.right;
      const plotH = height - margin.top - margin.bottom;
      const max = Math.max(...data.map(d => d.value), 1);
      const rowH = plotH / data.length;
      const barH = Math.min(28, rowH * 0.58);
      const rows = data.map((d, i) => {{
        const w = d.value / max * plotW;
        const y = margin.top + i * rowH + (rowH - barH) / 2;
        const x = margin.left;
        return `
          <text x="${{margin.left - 10}}" y="${{y + barH / 2 + 4}}" class="chart-label" text-anchor="end">${{d.label}}</text>
          <rect x="${{x}}" y="${{y}}" width="${{w}}" height="${{barH}}" fill="${{d.color || options.color}}" rx="3"></rect>
          <text x="${{x + w + 8}}" y="${{y + barH / 2 + 4}}" class="value-label">${{d.labelValue}}</text>
        `;
      }}).join("");
      const ticks = [0, 0.25, 0.5, 0.75, 1].map(t => {{
        const x = margin.left + t * plotW;
        return `
          <line x1="${{x}}" y1="${{margin.top}}" x2="${{x}}" y2="${{margin.top + plotH}}" class="tick"></line>
          <text x="${{x}}" y="${{height - 8}}" class="axis-label" text-anchor="middle">${{options.tick(max * t)}}</text>
        `;
      }}).join("");
      document.getElementById(el).innerHTML = `
        <svg viewBox="0 0 ${{width}} ${{height}}" role="img" aria-label="${{options.title}}">
          ${{ticks}}
          <line x1="${{margin.left}}" y1="${{margin.top + plotH}}" x2="${{margin.left + plotW}}" y2="${{margin.top + plotH}}" class="axis"></line>
          ${{rows}}
        </svg>
      `;
    }}

    function lineChart(el, data) {{
      const width = 1280;
      const height = 320;
      const margin = {{ top: 18, right: 28, bottom: 48, left: 74 }};
      const plotW = width - margin.left - margin.right;
      const plotH = height - margin.top - margin.bottom;
      const maxX = Math.max(...data.map(d => d.transaction_day));
      const minX = Math.min(...data.map(d => d.transaction_day));
      const maxY = Math.max(...data.map(d => d.fraud_count), 1);
      const points = data.map(d => {{
        const x = margin.left + ((d.transaction_day - minX) / (maxX - minX || 1)) * plotW;
        const y = margin.top + plotH - (d.fraud_count / maxY) * plotH;
        return [x, y, d];
      }});
      const path = points.map((p, i) => `${{i === 0 ? "M" : "L"}} ${{p[0].toFixed(1)}} ${{p[1].toFixed(1)}}`).join(" ");
      const ticks = [0, 0.25, 0.5, 0.75, 1].map(t => {{
        const y = margin.top + plotH - t * plotH;
        return `
          <line x1="${{margin.left}}" y1="${{y}}" x2="${{margin.left + plotW}}" y2="${{y}}" class="tick"></line>
          <text x="${{margin.left - 10}}" y="${{y + 4}}" class="axis-label" text-anchor="end">${{Math.round(maxY * t)}}</text>
        `;
      }}).join("");
      const dots = points.map(([x, y, d]) => `<circle cx="${{x}}" cy="${{y}}" r="3.5" fill="#d93838"><title>Day ${{d.transaction_day}}: ${{d.fraud_count}} fraud transactions</title></circle>`).join("");
      document.getElementById(el).innerHTML = `
        <svg viewBox="0 0 ${{width}} ${{height}}" role="img" aria-label="Daily fraud trend">
          ${{ticks}}
          <path d="${{path}}" fill="none" stroke="#d93838" stroke-width="3"></path>
          ${{dots}}
          <line x1="${{margin.left}}" y1="${{margin.top + plotH}}" x2="${{margin.left + plotW}}" y2="${{margin.top + plotH}}" class="axis"></line>
          <text x="${{margin.left}}" y="${{height - 10}}" class="axis-label">Simulation day</text>
        </svg>
      `;
    }}

    function renderTable(segment) {{
      const rows = segment.top_transactions.map(row => `
        <tr>
          <td>${{typeLabel(row.transaction_type)}}</td>
          <td class="num">${{formatMoney(row.amount)}}</td>
          <td class="num">${{row.risk_score}}</td>
          <td>${{row.risk_band}}</td>
          <td>${{row.fraud_status}}</td>
          <td>${{row.origin_account}}</td>
          <td>${{row.destination_account}}</td>
        </tr>
      `).join("") || `<tr><td colspan="7">No high-risk transactions for this focus.</td></tr>`;
      document.getElementById("topTransactions").innerHTML = `
        <table>
          <thead>
            <tr>
              <th>Type</th>
              <th class="num">Amount</th>
              <th class="num">Risk Score</th>
              <th>Risk Band</th>
              <th>Status</th>
              <th>Origin</th>
              <th>Destination</th>
            </tr>
          </thead>
          <tbody>${{rows}}</tbody>
        </table>
      `;
    }}

    function typeBarStyle(row, activeColor) {{
      const isFocused = currentType === "All" || row.transaction_type === currentType;
      return {{
        opacity: isFocused ? 1 : 0.35,
        stroke: row.transaction_type === currentType ? "#17202a" : "none",
        color: row.fraud_count > 0 || row.fraud_value > 0 ? activeColor : "#cbd5e1"
      }};
    }}

    function renderDashboard() {{
      const segment = currentSegment();
      renderControls();
      renderFocusNote(segment);
      renderKpis(segment);

      barChart("fraudValueByType", metrics.type_summary.map(d => ({{
        label: typeLabel(d.transaction_type),
        value: d.fraud_value,
        labelValue: formatMoney(d.fraud_value),
        ...typeBarStyle(d, "#d93838")
      }})), {{ color: "#d93838", tick: formatMoney, title: "Fraud value by transaction type" }});

      barChart("fraudRateByType", metrics.type_summary.map(d => ({{
        label: typeLabel(d.transaction_type),
        value: d.fraud_rate,
        labelValue: formatPct(d.fraud_rate),
        ...typeBarStyle(d, "#0f766e")
      }})), {{ color: "#0f766e", tick: formatPct, title: "Fraud rate by transaction type" }});

      barChart("fraudByRisk", segment.risk_summary.map(d => ({{
        label: d.risk_band,
        value: d.fraud_count,
        labelValue: formatNum(d.fraud_count),
        color: d.risk_band === "Critical" ? "#991b1b" : d.risk_band === "High" ? "#d93838" : d.risk_band === "Medium" ? "#f59e0b" : "#8fb6d8"
      }})), {{ color: "#d93838", tick: formatNum, title: "Confirmed fraud by risk band" }});

      horizontalBarChart("flagCapture", segment.top_flags.map(d => ({{
        label: d.flag,
        value: d.fraud_capture,
        labelValue: formatPct(d.fraud_capture),
        color: d.fraud_count > 0 ? "#0f766e" : "#cbd5e1"
      }})), {{ color: "#0f766e", tick: formatPct, title: "Fraud flag capture" }});

      lineChart("dailyTrend", segment.daily_trend);
      renderTable(segment);
    }}

    renderDashboard();
  </script>
</body>
</html>
"""
    output_path.write_text(html, encoding="utf-8")
    return output_path


def write_case_study(metrics: dict) -> Path:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    output_path = DOCS_DIR / "portfolio_case_study.md"
    f = metrics["formatted"]
    top_types = [
        row
        for row in metrics["type_summary"]
        if row["fraud_count"] > 0
    ][:2]

    case_study = f"""# Fraud Risk Analytics Dashboard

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

- Total transactions analyzed: {f["total_transactions"]}
- Confirmed fraud transactions: {f["fraud_count"]}
- Fraud rate: {f["fraud_rate"]}
- Confirmed fraud value: {f["fraud_value"]}
- Average risk score: {f["avg_risk_score"]}

## Main Findings

1. Fraud exposure is concentrated in two transaction types.

   {top_types[0]["transaction_type"]} produced {money_short(top_types[0]["fraud_value"])} in confirmed fraud value, while {top_types[1]["transaction_type"]} produced {money_short(top_types[1]["fraud_value"])}.

2. Fraud is rare overall, but financially significant.

   The full dataset fraud rate is {f["fraud_rate"]}, but the confirmed fraud value is {f["fraud_value"]}. This makes fraud prioritization important even when the transaction count is small relative to total volume.

3. Rule-based flags can create a practical investigation queue.

   The dashboard uses flags for high amounts, large transfer/cash-out activity, emptied origin accounts, new or zero-balance destinations, and balance mismatches. These flags are combined into a simple risk score.

## Recommendations

- Prioritize real-time monitoring for TRANSFER and CASH_OUT transactions.
- Route high-value transfer and cash-out activity into an analyst review queue when the origin account is emptied or the destination account has a zero starting balance.
- Track fraud value, not only fraud count, because a small number of transactions can represent a large financial exposure.
- Use the risk score as a triage tool, then validate it with analyst feedback before using it operationally.

## Resume Bullet

Built a fraud risk analytics dashboard using Python, SQL, and PaySim transaction data; engineered rule-based risk flags, analyzed 6.3M+ transactions, and identified TRANSFER and CASH_OUT activity as the primary drivers of confirmed fraud exposure.
"""
    output_path.write_text(case_study, encoding="utf-8")
    return output_path


def main() -> None:
    transactions, daily, high_risk = load_data()
    metrics = build_metrics(transactions, daily, high_risk)
    dashboard_path = write_dashboard(metrics)
    case_study_path = write_case_study(metrics)

    print(f"Dashboard: {dashboard_path}")
    print(f"Case study: {case_study_path}")
    print(f"Confirmed fraud value: {metrics['formatted']['fraud_value']}")
    print(f"Full dataset fraud rate: {metrics['formatted']['fraud_rate']}")


if __name__ == "__main__":
    main()
