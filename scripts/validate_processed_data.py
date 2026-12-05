"""Validate the processed (cleaned and split) food delivery data.

This script reads the processed training and test sets and checks them
against the data validation checklist for DSCI 522:

 1. Correct data file format
 2. Correct column names
 3. No empty observations
 4. Missingness not beyond the expected threshold
 5. Correct data types in each column
 6. No duplicate observations
 7. No outlier or anomalous values
 8. Correct category levels (no string mismatches or single values)
 9. Target/response variable follows the expected distribution
10. No anomalous correlations between the target and the features
11. No anomalous correlations between the features

Checks 1-8 run on both the training and the test set. Checks 9-11 run on
the training set only, so the test set does not influence any decision.

Checks 1-9 stop the script with an error if they fail. Checks 10-11 only
raise a warning, because a strong correlation is worth a closer look but
is not necessarily a data error.

Usage (inside the Docker container):
    docker compose run --rm analysis-env uv run python \
        scripts/validate_processed_data.py \
        --train-data data/processed/train.csv \
        --test-data data/processed/test.csv
"""

import click
import numpy as np
import pandas as pd
import pandera.pandas as pa

# Expected values ------------------------------------------------------------

MAX_MISSING = 0.10  # at most 10% missing values per column
CORR_THRESHOLD = 0.9  # absolute correlation above this is flagged

NUMERIC_FEATURES = [
    "Age",
    "Rating",
    "Vehicle_condition",
    "multiple_deliveries",
    "dow",
    "order_hour",
    "dist_km",
]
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


def text_column(levels, nullable=True):
    """A text column with a fixed set of allowed category levels."""
    return pa.Column(
        nullable=nullable,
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


# Schema for checks 2-8 -------------------------------------------------------

processed_schema = pa.DataFrameSchema(
    {
        "ID": pa.Column(nullable=False, unique=True, checks=[is_text()]),
        "Age": numeric_column(float, 15, 60),
        "Rating": numeric_column(float, 1, 5),
        "Vehicle_condition": numeric_column(int, 0, 3, nullable=False),
        "Type_of_vehicle": text_column(
            CATEGORY_LEVELS["Type_of_vehicle"], nullable=False
        ),
        "multiple_deliveries": numeric_column(float, 0, 3),
        "Weatherconditions": text_column(CATEGORY_LEVELS["Weatherconditions"]),
        "Road_traffic_density": text_column(CATEGORY_LEVELS["Road_traffic_density"]),
        "Type_of_order": text_column(CATEGORY_LEVELS["Type_of_order"], nullable=False),
        "Festival": text_column(CATEGORY_LEVELS["Festival"]),
        "City": text_column(CATEGORY_LEVELS["City"]),
        "date": pa.Column(nullable=False, checks=[is_text()]),
        "dow": numeric_column(int, 0, 6, nullable=False),
        "order_hour": numeric_column(float, 0, 23),
        "dist_km": numeric_column(float, 0, 30),
        TARGET: numeric_column(int, 5, 90, nullable=False),
    },
    checks=[
        # Check 3: no rows where every value is missing
        pa.Check(
            lambda df: ~df.isna().all(axis=1),
            error="row is completely empty",
        ),
        # Check 6: no duplicate rows
        pa.Check(
            lambda df: ~df.duplicated(),
            error="row is a duplicate of another row",
        ),
    ],
    strict=True,  # check 2: no unexpected extra columns
    ordered=False,
)


# Schema for checks 9-11 (training data only) ---------------------------------


def target_distribution_ok(df):
    """Check 9: delivery times have a plausible centre and spread (minutes)."""
    target = df[TARGET]
    return 15 <= target.mean() <= 40 and 3 <= target.std() <= 20


def target_feature_corr_ok(df):
    """Check 10: no feature is almost perfectly correlated with the target."""
    corr = df[NUMERIC_FEATURES].corrwith(df[TARGET]).abs()
    return bool((corr < CORR_THRESHOLD).all())


def feature_feature_corr_ok(df):
    """Check 11: no two features are almost perfectly correlated."""
    corr = df[NUMERIC_FEATURES].corr().abs().to_numpy()
    # keep each pair once (upper triangle), skipping each feature with itself
    pairs = corr[np.triu_indices_from(corr, k=1)]
    return bool((pairs < CORR_THRESHOLD).all())


training_only_schema = pa.DataFrameSchema(
    checks=[
        pa.Check(
            target_distribution_ok,
            error="target (delivery time) does not follow the expected distribution",
        ),
        pa.Check(
            target_feature_corr_ok,
            raise_warning=True,
            error=f"a feature has |correlation| >= {CORR_THRESHOLD} with the target",
        ),
        pa.Check(
            feature_feature_corr_ok,
            raise_warning=True,
            error=f"two features have |correlation| >= {CORR_THRESHOLD}",
        ),
    ]
)


# Helpers ---------------------------------------------------------------------


def read_csv_checked(path):
    """Check 1: the file is a .csv and can be read without errors."""
    if not str(path).endswith(".csv"):
        raise click.BadParameter(f"{path} is not a .csv file")
    try:
        return pd.read_csv(path)
    except Exception as error:
        raise click.ClickException(f"Could not read {path} as a CSV file: {error}")


def validate_or_stop(schema, df, name):
    """Run a schema and stop with a short, readable summary if it fails."""
    try:
        schema.validate(df, lazy=True)
    except pa.errors.SchemaErrors as errors:
        summary = errors.failure_cases[["column", "check", "failure_case"]]
        click.echo(f"Data validation FAILED for the {name}:", err=True)
        click.echo(summary.drop_duplicates().head(20).to_string(), err=True)
        raise SystemExit(1)


# Command line interface ------------------------------------------------------


@click.command()
@click.option(
    "--train-data",
    type=click.Path(exists=True),
    required=True,
    help="Path to the processed training data (CSV), e.g. data/processed/train.csv",
)
@click.option(
    "--test-data",
    type=click.Path(exists=True),
    required=True,
    help="Path to the processed test data (CSV), e.g. data/processed/test.csv",
)
def main(train_data, test_data):
    """Validate the processed training and test data."""
    train = read_csv_checked(train_data)
    test = read_csv_checked(test_data)
    click.echo("Check 1 passed: both files are readable CSV files.")

    # lazy=True reports every failed check at once instead of the first one
    validate_or_stop(processed_schema, train, "training data")
    validate_or_stop(processed_schema, test, "test data")
    click.echo("Checks 2-8 passed for the training and test data.")

    validate_or_stop(training_only_schema, train, "training data")
    click.echo("Checks 9-11 completed on the training data.")

    click.echo("All data validation checks passed.")


if __name__ == "__main__":
    main()
