"""Unit tests for src.clean_data."""

import pandas as pd
import pytest

from src.clean_data import PROCESSED_COLUMNS, REQUIRED_COLUMNS, clean_data


def _make_row(**overrides) -> dict:
    """Build a valid raw split delivery record with optional field overrides."""
    row = {
        "ID": "0x1001 ",
        "Delivery_person_Age": "28",
        "Delivery_person_Ratings": "4.7",
        "Vehicle_condition": 2,
        "Type_of_vehicle": "motorcycle ",
        "multiple_deliveries": "1",
        "Weatherconditions": "conditions Sunny",
        "Road_traffic_density": "Medium ",
        "Type_of_order": "Meal ",
        "Festival": "No ",
        "City": "Metropolitian ",
        "Order_Date": "2022-03-15",
        "Time_Orderd": "18:30:00",
        "Restaurant_latitude": 12.9716,
        "Restaurant_longitude": 77.5946,
        "Delivery_location_latitude": 13.0016,
        "Delivery_location_longitude": 77.6246,
        "Time_taken(min)": "(min) 24",
    }
    row.update(overrides)
    return row


# Normal cases
def test_clean_data_standardizes_columns_and_derives_features():
    """Standardize valid rows and derive date, hour, distance, and target columns."""
    raw = pd.DataFrame([_make_row()])
    original = raw.copy(deep=True)

    cleaned = clean_data(raw)

    assert list(cleaned.columns) == PROCESSED_COLUMNS
    assert len(cleaned) == 1
    assert cleaned.loc[0, "ID"] == "0x1001"
    assert cleaned.loc[0, "Weatherconditions"] == "Sunny"
    assert cleaned.loc[0, "Type_of_vehicle"] == "motorcycle"
    assert cleaned.loc[0, "Age"] == 28
    assert cleaned.loc[0, "Rating"] == pytest.approx(4.7)
    assert cleaned.loc[0, "dow"] == 1  # 2022-03-15 is a Tuesday
    assert cleaned.loc[0, "order_hour"] == 18
    assert cleaned.loc[0, "dist_km"] == pytest.approx(4.65766, rel=1e-5)
    assert cleaned.loc[0, "target"] == 24
    # Input DataFrame must not be mutated in place
    pd.testing.assert_frame_equal(raw, original)


def test_clean_data_fixes_negative_coords_and_masks_out_of_scale_ratings():
    """Negative coordinates use absolute values and ratings outside 1-5 become NaN."""
    raw = pd.DataFrame(
        [
            _make_row(
                ID="0x2001",
                Delivery_person_Ratings="6.0",
                Restaurant_latitude=-12.9716,
                Restaurant_longitude=-77.5946,
                Delivery_location_latitude=-13.0016,
                Delivery_location_longitude=-77.6246,
            )
        ]
    )

    cleaned = clean_data(raw)

    assert len(cleaned) == 1
    assert pd.isna(cleaned.loc[0, "Rating"])
    assert cleaned.loc[0, "dist_km"] == pytest.approx(4.65766, rel=1e-5)


# Edge cases
def test_clean_data_handles_placeholders_duplicates_and_invalid_rows():
    """Mask placeholder coords and drop duplicates, bad dates, and target <= 0."""
    valid_row = _make_row(
        ID="0x3001", Restaurant_latitude=0.0, Restaurant_longitude=0.0
    )
    duplicate_row = _make_row(
        ID="0x3001", Restaurant_latitude=0.0, Restaurant_longitude=0.0
    )
    bad_date_row = _make_row(ID="0x3002", Order_Date="not-a-date")
    zero_target_row = _make_row(ID="0x3003", **{"Time_taken(min)": "(min) 0"})
    nan_string_row = _make_row(ID="0x3004", City="NaN")

    raw = pd.DataFrame(
        [valid_row, duplicate_row, bad_date_row, zero_target_row, nan_string_row]
    )

    cleaned = clean_data(raw)

    assert list(cleaned["ID"]) == ["0x3001", "0x3004"]
    assert list(cleaned.index) == [0, 1]
    assert pd.isna(cleaned.loc[0, "dist_km"])
    assert pd.isna(cleaned.loc[1, "City"])


def test_clean_data_empty_dataframe_preserves_schema():
    """An empty DataFrame with required columns returns an empty cleaned DataFrame."""
    empty = pd.DataFrame(columns=list(REQUIRED_COLUMNS))
    cleaned = clean_data(empty)
    assert cleaned.empty
    assert list(cleaned.columns) == PROCESSED_COLUMNS


# Error cases
def test_clean_data_non_dataframe_raises_type_error():
    """Passing a non-DataFrame raises TypeError."""
    with pytest.raises(TypeError, match="pandas DataFrame"):
        clean_data([_make_row()])


def test_clean_data_missing_required_columns_raises_value_error():
    """Missing required columns raises ValueError listing the missing names."""
    incomplete = pd.DataFrame([_make_row()]).drop(
        columns=["Weatherconditions", "Time_taken(min)"]
    )
    with pytest.raises(ValueError, match="Missing required columns"):
        clean_data(incomplete)
