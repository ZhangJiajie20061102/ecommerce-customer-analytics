import duckdb
import pandas as pd

from run import split_results


def tiny_con():
    df = pd.DataFrame({
        "invoice": ["1", "2", "C3", "4"],
        "invoice_date": pd.to_datetime(
            ["2011-01-05", "2011-02-05", "2011-02-06", "2011-01-07"]),
        "customer_id": pd.array([1, 1, 1, 2], dtype="Int64"),
        "country": ["UK"] * 4,
        "quantity": [1, 1, -1, 2],
        "price": [100.0, 50.0, 50.0, 10.0],
        "line_amount": [100.0, 50.0, -50.0, 20.0],
        "is_cancellation": [False, False, True, False],
        "is_valid_sale": [True, True, False, True],
    })
    con = duckdb.connect()
    con.register("transactions", df)
    return con


def test_monthly_net_sales():
    from pathlib import Path
    sql = Path("sql/01_sales_analysis.sql").read_text(encoding="utf-8")
    df = tiny_con().execute(sql).fetchdf()
    jan = df[df["month"].astype(str).str.startswith("2011-01")].iloc[0]
    feb = df[df["month"].astype(str).str.startswith("2011-02")].iloc[0]
    assert jan["net_sales_gbp"] == 120.0
    assert feb["gross_sales_gbp"] == 50.0
    assert feb["refunds_gbp"] == -50.0
    assert feb["net_sales_gbp"] == 0.0


def test_split_results_markers():
    parts = split_results("-- @result a\nSELECT 1;\n-- @result b\nSELECT 2;")
    assert [name for name, _ in parts] == ["a", "b"]


def test_cohort_retention_bounds():
    from pathlib import Path
    sql = Path("sql/04_cohort_retention.sql").read_text(encoding="utf-8")
    df = tiny_con().execute(sql).fetchdf()
    assert df["retention_rate"].between(0, 1).all()
    # everyone is active in their cohort month
    assert (df[df["cohort_index"] == 0]["retention_rate"] == 1.0).all()
