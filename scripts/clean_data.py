"""Clean the chronological splits and derive features for exploration and modeling."""

import os
from pathlib import Path
import sys

import click
import pandas as pd

import utils

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from src.clean_data import clean_data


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
