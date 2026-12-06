"""Define shared pipeline paths and guard against reusing input files as outputs."""

from pathlib import Path

import click

RAW_DIR = Path("data/raw")
RAW_TRAIN = RAW_DIR / "train.csv"
PROCESSED_DIR = Path("data/processed")
VALIDATED_TRAIN = PROCESSED_DIR / "delivery_train_validated.csv"
TRAIN_SPLIT = PROCESSED_DIR / "delivery_train_split.csv"
TEST_SPLIT = PROCESSED_DIR / "delivery_test_split.csv"
TRAIN_CLEAN = PROCESSED_DIR / "delivery_train_clean.csv"
TEST_CLEAN = PROCESSED_DIR / "delivery_test_clean.csv"
RESULTS_DIR = Path("results")


def require_distinct_paths(*paths: Path) -> None:
    """Raise a Click usage error if any paths resolve to the same location.

    Args:
        *paths: Input and output paths to compare.

    Returns:
        None.

    Raises:
        click.UsageError: Two or more paths resolve to the same location.
    """
    if len({path.resolve() for path in paths}) != len(paths):
        raise click.UsageError("Use a different path for each input and output.")
