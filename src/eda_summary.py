"""Reusable summaries for exploratory food-delivery analysis."""

import pandas as pd


def summarize_delivery_times(data: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Calculate median delivery time and nonmissing target count by group.

    Rows with missing group labels are excluded. Missing target values do not
    contribute to the median or count. The original input is not modified.

    Args:
        data: DataFrame containing a numeric ``target`` column and the grouping
            column.
        group_col: Name of the column defining groups.

    Returns:
        DataFrame with ``group_col``, ``median``, and ``count`` columns.

    Raises:
        TypeError: If data is not a DataFrame or target is not numeric.
        ValueError: If target or the grouping column is missing.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")

    missing_cols = {group_col, "target"} - set(data.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns: {sorted(missing_cols)}")

    if not pd.api.types.is_numeric_dtype(data["target"]):
        raise TypeError("target must be numeric")

    return data.groupby(group_col)["target"].agg(["median", "count"]).reset_index()
