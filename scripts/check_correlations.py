"""Check the cleaned training data for strong correlations.

Runs on the training data only. Stops if a feature is too strongly
correlated with the target, and warns about pairs of features that
are too strongly correlated with each other.

Usage:
    uv run python scripts/check_correlations.py \
        --train data/processed/delivery_train_clean.csv \
        --threshold 0.9
"""

from pathlib import Path

import click
import pandas as pd

import utils

FEATURES = [
    "Age",
    "Rating",
    "Vehicle_condition",
    "multiple_deliveries",
    "dow",
    "order_hour",
    "dist_km",
]


@click.command()
@click.option(
    "--train",
    "train_path",
    type=click.Path(path_type=Path, exists=True, dir_okay=False),
    default=utils.TRAIN_CLEAN,
    show_default=True,
    help="Cleaned training CSV from clean_data.py.",
)
@click.option(
    "--threshold",
    type=float,
    default=0.9,
    show_default=True,
    help="Absolute correlation above which a check fails.",
)
def main(train_path: Path, threshold: float) -> None:
    """Check feature-target and feature-feature correlations.

    Args:
        train_path: Cleaned training CSV from clean_data.py.
        threshold: Absolute correlation above which a check fails.

    Returns:
        None.

    Raises:
        click.ClickException: A feature is too strongly correlated with the target.
    """
    train = pd.read_csv(train_path)
    features = train[FEATURES]
    target = train["target"]

    # Check 10: No anomalous correlations between target/response variable and features/explanatory variables
    with_target = features.corrwith(target).abs()
    if (with_target > threshold).any():
        raise click.ClickException(
            f"Feature-target correlation above {threshold}:\n{with_target[with_target > threshold]}"
        )
    click.echo(
        f"Feature-target: all below {threshold} (highest {with_target.max():.2f})"
    )

    # Check 11: No anomalous correlations between features/explanatory variables
    pairs = features.corr().abs().stack()
    pairs = pairs[pairs.index.get_level_values(0) < pairs.index.get_level_values(1)]
    strong = pairs[pairs > threshold].round(2)
    if strong.empty:
        click.echo(f"Feature-feature: all below {threshold}")
    else:
        click.echo(f"Warning: {len(strong)} feature pairs above {threshold}:")
        click.echo(strong.to_string())


if __name__ == "__main__":
    main()
