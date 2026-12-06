"""Validate the raw food delivery data, then save a validated copy.

Checks the raw Kaggle CSV for the file format, the column names,
empty rows and repeated orders. Stops with an error listing every
failed check. If all checks pass, writes the data to the output file.

Usage:
    uv run python scripts/validate_data.py \
        --input data/raw/train.csv \
        --output data/processed/delivery_train_validated.csv
"""

from pathlib import Path

import click
import pandas as pd
import pandera.pandas as pa

import utils

RAW_COLUMNS = [
    "ID",
    "Delivery_person_ID",
    "Delivery_person_Age",
    "Delivery_person_Ratings",
    "Restaurant_latitude",
    "Restaurant_longitude",
    "Delivery_location_latitude",
    "Delivery_location_longitude",
    "Order_Date",
    "Time_Orderd",
    "Time_Order_picked",
    "Weatherconditions",
    "Road_traffic_density",
    "Vehicle_condition",
    "Type_of_order",
    "Type_of_vehicle",
    "multiple_deliveries",
    "Festival",
    "City",
    "Time_taken(min)",
]

# what we expect the raw data to look like
schema = pa.DataFrameSchema(
    # Check 2: Correct column names
    {col: pa.Column(nullable=True) for col in RAW_COLUMNS},
    strict=True,
    # Check 6: No duplicate observations
    unique=["ID"],
    report_duplicates="exclude_first",
    checks=[
        # Check 3: No empty observations
        pa.Check(
            lambda df: ~df.isna().all(axis="columns"),
            ignore_na=False,
            error="Empty rows found.",
        ),
    ],
)


@click.command()
@click.option(
    "--input",
    "input_path",
    type=click.Path(path_type=Path, exists=True, dir_okay=False),
    default=utils.RAW_TRAIN,
    show_default=True,
    help="Original labeled Kaggle CSV.",
)
@click.option(
    "--output",
    "output_path",
    type=click.Path(path_type=Path, dir_okay=False),
    default=utils.VALIDATED_TRAIN,
    show_default=True,
    help="Output CSV for the validated data.",
)
def main(input_path: Path, output_path: Path) -> None:
    """Validate the raw delivery data and save it if every check passes.

    Args:
        input_path: Original labeled Kaggle CSV.
        output_path: Where to save the validated data.

    Returns:
        None.

    Raises:
        click.UsageError: The input and output paths overlap.
        click.ClickException: The input is not a CSV or fails a check.
    """
    utils.require_distinct_paths(input_path, output_path)

    # Check 1: Correct data file format
    if input_path.suffix != ".csv":
        raise click.ClickException(f"Expected a .csv file, got {input_path}")

    data = pd.read_csv(input_path)

    try:
        validated = schema.validate(data, lazy=True)
    except pa.errors.SchemaErrors as err:
        failures = err.failure_cases[
            ["column", "check", "failure_case", "index"]
        ].drop_duplicates(subset=["check", "index"])
        click.echo(failures.to_string(index=False))
        raise click.ClickException(f"{len(failures)} failed checks in {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    validated.to_csv(output_path, index=False)
    click.echo(f"All checks passed: {len(validated)} rows saved to {output_path}")


if __name__ == "__main__":
    main()
