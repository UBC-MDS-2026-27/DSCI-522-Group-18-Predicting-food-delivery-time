"""Validate the cleaned food delivery data produced by clean_data.py.

This script reads the cleaned data and checks the following items from the
DSCI 522 data validation checklist:

 4. Missingness not beyond the expected threshold
 5. Correct data types in each column
 7. No outlier or anomalous values
 8. Correct category levels (no string mismatches or single values)
 9. Target/response variable follows the expected distribution

The other checklist items are handled elsewhere: checks 1, 2, 3 and 6 run on
the raw data, and checks 10 and 11 (correlations) run on the training data.

If any check fails, the script stops with an error and prints a summary of
the failed checks.

A short summary of the results (one row per check) is saved as a CSV.

Usage (inside the Docker container):
    docker compose run --rm analysis-env uv run python \
        scripts/validate_processed_data.py \
        --data data/processed/delivery_train_clean.csv \
        --output results/processed_validation_train.csv
"""

from pathlib import Path

import click
import pandas as pd
import pandera.pandas as pa

import utils

# Expected values ------------------------------------------------------------

MAX_MISSING = 0.10  # at most 10% missing values per column
TARGET = "target"

CATEGORY_LEVELS = {
    "Type_of_vehicle": ["bicycle", "electric_scooter", "motorcycle", "scooter"],
    "Weatherconditions": ["Cloudy", "Fog", "Sandstorms", "Stormy", "Sunny", "Windy"],
    "Road_traffic_density": ["High", "Jam", "Low", "Medium"],
    "Type_of_order": ["Buffet", "Drinks", "Meal", "Snack"],
    "Festival": ["No", "Yes"],
    "City": ["Metropolitian", "Semi-Urban", "Urban"],
}


# Reusable checks -------------------------------------------------------------


def missing_below_threshold():
    """Check 4: the share of missing values is at most MAX_MISSING."""
    return pa.Check(
        lambda s: s.isna().mean() <= MAX_MISSING,
        element_wise=False,
        ignore_na=False,  # otherwise pandera drops missing values first
        error=f"more than {MAX_MISSING:.0%} of values are missing",
    )


def is_text():
    """Check 5 for text columns: the column holds strings."""
    return pa.Check(
        lambda s: pd.api.types.is_string_dtype(s),
        element_wise=False,
        error="column is not a text (string) column",
    )


def has_more_than_one_level():
    """Check 8: the column does not contain only a single value."""
    return pa.Check(
        lambda s: s.nunique() > 1,
        element_wise=False,
        error="column contains only a single value",
    )


def text_column(levels):
    """A text column with a fixed set of allowed category levels."""
    return pa.Column(
        nullable=True,
        checks=[
            is_text(),
            missing_below_threshold(),
            pa.Check.isin(levels),
            has_more_than_one_level(),
        ],
    )


def numeric_column(dtype, low, high, nullable=True):
    """A numeric column whose values must lie between low and high."""
    return pa.Column(
        dtype,
        nullable=nullable,
        checks=[
            missing_below_threshold(),
            pa.Check.in_range(low, high),
        ],
    )


def target_distribution_ok(target):
    """Check 9: delivery times have a plausible centre and spread (minutes)."""
    return 15 <= target.mean() <= 40 and 3 <= target.std() <= 20


# Schema ------------------------------------------------------------------------

cleaned_schema = pa.DataFrameSchema(
    {
        "ID": pa.Column(nullable=True, checks=[is_text()]),
        "Age": numeric_column(float, 15, 60),
        "Rating": numeric_column(float, 1, 5),
        "Vehicle_condition": numeric_column(int, 0, 3),
        "Type_of_vehicle": text_column(CATEGORY_LEVELS["Type_of_vehicle"]),
        "multiple_deliveries": numeric_column(float, 0, 3),
        "Weatherconditions": text_column(CATEGORY_LEVELS["Weatherconditions"]),
        "Road_traffic_density": text_column(CATEGORY_LEVELS["Road_traffic_density"]),
        "Type_of_order": text_column(CATEGORY_LEVELS["Type_of_order"]),
        "Festival": text_column(CATEGORY_LEVELS["Festival"]),
        "City": text_column(CATEGORY_LEVELS["City"]),
        "date": pa.Column(nullable=True, checks=[is_text()]),
        "dow": numeric_column(int, 0, 6),
        "order_hour": numeric_column(float, 0, 23),
        "dist_km": numeric_column(float, 0, 30),
        TARGET: pa.Column(
            int,
            nullable=False,
            checks=[
                pa.Check.in_range(5, 90),
                pa.Check(
                    target_distribution_ok,
                    element_wise=False,
                    error="target (delivery time) does not follow the expected "
                    "distribution",
                ),
            ],
        ),
    },
    strict=False,  # column names are checked on the raw data instead
)


# Command line interface ------------------------------------------------------

CHECKS = {
    4: "Missingness not beyond expected threshold",
    5: "Correct data types in each column",
    7: "No outlier or anomalous values",
    8: "Correct category levels",
    9: "Target follows expected distribution",
}


@click.command()
@click.option(
    "--data",
    type=click.Path(path_type=Path, exists=True, dir_okay=False),
    default=utils.TRAIN_CLEAN,
    show_default=True,
    help="Cleaned data CSV written by clean_data.py.",
)
@click.option(
    "--output",
    type=click.Path(path_type=Path, dir_okay=False),
    default=utils.RESULTS_DIR / "processed_validation_train.csv",
    show_default=True,
    help="Where to save the validation summary CSV.",
)
def main(data: Path, output: Path) -> None:
    """Validate the cleaned data (checks 4, 5, 7, 8 and 9)."""
    df = pd.read_csv(data)
    output.parent.mkdir(parents=True, exist_ok=True)

    try:
        # lazy=True reports every failed check at once instead of the first one
        cleaned_schema.validate(df, lazy=True)
    except pa.errors.SchemaErrors as errors:
        failures = errors.failure_cases[["column", "check", "failure_case"]]
        failures = failures.drop_duplicates()
        failures.to_csv(output, index=False)
        click.echo(f"Data validation FAILED for {data}:", err=True)
        click.echo(failures.head(20).to_string(), err=True)
        click.echo(f"Failed checks saved to {output}", err=True)
        raise SystemExit(1)

    summary = pd.DataFrame(
        {
            "check": list(CHECKS),
            "description": list(CHECKS.values()),
            "status": "passed",
        }
    )
    summary.insert(0, "data_file", str(data))
    summary.to_csv(output, index=False)
    click.echo(f"Checks 4, 5, 7, 8 and 9 passed for {data}.")
    click.echo(f"Summary saved to {output}")


if __name__ == "__main__":
    main()
