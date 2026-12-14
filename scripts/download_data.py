"""Download the pinned Kaggle food delivery dataset and copy its raw CSVs."""

import os
from pathlib import Path
import sys

import click

import utils

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from src.download_dataset import download_dataset


@click.command()
@click.option(
    "--dataset",
    default="gauravmalik26/food-delivery-dataset/versions/1",
    show_default=True,
    help="Kaggle dataset handle, optionally including a version.",
)
@click.option(
    "--output-dir",
    type=click.Path(path_type=Path, file_okay=False),
    default=utils.RAW_DIR,
    show_default=True,
    help="Directory for the original train.csv and test.csv files.",
)
def main(dataset: str, output_dir: Path) -> None:
    """Download the requested Kaggle dataset and save its train.csv and test.csv.

    Args:
        dataset: Kaggle dataset handle, optionally with a version.
        output_dir: Directory for the original train.csv and test.csv files.

    Returns:
        None.
    """
    for destination in download_dataset(dataset, output_dir):
        click.echo(f"Raw data: {destination}")


if __name__ == "__main__":
    main()
