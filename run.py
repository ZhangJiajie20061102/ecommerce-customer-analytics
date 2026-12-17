"""End-to-end run: download -> clean -> DuckDB SQL -> results + figures.

Usage:
    python run.py            # full pipeline
    python run.py --skip-download
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
PARQUET = ROOT / "data" / "processed" / "transactions_clean.parquet"
RESULTS = ROOT / "reports" / "results"
FIGURES = ROOT / "reports" / "figures"


def split_results(sql_text: str) -> list[tuple[str, str]]:
    """Split a .sql file on '-- @result name' markers."""
    parts = re.split(r"--\s*@result\s+(\w+)", sql_text)
    if len(parts) == 1:
        return [("", sql_text)]
    out = []
    for name, body in zip(parts[1::2], parts[2::2]):
        out.append((name, body.strip().rstrip(";")))
    return out


def run_sql(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    RESULTS.mkdir(parents=True, exist_ok=True)
    frames: dict[str, pd.DataFrame] = {}
    for sql_file in sorted((ROOT / "sql").glob("*.sql")):
        for name, query in split_results(sql_file.read_text(encoding="utf-8")):
            label = name or sql_file.stem
            df = con.execute(query).fetchdf()
            df.to_csv(RESULTS / f"{label}.csv", index=False)
            frames[label] = df
            print(f"{sql_file.name} -> {label}: {len(df)} rows")
    return frames


def make_figures(frames: dict[str, pd.DataFrame]) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    monthly = frames["01_sales_analysis"]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(monthly["month"], monthly["net_sales_gbp"] / 1000, marker="o")
    ax.set_title("Monthly net sales (GBP thousands)")
    ax.set_ylabel("GBP thousands")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(FIGURES / "monthly_net_sales.png", dpi=150)
    plt.close(fig)

    cohort = frames["04_cohort_retention"]
    pivot = cohort.pivot(index="cohort_month", columns="cohort_index",
                         values="retention_rate")
    fig, ax = plt.subplots(figsize=(10, 6))
    im = ax.imshow(pivot.fillna(0).values, aspect="auto", vmin=0, vmax=1,
                   cmap="Blues")
    ax.set_xticks(range(len(pivot.columns)), pivot.columns)
    ax.set_yticks(range(len(pivot.index)),
                  [str(d)[:7] for d in pivot.index])
    ax.set_xlabel("Months since first purchase")
    ax.set_ylabel("Cohort month")
    ax.set_title("Cohort retention rate")
    fig.colorbar(im, ax=ax, label="retention")
    fig.tight_layout()
    fig.savefig(FIGURES / "cohort_retention.png", dpi=150)
    plt.close(fig)

    rfm = frames["03_customer_rfm"]
    seg = rfm.groupby("segment").agg(customers=("customer_id", "count"),
                                     monetary=("monetary_gbp", "sum"))
    seg.to_csv(RESULTS / "rfm_segment_summary.csv")
    fig, ax = plt.subplots(figsize=(9, 4))
    seg.sort_values("monetary")["monetary"].plot.barh(ax=ax)
    ax.set_xlabel("Historical net spend (GBP)")
    ax.set_title("RFM segments by historical net spend")
    fig.tight_layout()
    fig.savefig(FIGURES / "rfm_segments.png", dpi=150)
    plt.close(fig)
    print(f"figures written to {FIGURES}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-download", action="store_true")
    ap.add_argument("--skip-clean", action="store_true",
                    help="reuse existing processed parquet")
    args = ap.parse_args()
    if not args.skip_download:
        subprocess.run([sys.executable, "-m", "src.download_data"],
                       cwd=ROOT, check=True)
    if not args.skip_clean:
        subprocess.run([sys.executable, "-m", "src.clean_data"], cwd=ROOT, check=True)

    con = duckdb.connect()
    parquet_path = str(PARQUET).replace("'", "''")
    con.execute(
        f"CREATE VIEW transactions AS SELECT * FROM read_parquet('{parquet_path}')"
    )
    frames = run_sql(con)
    make_figures(frames)
    print("done. Results in reports/results, figures in reports/figures.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
