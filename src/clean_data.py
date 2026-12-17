"""Clean Online Retail II into one analysis table.

Cleaning rules (each is counted in the printed audit, nothing is
dropped silently):
- Both workbook sheets (2009-2010, 2010-2011) are stacked.
- Exact duplicate rows are removed and counted.
- Rows with an unparseable invoice date are removed and counted.
- Cancellations (invoice number starting with 'C') are KEPT and
  flagged: they carry negative quantity and are the refund record.
  Deleting them would overstate net sales.
- Rows with missing customer_id are KEPT for sales totals and
  excluded only from customer-level analysis (SQL filters them).
- line_amount = quantity * price, signed: refunds are negative.
- is_valid_sale = not a cancellation AND quantity > 0 AND price > 0.
  Zero/negative-price adjustment lines stay in the table but never
  count as sales.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_XLSX = ROOT / "data" / "raw" / "online_retail_II.xlsx"
OUT_PARQUET = ROOT / "data" / "processed" / "transactions_clean.parquet"
OUT_AUDIT = ROOT / "data" / "processed" / "cleaning_audit.json"

COLUMN_MAP = {
    "Invoice": "invoice",
    "StockCode": "stock_code",
    "Description": "description",
    "Quantity": "quantity",
    "InvoiceDate": "invoice_date",
    "Price": "price",
    "Customer ID": "customer_id",
    "Country": "country",
}


def clean(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    audit: dict = {"rows_in": int(len(df))}
    df = df.rename(columns=COLUMN_MAP).copy()
    df["invoice"] = df["invoice"].astype(str).str.strip()
    df["stock_code"] = df["stock_code"].astype(str).str.strip()
    # description/country contain stray non-text values in the raw
    # workbook; force text so parquet typing is stable.
    df["description"] = df["description"].astype("string")
    df["country"] = df["country"].astype("string")
    df["invoice_date"] = pd.to_datetime(df["invoice_date"], errors="coerce")
    bad_dates = int(df["invoice_date"].isna().sum())
    df = df[df["invoice_date"].notna()]
    audit["dropped_unparseable_date"] = bad_dates

    before = len(df)
    df = df.drop_duplicates()
    audit["dropped_exact_duplicates"] = int(before - len(df))

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    df["customer_id"] = pd.to_numeric(df["customer_id"], errors="coerce").astype("Int64")
    df["is_cancellation"] = df["invoice"].str.startswith("C")
    df["line_amount"] = df["quantity"] * df["price"]
    df["is_valid_sale"] = (
        ~df["is_cancellation"] & (df["quantity"] > 0) & (df["price"] > 0)
    )

    audit.update({
        "rows_out": int(len(df)),
        "date_min": str(df["invoice_date"].min()),
        "date_max": str(df["invoice_date"].max()),
        "cancellation_rows": int(df["is_cancellation"].sum()),
        "missing_customer_rows": int(df["customer_id"].isna().sum()),
        "missing_customer_share": round(float(df["customer_id"].isna().mean()), 4),
        "valid_sale_rows": int(df["is_valid_sale"].sum()),
        "gross_sales_gbp": round(float(df.loc[df["is_valid_sale"], "line_amount"].sum()), 2),
        "refund_amount_gbp": round(float(df.loc[df["is_cancellation"], "line_amount"].sum()), 2),
        "customers": int(df["customer_id"].nunique()),
        "countries": int(df["country"].nunique()),
    })
    audit["net_sales_gbp"] = round(audit["gross_sales_gbp"] + audit["refund_amount_gbp"], 2)
    return df.reset_index(drop=True), audit


def main() -> int:
    if not RAW_XLSX.exists():
        raise SystemExit(f"missing {RAW_XLSX}; run: python -m src.download_data")
    sheets = pd.read_excel(RAW_XLSX, sheet_name=None)
    raw = pd.concat(sheets.values(), ignore_index=True)
    print(f"sheets: { {k: len(v) for k, v in sheets.items()} }")
    df, audit = clean(raw)
    OUT_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT_PARQUET, index=False)
    OUT_AUDIT.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(audit, indent=2, ensure_ascii=False))
    print(f"wrote {OUT_PARQUET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
