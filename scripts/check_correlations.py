"""Check the cleaned training data for strong correlations.

Runs on the training data only. Saves the absolute correlation of every
pair of features and of each feature with the target, then stops if a
feature is too strongly correlated with the target, and warns about pairs
of features that are too strongly correlated with each other.

Usage:
    uv run python scripts/check_correlations.py \
        --train data/processed/delivery_train_clean.csv \
        --output results/correlations_train.csv \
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
    "--output",
    type=click.Path(path_type=Path, dir_okay=False),
    default=utils.RESULTS_DIR / "correlations_train.csv",
    show_default=True,
    help="Where to save the correlations CSV.",
)
@click.option(
    "--threshold",
    type=float,
    default=0.9,
    show_default=True,
    help="Absolute correlation above which a check fails.",
)
def main(train_path: Path, output: Path, threshold: float) -> None:
    """Check feature-target and feature-feature correlations.

    Args:
        train_path: Cleaned training CSV from clean_data.py.
        output: Where to save the correlations CSV.
        threshold: Absolute correlation above which a check fails.

    Returns:
        None.

    Raises:
        click.ClickException: A feature is too strongly correlated with the target.
    """
    train = pd.read_csv(train_path)
    features = train[FEATURES]
    target = train["target"]

    with_target = features.corrwith(target).abs()
    pairs = features.corr().abs().stack()
    pairs = pairs[pairs.index.get_level_values(0) < pairs.index.get_level_values(1)]

    # one row per pair, saved before any check can stop the script
    correlations = pd.concat(
        [
            pd.DataFrame(
                {"var1": with_target.index, "var2": "target", "abs_corr": with_target}
            ),
            pd.DataFrame(
                {
                    "var1": pairs.index.get_level_values(0),
                    "var2": pairs.index.get_level_values(1),
                    "abs_corr": pairs.values,
                }
            ),
        ]
    ).round({"abs_corr": 2})
    output.parent.mkdir(parents=True, exist_ok=True)
    correlations.to_csv(output, index=False)
    click.echo(f"Correlations saved to {output}")

    # Check 10: No anomalous correlations between target/response variable
    # and features/explanatory variables
    if (with_target > threshold).any():
        raise click.ClickException(
            f"Feature-target correlation above {threshold}:\n"
            f"{with_target[with_target > threshold]}"
        )
    click.echo(
        f"Feature-target: all below {threshold} (highest {with_target.max():.2f})"
    )

    # Check 11: No anomalous correlations between features/explanatory variables
    strong = pairs[pairs > threshold].round(2)
    if strong.empty:
        click.echo(f"Feature-feature: all below {threshold}")
    else:
        click.echo(f"Warning: {len(strong)} feature pairs above {threshold}:")
        click.echo(strong.to_string())


if __name__ == "__main__":
    main()
