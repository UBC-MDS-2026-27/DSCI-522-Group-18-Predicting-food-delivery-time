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
    pass