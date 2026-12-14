"""Tests for the correlation_pairs function."""

import pandas as pd
import pytest

from src.correlation_pairs import correlation_pairs

# test data: dist rises with delivery_time, rating falls as delivery_time rises
two_features = pd.DataFrame(
    {"dist": [1, 2, 3, 4], "rating": [4, 3, 2, 1], "delivery_time": [10, 20, 30, 40]}
)
two_features_expected = pd.DataFrame(
    {
        "var1": ["dist", "rating", "dist"],
        "var2": ["delivery_time", "delivery_time", "rating"],
        "abs_corr": [1.0, 1.0, 1.0],
    }
)

three_features = pd.DataFrame(
    {
        "age": [25, 30, 35, 40, 45],
        "dist": [2.0, 1.0, 4.0, 3.0, 5.0],
        "hour": [12, 18, 9, 20, 15],
        "delivery_time": [20, 25, 22, 30, 28],
    }
)

one_feature = pd.DataFrame({"dist": [1, 2, 3], "delivery_time": [10, 20, 30]})
one_feature_expected = pd.DataFrame(
    {"var1": ["dist"], "var2": ["delivery_time"], "abs_corr": [1.0]}
)


# tests for normal cases
def test_correlation_pairs_success_negative_becomes_positive():
    result = correlation_pairs(two_features, ["dist", "rating"], "delivery_time")
    assert result.round(6).equals(two_features_expected)


def test_correlation_pairs_success_one_row_per_pair():
    result = correlation_pairs(three_features, ["age", "dist", "hour"], "delivery_time")
    assert list(result.columns) == ["var1", "var2", "abs_corr"]
    assert len(result) == 6
    assert list(result["var2"].head(3)) == [
        "delivery_time",
        "delivery_time",
        "delivery_time",
    ]
    assert result["abs_corr"].between(0, 1).all()


# test for edge case: one feature has nothing to pair with
def test_correlation_pairs_edge():
    result = correlation_pairs(one_feature, ["dist"], "delivery_time")
    assert result.round(6).equals(one_feature_expected)


# tests for error cases
def test_correlation_pairs_errors_not_a_dataframe():
    with pytest.raises(TypeError):
        correlation_pairs("data/raw/train.csv", ["dist"], "delivery_time")


def test_correlation_pairs_errors_missing_column():
    with pytest.raises(ValueError):
        correlation_pairs(one_feature, ["dist", "age"], "delivery_time")
