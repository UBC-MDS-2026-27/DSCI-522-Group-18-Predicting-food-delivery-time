"""Unit tests for src.split_by_date."""

import pandas as pd
import pytest

from src.split_by_date import split_by_date


def _make_orders() -> pd.DataFrame:
    """Create a small labeled orders DataFrame spanning the default cutoff."""
    return pd.DataFrame(
        {
            " ID ": ["0x01 ", "0x02", "0x03 ", "0x04"],
            "Order_Date": ["20-03-2022", "26-03-2022", "27-03-2022", "02-04-2022"],
            "Time_taken(min)": ["(min) 20", "(min) 25", "(min) 30", "(min) 22"],
        }
    )


# Normal cases
def test_split_by_date_default_cutoff():
    """Orders before 2022-03-27 go to train; orders on/after go to test."""
    orders = _make_orders()
    original = orders.copy(deep=True)

    train, test = split_by_date(orders)

    assert list(train["ID"]) == ["0x01", "0x02"]
    assert list(test["ID"]) == ["0x03", "0x04"]
    assert (train["Order_Date"] < pd.Timestamp("2022-03-27")).all()
    assert (test["Order_Date"] >= pd.Timestamp("2022-03-27")).all()
    pd.testing.assert_frame_equal(orders, original)


def test_split_by_date_custom_cutoff():
    """A custom cutoff timestamp splits orders at the requested date."""
    orders = _make_orders()
    train, test = split_by_date(orders, cutoff=pd.Timestamp("2022-03-26"))

    assert list(train["ID"]) == ["0x01"]
    assert list(test["ID"]) == ["0x02", "0x03", "0x04"]


# Edge cases
def test_split_by_date_skips_missing_and_invalid_dates():
    """Rows with missing or unparseable dates are excluded from both splits."""
    orders = pd.DataFrame(
        {
            "ID": ["0x01", "0x02", "0x03", "0x04"],
            "Order_Date": ["25-03-2022", None, "not-a-date", "27-03-2022"],
        }
    )

    train, test = split_by_date(orders)

    assert list(train["ID"]) == ["0x01"]
    assert list(test["ID"]) == ["0x04"]


# Error cases
def test_split_by_date_duplicate_ids_raises_value_error():
    """Duplicate order IDs (even differing only by whitespace) raise ValueError."""
    orders = pd.DataFrame(
        {
            "ID": ["0x01", "0x01 ", "0x02"],
            "Order_Date": ["20-03-2022", "21-03-2022", "29-03-2022"],
        }
    )

    with pytest.raises(ValueError, match="unique"):
        split_by_date(orders)


def test_split_by_date_empty_split_raises_value_error():
    """Orders falling entirely on one side of the cutoff raise ValueError."""
    orders = pd.DataFrame(
        {
            "ID": ["0x01", "0x02"],
            "Order_Date": ["20-03-2022", "25-03-2022"],
        }
    )

    with pytest.raises(ValueError, match="both sides"):
        split_by_date(orders)


def test_split_by_date_missing_columns_or_invalid_inputs():
    """Invalid types, missing columns, or bad cutoffs raise TypeError/ValueError."""
    with pytest.raises(TypeError, match="pandas DataFrame"):
        split_by_date({"ID": ["0x01"], "Order_Date": ["20-03-2022"]})

    with pytest.raises(ValueError, match="Missing required columns"):
        split_by_date(pd.DataFrame({"ID": ["0x01"]}))

    with pytest.raises(ValueError, match="Invalid cutoff"):
        split_by_date(_make_orders(), cutoff="not-a-date")
