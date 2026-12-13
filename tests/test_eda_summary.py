"""Unit tests for delivery-time summaries."""

import pandas as pd
import pytest

from src.eda_summary import summarize_delivery_times


def test_traffic_medians_and_counts():
    data = pd.DataFrame(
        {"traffic": ["Low", "Low", "Jam", "Jam"], "target": [20, 30, 40, 50]}
    )
    result = summarize_delivery_times(data, "traffic").set_index("traffic")
    assert result.loc["Low", "median"] == 25
    assert result.loc["Jam", "median"] == 45
    assert result.loc["Low", "count"] == 2


def test_weather_handles_missing_targets():
    data = pd.DataFrame(
        {
            "weather": ["Sunny", "Sunny", "Fog", "Fog"],
            "target": [20.0, None, 30.0, 40.0],
        }
    )
    result = summarize_delivery_times(data, "weather").set_index("weather")
    assert result.loc["Sunny", "median"] == 20
    assert result.loc["Sunny", "count"] == 1
    assert result.loc["Fog", "median"] == 35


def test_empty_input_returns_empty_summary():
    data = pd.DataFrame(
        {"traffic": pd.Series(dtype="str"), "target": pd.Series(dtype="float")}
    )
    result = summarize_delivery_times(data, "traffic")
    assert result.empty
    assert list(result.columns) == ["traffic", "median", "count"]


def test_missing_group_column_raises_error():
    data = pd.DataFrame({"target": [20.0, 30.0]})
    with pytest.raises(ValueError, match="Missing required columns"):
        summarize_delivery_times(data, "traffic")
