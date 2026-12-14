"""Pairwise correlations for checking feature leakage and redundancy."""

import pandas as pd


def correlation_pairs(
    data: pd.DataFrame, features: list[str], target: str
) -> pd.DataFrame:
    """Calculate the absolute correlation of each feature pair and with the target.

    Gives one row for each feature with the target, then one row for each
    pair of different features, so both correlation checks can use one table.

    Args:
        data: DataFrame containing the feature columns and the target column.
        features: Names of the numeric feature columns.
        target: Name of the numeric target column.

    Returns:
        DataFrame with ``var1``, ``var2`` and ``abs_corr`` columns. The
        feature-target rows come first, with ``var2`` equal to the target.

    Raises:
        TypeError: If data is not a DataFrame.
        ValueError: If a feature or the target column is missing.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame")

    missing_cols = set(features + [target]) - set(data.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns: {sorted(missing_cols)}")

    with_target = data[features].corrwith(data[target]).abs()
    pairs = data[features].corr().abs().stack()
    pairs = pairs[pairs.index.get_level_values(0) < pairs.index.get_level_values(1)]

    return pd.concat(
        [
            pd.DataFrame(
                {"var1": with_target.index, "var2": target, "abs_corr": with_target}
            ),
            pd.DataFrame(
                {
                    "var1": pairs.index.get_level_values(0),
                    "var2": pairs.index.get_level_values(1),
                    "abs_corr": pairs.values,
                }
            ),
        ],
        ignore_index=True,
    )
