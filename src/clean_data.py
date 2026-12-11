"""Clean split food delivery datasets and derive analysis features."""

import pandas as pd

from src.haversine_km import haversine_km

REQUIRED_COLUMNS = (
    "ID",
    "Delivery_person_Age",
    "Delivery_person_Ratings",
    "Vehicle_condition",
    "Type_of_vehicle",
    "multiple_deliveries",
    "Weatherconditions",
    "Road_traffic_density",
    "Type_of_order",
    "Festival",
    "City",
    "Order_Date",
    "Time_Orderd",
    "Restaurant_latitude",
    "Restaurant_longitude",
    "Delivery_location_latitude",
    "Delivery_location_longitude",
    "Time_taken(min)",
)

PROCESSED_COLUMNS = [
    "ID",
    "Age",
    "Rating",
    "Vehicle_condition",
    "Type_of_vehicle",
    "multiple_deliveries",
    "Weatherconditions",
    "Road_traffic_density",
    "Type_of_order",
    "Festival",
    "City",
    "date",
    "dow",
    "order_hour",
    "dist_km",
    "target",
]


def clean_data(data: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy of a split delivery dataset.

    Standardizes text and numeric fields, derives order hour, day of week,
    and straight-line delivery distance, treats placeholder coordinates
    (< 1 degree in magnitude) and ratings outside 1–5 as missing, and drops
    duplicate rows and orders without a valid date or positive delivery time.

    Args:
        data: Delivery records from the chronological split containing all
            required source columns.

    Returns:
        A new DataFrame with the standardized analysis columns and a fresh
        integer index.

    Raises:
        TypeError: ``data`` is not a pandas DataFrame.
        ValueError: One or more required source columns are missing.
    """
    if not isinstance(data, pd.DataFrame):
        raise TypeError("data must be a pandas DataFrame.")

    df = data.copy()
    df.columns = df.columns.str.strip()

    missing_cols = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {', '.join(missing_cols)}.")

    for col in df.select_dtypes(exclude="number").columns:
        df[col] = (
            df[col].astype("string").str.strip().replace({"NaN": pd.NA, "nan": pd.NA})
        )

    df["Weatherconditions"] = df["Weatherconditions"].str.removeprefix("conditions ")
    df["target"] = pd.to_numeric(
        df["Time_taken(min)"].astype("string").str.removeprefix("(min) "),
        errors="coerce",
    )
    df["Age"] = pd.to_numeric(df["Delivery_person_Age"])
    df["Rating"] = pd.to_numeric(df["Delivery_person_Ratings"])
    df["Rating"] = df["Rating"].where(df["Rating"].between(1, 5))
    df["multiple_deliveries"] = pd.to_numeric(df["multiple_deliveries"])
    df["Vehicle_condition"] = pd.to_numeric(df["Vehicle_condition"])

    df["date"] = pd.to_datetime(df["Order_Date"], format="%Y-%m-%d", errors="coerce")
    df["dow"] = df["date"].dt.day_of_week
    df["order_hour"] = pd.to_datetime(
        df["Time_Orderd"], format="%H:%M:%S", errors="coerce"
    ).dt.hour

    coord_cols = [
        "Restaurant_latitude",
        "Restaurant_longitude",
        "Delivery_location_latitude",
        "Delivery_location_longitude",
    ]
    coords = df[coord_cols].apply(pd.to_numeric, errors="coerce").astype(float).abs()
    coords = coords.where((coords >= 1).all(axis=1), axis=0)
    df["dist_km"] = haversine_km(*(coords[col] for col in coord_cols)).round(6)

    return (
        df[PROCESSED_COLUMNS]
        .drop_duplicates()
        .dropna(subset=["date", "target"])
        .loc[lambda orders: orders["target"] > 0]
        .reset_index(drop=True)
    )
