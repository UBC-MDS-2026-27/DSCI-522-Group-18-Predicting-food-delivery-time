"""Unit tests for src.haversine_km."""

import math

import numpy as np
import pandas as pd
import pytest

from src.haversine_km import EARTH_RADIUS_KM, haversine_km


# Normal cases
def test_haversine_km_scalar_known_distance():
    """One degree of latitude along a meridian equals pi * R / 180 km."""
    expected = math.radians(1.0) * EARTH_RADIUS_KM
    result = haversine_km(12.0, 77.0, 13.0, 77.0)
    assert isinstance(result, float)
    assert result == pytest.approx(expected, rel=1e-6)


def test_haversine_km_series_batch_input():
    """Pandas Series inputs return elementwise distances as a Series."""
    lat1 = pd.Series([12.9716, 28.6139])
    lon1 = pd.Series([77.5946, 77.2090])
    lat2 = pd.Series([13.0016, 28.6439])
    lon2 = pd.Series([77.6246, 77.2390])

    result = haversine_km(lat1, lon1, lat2, lon2)
    assert isinstance(result, pd.Series)
    assert len(result) == 2
    assert (result > 4.0).all() and (result < 5.0).all()
    assert result.iloc[0] == pytest.approx(
        haversine_km(12.9716, 77.5946, 13.0016, 77.6246)
    )


# Edge cases
def test_haversine_km_identical_points_returns_zero():
    """Identical start and destination coordinates produce a distance of 0 km."""
    assert haversine_km(19.076, 72.8777, 19.076, 72.8777) == pytest.approx(0.0)


def test_haversine_km_missing_coordinates_propagate_nan():
    """NaN coordinates return NaN rather than raising an error."""
    lat1 = pd.Series([12.0, np.nan])
    lon1 = pd.Series([77.0, 77.0])
    lat2 = pd.Series([12.0, 13.0])
    lon2 = pd.Series([77.0, 77.0])

    result = haversine_km(lat1, lon1, lat2, lon2)
    assert result.iloc[0] == pytest.approx(0.0)
    assert pd.isna(result.iloc[1])


def test_haversine_km_antipodal_points():
    """Antipodal points return half the Earth's circumference without NaN."""
    expected = math.pi * EARTH_RADIUS_KM
    assert haversine_km(0.0, 0.0, 0.0, 180.0) == pytest.approx(expected, rel=1e-6)


# Error cases
@pytest.mark.parametrize(
    "args",
    [
        (91.0, 77.0, 12.0, 77.0),
        (-95.0, 77.0, 12.0, 77.0),
        (12.0, 181.0, 12.0, 77.0),
        (12.0, 77.0, 12.0, -185.0),
        (float("inf"), 77.0, 12.0, 77.0),
    ],
)
def test_haversine_km_out_of_range_raises_value_error(args):
    """Out-of-bounds or infinite coordinates raise ValueError."""
    with pytest.raises(ValueError):
        haversine_km(*args)


@pytest.mark.parametrize(
    "args",
    [
        ("12.0", 77.0, 13.0, 77.0),
        (True, 77.0, 13.0, 77.0),
        (pd.Series(["12.0"]), pd.Series([77.0]), pd.Series([13.0]), pd.Series([77.0])),
    ],
)
def test_haversine_km_non_numeric_raises_type_error(args):
    """Non-numeric or boolean inputs raise TypeError."""
    with pytest.raises(TypeError):
        haversine_km(*args)
