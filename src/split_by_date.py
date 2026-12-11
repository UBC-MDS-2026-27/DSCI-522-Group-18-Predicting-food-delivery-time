"""Split labeled food delivery orders chronologically into train and test sets."""

import pandas as pd

DEFAULT_TEST_START = "2022-03-27"
REQUIRED_COLUMNS = ("ID", "Order_Date")


def split_by_date(
    orders: pd.DataFrame,
    cutoff: str | pd.Timestamp = DEFAULT_TEST_START,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split labeled delivery orders chronologically around a cutoff date.

    Orders strictly before ``cutoff`` are placed in the training set and orders
    on or after ``cutoff`` are placed in the test set. Rows with missing or
    unparseable dates are excluded from both splits.

    Args:
        orders: Labeled delivery DataFrame containing ``ID`` and ``Order_Date``
            columns, where dates follow ``DD-MM-YYYY``.
        cutoff: First date included in the test split (ISO string or Timestamp).
            Defaults to ``"2022-03-27"``.

    Returns:
        A ``(train, test)`` tuple of DataFrames with whitespace stripped from
        column names and ``ID`` values, and ``Order_Date`` parsed as timestamps.

    Raises:
        TypeError: ``orders`` is not a pandas DataFrame.
        ValueError: Required columns are missing, ``cutoff`` is not a valid
            date, order IDs are missing or duplicated, or either resulting
            split is empty.
    """
    if not isinstance(orders, pd.DataFrame):
        raise TypeError("orders must be a pandas DataFrame.")

    df = orders.copy()
    df.columns = df.columns.str.strip()

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(missing_cols)}.")

    try:
        test_start = pd.Timestamp(cutoff)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid cutoff date: {cutoff!r}.") from exc
    if pd.isna(test_start):
        raise ValueError(f"Invalid cutoff date: {cutoff!r}.")

    if df["ID"].isna().any():
        raise ValueError("Order IDs must not contain missing values before splitting.")
    df["ID"] = df["ID"].astype(str).str.strip()
    if not df["ID"].is_unique:
        raise ValueError("Order IDs must be unique before splitting.")

    df["Order_Date"] = pd.to_datetime(
        df["Order_Date"].astype("string").str.strip(),
        format="%d-%m-%Y",
        errors="coerce",
    )

    train = df.loc[df["Order_Date"] < test_start].copy()
    test = df.loc[df["Order_Date"] >= test_start].copy()
    if train.empty or test.empty:
        raise ValueError("The input must contain orders on both sides of the split.")

    return train, test
