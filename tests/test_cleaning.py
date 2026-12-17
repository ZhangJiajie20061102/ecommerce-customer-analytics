import pandas as pd

from src.clean_data import clean


def sample() -> pd.DataFrame:
    return pd.DataFrame({
        "Invoice": ["100", "100", "C101", "102", "103"],
        "StockCode": ["A", "A", "A", "B", "C"],
        "Description": ["x", "x", "x", "y", "z"],
        "Quantity": [2, 2, -2, 1, 1],
        "InvoiceDate": ["2011-01-01", "2011-01-01", "2011-01-02",
                        "not-a-date", "2011-01-03"],
        "Price": [10.0, 10.0, 10.0, 5.0, 0.0],
        "Customer ID": [1, 1, 1, 2, None],
        "Country": ["UK"] * 5,
    })


def test_cleaning_rules():
    df, audit = clean(sample())
    # one exact duplicate and one unparseable date removed
    assert audit["dropped_exact_duplicates"] == 1
    assert audit["dropped_unparseable_date"] == 1
    assert audit["rows_out"] == 3
    # cancellation kept, flagged, negative amount
    cancel = df[df["is_cancellation"]]
    assert len(cancel) == 1 and cancel.iloc[0]["line_amount"] == -20.0
    # zero-price line is not a valid sale; missing customer kept
    assert audit["valid_sale_rows"] == 1
    assert audit["missing_customer_rows"] == 1
    # gross 20 + refund -20 = net 0
    assert audit["gross_sales_gbp"] == 20.0
    assert audit["net_sales_gbp"] == 0.0
