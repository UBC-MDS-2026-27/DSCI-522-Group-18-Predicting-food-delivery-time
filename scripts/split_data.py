"""Split the labeled food delivery CSV chronologically into train and test data."""

import os
from pathlib import Path
import sys

import click
import pandas as pd

import utils

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from src.split_by_date import split_by_date


@click.command()
@click.option(
    "--input",
    "input_path",
    type=click.Path(path_type=Path, exists=True, dir_okay=False),
    default=utils.VALIDATED_TRAIN,
    show_default=True,
    help="Validated labeled CSV from validate_data.py.",
)
@click.option(
    "--train-output",
    type=click.Path(path_type=Path, dir_okay=False),
    default=utils.TRAIN_SPLIT,
    show_default=True,
    help="Output CSV for orders before March 27, 2022.",
)
@click.option(
    "--test-output",
    type=click.Path(path_type=Path, dir_okay=False),
    default=utils.TEST_SPLIT,
    show_default=True,
    help="Output CSV for orders from March 27, 2022 onward.",
)
def main(input_path: Path, train_output: Path, test_output: Path) -> None:
    """Split labeled orders by date and save the training and test CSVs.

    Orders before March 27, 2022 go into training. Orders from that date
    onward go into testing. Skip orders with missing or invalid dates.

    Args:
        input_path: Labeled CSV with ID and Order_Date columns. Dates use DD-MM-YYYY.
        train_output: Where to save orders before March 27, 2022.
        test_output: Where to save orders from March 27, 2022 onward.

    Returns:
        None.

    Raises:
        click.UsageError: Two or more paths overlap.
        click.ClickException: Order IDs repeat or a split is empty.
    """
    utils.require_distinct_paths(input_path, train_output, test_output)

    orders = pd.read_csv(input_path)
    try:
        train, test = split_by_date(orders)
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc

    missing_dates = len(orders) - len(train) - len(test)
    if missing_dates:
        click.echo(f"Skipping {missing_dates:,} orders without a valid date.", err=True)

    for split, output_path in ((train, train_output), (test, test_output)):
        output_path.parent.mkdir(parents=True, exist_ok=True)
        split.to_csv(output_path, index=False)
        click.echo(f"{output_path}: {len(split):,} orders")


if __name__ == "__main__":
    main()
