"""Tests for target_distribution_ok."""

import pandas as pd
import pytest

from src.target_distribution import target_distribution_ok


# Normal case 1: delivery time within range
def test_sensible_times_pass():
    target = pd.Series([20, 25, 30, 35])
    assert target_distribution_ok(target) is True


# Normal case 2: delivery times that pass range
def test_mean_too_high_fails():
    target = pd.Series([90, 95, 100, 105])
    assert target_distribution_ok(target) is False


# Edge case: missing values are ignored
def test_missing_values_are_ignored():
    target = pd.Series([20, None, 30, None, 25])
    assert target_distribution_ok(target) is True


# Error case: text instead of numbers raises an error
def test_text_raises_type_error():
    target = pd.Series(["fast", "slow"])
    with pytest.raises(TypeError):
        target_distribution_ok(target)
