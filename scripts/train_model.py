"""Compare delivery-time regressors, tune a decision tree, and save test results."""

from pathlib import Path
from typing import Any

import click
import joblib
import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from sklearn.base import clone
from sklearn.compose import make_column_transformer
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GridSearchCV, PredefinedSplit, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor

import utils

NUMERIC_COLS = [
    "Age",
    "Rating",
    "Vehicle_condition",
    "multiple_deliveries",
    "dist_km",
    "order_hour",
    "dow",
]
CATEGORICAL_COLS = [
    "Weatherconditions",
    "Road_traffic_density",
    "Type_of_vehicle",
    "Type_of_order",
    "Festival",
    "City",
]
FEATURES = NUMERIC_COLS + CATEGORICAL_COLS
# Scores are rounded before saving so the CSVs are identical on every computer;
# unrounded values can differ in the last few digits between platforms.
DECIMALS = 6
PERM_MAX_SAMPLES = 2000
PERM_N_REPEATS = 5
PERM_TOP_FEATURES = 8
FEATURE_LABELS = {
    "Age": "Courier age",
    "Rating": "Courier rating",
    "Vehicle_condition": "Vehicle condition",
    "multiple_deliveries": "Multiple deliveries",
    "dist_km": "Distance",
    "order_hour": "Order hour",
    "dow": "Day of the week",
    "Weatherconditions": "Weather",
    "Road_traffic_density": "Traffic density",
    "Type_of_vehicle": "Vehicle type",
    "Type_of_order": "Order type",
    "Festival": "Festival",
    "City": "Area type",
}


def drop_impossible(data: pd.DataFrame) -> pd.DataFrame:
    """Drop placeholder courier records with ages 15/50 or ratings 1/6.

    In this dataset, all other non-missing courier ages lie uniformly between
    20 and 39 (zero orders for ages 16-19 or 40-49) and all other non-missing
    ratings lie between 2.5 and 5.0 (zero orders between 1.1 and 2.4). Records
    with age 15 (paired exclusively with rating 1) or age 50 (paired
    exclusively with rating 6 in the raw data, coerced to NaN during cleaning)
    are simultaneously missing weather, traffic density, and order hour, and
    share vehicle condition 3, indicating corrupted placeholder rows rather than
    genuine couriers. Keep orders with missing ages or ratings for imputation
    during training.

    Args:
        data: Delivery records with Age and Rating columns.

    Returns:
        The remaining orders with their original index.
    """
    return data.loc[~(data["Age"].isin([15, 50]) | data["Rating"].isin([1, 6]))]


def summarize_filtering_and_settings(
    raw_train: pd.DataFrame,
    model_train: pd.DataFrame,
    raw_test: pd.DataFrame,
    model_test: pd.DataFrame,
    is_validation_raw: pd.Series,
    is_validation: pd.Series,
    perm_sample_size: int,
    seed: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Build sample-size and diagnostic metadata tables for the report.

    Placeholder diagnostics are computed strictly on the training split to
    avoid using held-out test records to justify filtering choices.

    Args:
        raw_train: Cleaned training data before dropping placeholder records.
        model_train: Training data after dropping placeholder records.
        raw_test: Cleaned test data before dropping placeholder records.
        model_test: Test data after dropping placeholder records.
        is_validation_raw: Boolean mask for validation-week rows in raw_train.
        is_validation: Boolean mask for validation-week rows in model_train.
        perm_sample_size: Number of test orders sampled for permutation importance.
        seed: Random seed used for trees, test sampling, and permutations.

    Returns:
        A tuple of (sample_sizes_df, metadata_df).
    """
    sample_sizes = pd.DataFrame(
        [
            {
                "Split": "Training",
                "Orders before filtering": len(raw_train),
                "Dropped orders": len(raw_train) - len(model_train),
                "Orders after filtering": len(model_train),
            },
            {
                "Split": "Training (fit)",
                "Orders before filtering": int((~is_validation_raw).sum()),
                "Dropped orders": int(
                    (~is_validation_raw).sum() - (~is_validation).sum()
                ),
                "Orders after filtering": int((~is_validation).sum()),
            },
            {
                "Split": "Training (validation)",
                "Orders before filtering": int(is_validation_raw.sum()),
                "Dropped orders": int(is_validation_raw.sum() - is_validation.sum()),
                "Orders after filtering": int(is_validation.sum()),
            },
            {
                "Split": "Test",
                "Orders before filtering": len(raw_test),
                "Dropped orders": len(raw_test) - len(model_test),
                "Orders after filtering": len(model_test),
            },
        ]
    )

    flagged = raw_train.loc[
        raw_train["Age"].isin([15, 50]) | raw_train["Rating"].isin([1, 6])
    ]
    valid_age_counts = raw_train.loc[
        raw_train["Age"].between(20, 39), "Age"
    ].value_counts()
    missing_context = (
        flagged["Weatherconditions"].isna()
        & flagged["Road_traffic_density"].isna()
        & flagged["order_hour"].isna()
    )
    metadata = pd.DataFrame(
        {
            "metric": [
                "train_age_15_count",
                "train_age_50_count",
                "train_rating_1_count",
                "train_age_15_and_rating_1_count",
                "train_age_50_missing_rating_count",
                "train_age_16_to_19_count",
                "train_age_40_to_49_count",
                "train_valid_age_min_count",
                "train_valid_age_max_count",
                "train_rating_gap_count",
                "train_flagged_total",
                "train_flagged_missing_context",
                "train_flagged_vehicle_cond_3",
                "perm_sample_size",
                "perm_n_repeats",
                "perm_seed",
                "perm_top_features",
            ],
            "value": [
                int((raw_train["Age"] == 15).sum()),
                int((raw_train["Age"] == 50).sum()),
                int((raw_train["Rating"] == 1).sum()),
                int(((raw_train["Age"] == 15) & (raw_train["Rating"] == 1)).sum()),
                int(((raw_train["Age"] == 50) & raw_train["Rating"].isna()).sum()),
                int(raw_train["Age"].between(16, 19).sum()),
                int(raw_train["Age"].between(40, 49).sum()),
                int(valid_age_counts.min()) if not valid_age_counts.empty else 0,
                int(valid_age_counts.max()) if not valid_age_counts.empty else 0,
                int(((raw_train["Rating"] > 1) & (raw_train["Rating"] < 2.5)).sum()),
                int(len(flagged)),
                int(missing_context.sum()),
                int((flagged["Vehicle_condition"] == 3).sum()),
                int(perm_sample_size),
                PERM_N_REPEATS,
                int(seed),
                PERM_TOP_FEATURES,
            ],
        }
    )
    return sample_sizes, metadata


def save_importance(
    model: Any,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    seed: int,
    output_path: Path | str,
) -> int:
    """Plot how shuffling the eight most important inputs changes test MAE.

    Use up to 2,000 test orders and shuffle each input five times.

    Args:
        model: Fitted model used to predict delivery time.
        X_test: Test data with the delivery model's input columns.
        y_test: Actual delivery times indexed to match X_test.
        seed: Random seed for sampling orders and shuffling columns.
        output_path: Where to save the chart. The parent directory must exist.

    Returns:
        The number of test orders sampled for the permutation calculation.
    """
    sample_size = min(PERM_MAX_SAMPLES, len(X_test))
    sample = X_test.sample(n=sample_size, random_state=seed)
    importance = permutation_importance(
        model,
        sample,
        y_test.loc[sample.index],
        scoring="neg_mean_absolute_error",
        n_repeats=PERM_N_REPEATS,
        random_state=seed,
    )
    top = (
        pd.Series(importance.importances_mean, index=FEATURES)
        .rename(FEATURE_LABELS)
        .nlargest(PERM_TOP_FEATURES)
        .sort_values()
    )

    fig = Figure(figsize=(7, 4), layout="constrained")
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    ax.barh(top.index, top)
    ax.set_xlabel("Increase in MAE after shuffling (min)")
    fig.savefig(output_path, dpi=150)
    return sample_size


@click.command()
@click.option(
    "--train-input",
    type=click.Path(path_type=Path, exists=True, dir_okay=False),
    default=utils.TRAIN_CLEAN,
    show_default=True,
    help="Cleaned training CSV.",
)
@click.option(
    "--test-input",
    type=click.Path(path_type=Path, exists=True, dir_okay=False),
    default=utils.TEST_CLEAN,
    show_default=True,
    help="Cleaned held-out test CSV.",
)
@click.option(
    "--output-dir",
    type=click.Path(path_type=Path, file_okay=False),
    default=utils.RESULTS_DIR,
    show_default=True,
    help="Directory for score tables and the permutation importance PNG.",
)
@click.option(
    "--model-output",
    type=click.Path(path_type=Path, dir_okay=False),
    default="models/delivery_time_model.joblib",
    show_default=True,
    help="Output path for the fitted preprocessing and tuned tree pipeline.",
)
@click.option(
    "--seed",
    type=click.IntRange(0, 2**32 - 1),
    default=0,
    show_default=True,
    help="Seed for the decision trees, test sampling, and permutations.",
)
def main(
    train_input: Path,
    test_input: Path,
    output_dir: Path,
    model_output: Path,
    seed: int,
) -> None:
    """Compare delivery-time models and save the tuned tree and evaluation results.

    Use training orders from March 20, 2022 onward for validation. Save
    validation and test scores, tree tuning results, and a feature importance plot.

    Args:
        train_input: Cleaned training CSV with dates, features, and delivery times.
        test_input: Cleaned test CSV with the same columns.
        output_dir: Directory for the evaluation tables and feature importance plot.
        model_output: Where to save the tuned tree and its preprocessing pipeline.
        seed: Random seed for the trees and the feature importance plot.

    Returns:
        None.

    Raises:
        click.ClickException: Invalid training dates, an empty fit or validation
            split, or fewer than two test orders after filtering.
    """
    click.echo("Loading the cleaned training and test data")
    raw_train = pd.read_csv(train_input, parse_dates=["date"])
    raw_test = pd.read_csv(test_input, parse_dates=["date"])
    model_train = drop_impossible(raw_train)
    model_test = drop_impossible(raw_test)
    X_train, y_train = model_train[FEATURES], model_train["target"]
    X_test, y_test = model_test[FEATURES], model_test["target"]

    if not pd.api.types.is_datetime64_any_dtype(model_train["date"]):
        raise click.ClickException("Training dates could not be parsed.")
    # Fold 0 is the last week of training; earlier orders are only used for fitting.
    is_validation_raw = raw_train["date"] >= pd.Timestamp("2022-03-20")
    is_validation = model_train["date"] >= pd.Timestamp("2022-03-20")
    if not is_validation.any() or is_validation.all():
        raise click.ClickException(
            "Training data must cover both sides of March 20, 2022."
        )
    if len(X_test) < 2:
        raise click.ClickException(
            "At least two test orders are required to compute R²."
        )
    validation = PredefinedSplit(np.where(is_validation, 0, -1))

    preprocessor = make_column_transformer(
        (
            make_pipeline(
                SimpleImputer(strategy="median", add_indicator=True), StandardScaler()
            ),
            NUMERIC_COLS,
        ),
        (
            make_pipeline(
                SimpleImputer(strategy="constant", fill_value="Missing"),
                OneHotEncoder(handle_unknown="ignore"),
            ),
            CATEGORICAL_COLS,
        ),
    )
    pipelines = {
        name: make_pipeline(clone(preprocessor), estimator)
        for name, estimator in {
            "Linear regression (baseline)": LinearRegression(),
            "Decision tree": DecisionTreeRegressor(random_state=seed),
            "SVR": SVR(),
        }.items()
    }
    click.echo("Comparing models on the validation week (SVR takes a few minutes)")
    validation_mae = {
        name: -cross_val_score(
            pipeline, X_train, y_train, cv=validation, scoring="neg_mean_absolute_error"
        ).mean()
        for name, pipeline in pipelines.items()
    }

    tree_search = GridSearchCV(
        pipelines["Decision tree"],
        param_grid={
            "decisiontreeregressor__max_depth": [10, 15, 20, None],
            "decisiontreeregressor__min_samples_leaf": [20, 40, 60, 100],
        },
        cv=validation,
        scoring="neg_mean_absolute_error",
    )
    click.echo("Tuning the decision tree (16 settings)")
    tree_search.fit(X_train, y_train)
    tuning = pd.DataFrame(
        {
            "Maximum depth": [
                params["decisiontreeregressor__max_depth"] or "Unlimited"
                for params in tree_search.cv_results_["params"]
            ],
            "Minimum leaf size": tree_search.cv_results_[
                "param_decisiontreeregressor__min_samples_leaf"
            ],
            "Validation MAE (min)": -tree_search.cv_results_["mean_test_score"],
        }
    ).sort_values("Validation MAE (min)", kind="stable")

    click.echo("Refitting every model on all training data and scoring the test set")
    fitted = {
        name: pipeline.fit(X_train, y_train) for name, pipeline in pipelines.items()
    }
    fitted["Tuned decision tree"] = tree_search.best_estimator_

    scores = []
    for name, model in fitted.items():
        predictions = model.predict(X_test)
        scores.append(
            {
                "Model": name,
                "Test MAE (min)": mean_absolute_error(y_test, predictions),
                "R²": r2_score(y_test, predictions),
            }
        )
    test_scores = pd.DataFrame(scores).sort_values("Test MAE (min)")

    output_dir.mkdir(parents=True, exist_ok=True)
    model_output.parent.mkdir(parents=True, exist_ok=True)
    pd.Series(validation_mae, name="Validation MAE (min)").rename_axis("Model").round(
        DECIMALS
    ).to_csv(output_dir / "validation_mae.csv")
    tuning.round(DECIMALS).to_csv(output_dir / "tuning.csv", index=False)
    test_scores.round(DECIMALS).to_csv(output_dir / "test_scores.csv", index=False)
    click.echo(f"Score tables saved to {output_dir}")

    click.echo("Computing permutation importance on the test set")
    perm_sample_size = save_importance(
        tree_search.best_estimator_,
        X_test,
        y_test,
        seed,
        output_dir / "permutation_importance.png",
    )
    sample_sizes, metadata = summarize_filtering_and_settings(
        raw_train=raw_train,
        model_train=model_train,
        raw_test=raw_test,
        model_test=model_test,
        is_validation_raw=is_validation_raw,
        is_validation=is_validation,
        perm_sample_size=perm_sample_size,
        seed=seed,
    )
    sample_sizes.to_csv(output_dir / "model_sample_sizes.csv", index=False)
    metadata.to_csv(output_dir / "model_metadata.csv", index=False)
    click.echo(f"Figure: {output_dir / 'permutation_importance.png'}")
    joblib.dump(tree_search.best_estimator_, model_output)
    click.echo(f"Tuned model saved to {model_output}")


if __name__ == "__main__":
    main()
