"""Clean the chronological splits and derive features for exploration and modeling."""

from pathlib import Path

import click
import numpy as np
import pandas as pd

import utils


def haversine_km(
    lat1: float | np.ndarray | pd.Series,
    lon1: float | np.ndarray | pd.Series,
    lat2: float | np.ndarray | pd.Series,
    lon2: float | np.ndarray | pd.Series,
) -> float | np.ndarray | pd.Series:
    """Return the distance in kilometres between two points on Earth's surface.

    The function accepts one pair of points or batches of points.

    Args:
        lat1: Latitude of the starting point in decimal degrees.
        lon1: Longitude of the starting point in decimal degrees.
        lat2: Latitude of the destination in decimal degrees.
        lon2: Longitude of the destination in decimal degrees.

    Returns:
        Distance in kilometres for each pair of points. Missing coordinates give
        missing distances.
    """
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def clean_data(data: pd.DataFrame) -> pd.DataFrame:
    """Return a cleaned copy of a split delivery dataset.

    Standardize text and numbers, then derive the order hour, day of week,
    and delivery distance. Treat placeholder coordinates and ratings outside
    1–5 as missing. Drop duplicates and orders without a valid date or
    positive delivery time.

    Args:
        data: Delivery records from the chronological split, with the source columns.

    Returns:
        A new DataFrame with the analysis columns and a fresh index.
    """
    df = data.copy()
    df.columns = df.columns.str.strip()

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
    coords = df[coord_cols].abs()  # Correct sign errors in this dataset.
    coords = coords.where((coords >= 1).all(axis=1), axis=0)
    df["dist_km"] = haversine_km(*(coords[col] for col in coord_cols)).round(6)

    processed_cols = [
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
    return (
        df[processed_cols]
        .drop_duplicates()
        .dropna(subset=["date", "target"])
        .loc[lambda orders: orders["target"] > 0]
        .reset_index(drop=True)
    )


@click.command()
@click.option(
    "--train-input",
    type=click.Path(path_type=Path, exists=True, dir_okay=False),
    default=utils.TRAIN_SPLIT,
    show_default=True,
    help="Training CSV from split_data.py.",
)
@click.option(
    "--test-input",
    type=click.Path(path_type=Path, exists=True, dir_okay=False),
    default=utils.TEST_SPLIT,
    show_default=True,
    help="Test CSV from split_data.py.",
)
@click.option(
    "--train-output",
    type=click.Path(path_type=Path, dir_okay=False),
    default=utils.TRAIN_CLEAN,
    show_default=True,
    help="Output CSV for the cleaned training orders.",
)
@click.option(
    "--test-output",
    type=click.Path(path_type=Path, dir_okay=False),
    default=utils.TEST_CLEAN,
    show_default=True,
    help="Output CSV for the cleaned test orders.",
)
def main(
    train_input: Path,
    test_input: Path,
    train_output: Path,
    test_output: Path,
) -> None:
    """Clean the training and test splits and save them to separate CSVs.

    Args:
        train_input: CSV containing the training split.
        test_input: CSV containing the test split.
        train_output: Where to save the cleaned training CSV.
        test_output: Where to save the cleaned test CSV.

    Returns:
        None.

    Raises:
        click.UsageError: Two or more paths overlap.
    """
    utils.require_distinct_paths(train_input, test_input, train_output, test_output)

    train = clean_data(pd.read_csv(train_input))
    test = clean_data(pd.read_csv(test_input))
    for cleaned, output_path in ((train, train_output), (test, test_output)):
        output_path.parent.mkdir(parents=True, exist_ok=True)
        cleaned.to_csv(output_path, index=False)
        click.echo(f"{output_path}: {len(cleaned):,} cleaned orders")


if __name__ == "__main__":
    main()
