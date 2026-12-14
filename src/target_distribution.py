"""Check that delivery times have a sensible distribution."""

import pandas as pd


def target_distribution_ok(target, mean_range=(15, 40), std_range=(3, 20)):
    """Check if the mean and spread of delivery times look sensible.

    Args:
        target: A pandas Series of delivery times (minutes).
        mean_range: Allowed (lowest, highest) mean.
        std_range: Allowed (lowest, highest) standard deviation.

    Returns:
        True if both the mean and standard deviation are inside their ranges,
        otherwise False. Missing values are ignored.

    Raises:
        TypeError: If target is not a numeric pandas Series.
        ValueError: If target has no values.
    """
    if not isinstance(target, pd.Series) or not pd.api.types.is_numeric_dtype(target):
        raise TypeError("target must be a numeric pandas Series")

    values = target.dropna()
    if values.empty:
        raise ValueError("target has no values")

    mean_ok = mean_range[0] <= values.mean() <= mean_range[1]
    std_ok = std_range[0] <= values.std() <= std_range[1]
    return bool(mean_ok and std_ok)
