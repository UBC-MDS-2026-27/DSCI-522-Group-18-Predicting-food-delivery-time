"""Compute great-circle distances between latitude/longitude pairs."""

import numpy as np
import pandas as pd

EARTH_RADIUS_KM = 6371.0


def _validate_coordinate(
    value: float | np.ndarray | pd.Series,
    name: str,
    low: float,
    high: float,
) -> None:
    """Validate that a coordinate input is numeric and within valid degree bounds."""
    if isinstance(value, bool):
        raise TypeError(f"{name} must be numeric, not bool.")

    if isinstance(value, (pd.Series, np.ndarray)):
        arr = np.asarray(value)
        if arr.dtype == bool or not np.issubdtype(arr.dtype, np.number):
            raise TypeError(f"{name} must contain numeric values.")
        finite_or_nan = np.isfinite(arr) | np.isnan(arr)
        if not np.all(finite_or_nan):
            raise ValueError(f"{name} must not contain infinite values.")
        valid = arr[~np.isnan(arr)]
        if valid.size > 0 and ((valid < low).any() or (valid > high).any()):
            raise ValueError(f"{name} values must be between {low} and {high} degrees.")
        return

    if not isinstance(value, (int, float, np.number)):
        raise TypeError(f"{name} must be a number, numpy.ndarray, or pandas.Series.")

    numeric_value = float(value)
    if np.isinf(numeric_value):
        raise ValueError(f"{name} must not be infinite.")
    if not np.isnan(numeric_value) and not (low <= numeric_value <= high):
        raise ValueError(f"{name} values must be between {low} and {high} degrees.")


def haversine_km(
    lat1: float | np.ndarray | pd.Series,
    lon1: float | np.ndarray | pd.Series,
    lat2: float | np.ndarray | pd.Series,
    lon2: float | np.ndarray | pd.Series,
) -> float | np.ndarray | pd.Series:
    """Return the distance in kilometres between two points on Earth's surface.

    The function accepts a single pair of coordinates or aligned batches of
    coordinates (NumPy arrays or pandas Series). Missing (NaN) coordinates
    produce missing distances.

    Args:
        lat1: Latitude of the starting point in decimal degrees (-90 to 90).
        lon1: Longitude of the starting point in decimal degrees (-180 to 180).
        lat2: Latitude of the destination in decimal degrees (-90 to 90).
        lon2: Longitude of the destination in decimal degrees (-180 to 180).

    Returns:
        Great-circle distance in kilometres as a float for scalar inputs or
        a matching NumPy array / pandas Series for batch inputs.

    Raises:
        TypeError: Any coordinate input is non-numeric or boolean.
        ValueError: Any coordinate falls outside [-90, 90] for latitude or
            [-180, 180] for longitude, is infinite, or has incompatible shapes.
    """
    _validate_coordinate(lat1, "lat1", -90.0, 90.0)
    _validate_coordinate(lon1, "lon1", -180.0, 180.0)
    _validate_coordinate(lat2, "lat2", -90.0, 90.0)
    _validate_coordinate(lon2, "lon2", -180.0, 180.0)

    is_scalar = all(
        not isinstance(val, (np.ndarray, pd.Series)) for val in (lat1, lon1, lat2, lon2)
    )

    lat1_rad, lon1_rad, lat2_rad, lon2_rad = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (
        np.sin((lat2_rad - lat1_rad) / 2) ** 2
        + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin((lon2_rad - lon1_rad) / 2) ** 2
    )
    a = np.clip(a, 0.0, 1.0)
    distance = EARTH_RADIUS_KM * 2 * np.arcsin(np.sqrt(a))
    return float(distance) if is_scalar else distance
