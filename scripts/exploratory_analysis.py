"""Create descriptive tables and Altair PNG figures from cleaned training orders.
Only the training CSV is used: the held-out test CSV will not be part of the EDA.
"""

import os
import sys
from pathlib import Path

import altair as alt
import click
import pandas as pd

import utils

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from src.eda_summary import summarize_delivery_times

NUMERIC_COLS = [
    "target",
    "dist_km",
    "Age",
    "Rating",
    "order_hour",
    "multiple_deliveries",
]
CATEGORICAL_COLS = [
    "Vehicle_condition",
    "Type_of_vehicle",
    "Weatherconditions",
    "Road_traffic_density",
    "Type_of_order",
    "Festival",
    "City",
    "dow",
]
REQUIRED_COLS = set(NUMERIC_COLS + CATEGORICAL_COLS)


def save_chart(chart: alt.Chart, output_dir: Path, filename: str) -> None:
    """Export a PNG using Altair and vl-convert-python."""
    chart.save(str(output_dir / filename), scale_factor=2)
    click.echo(f"Figure: {output_dir / filename}")


@click.command()
@click.option(
    "--input",
    "input_path",
    type=click.Path(path_type=Path, exists=True, dir_okay=False),
    default=utils.TRAIN_CLEAN,
    show_default=True,
    help="Cleaned TRAINING CSV produced by clean_data.py (not the test CSV).",
)
@click.option(
    "--output-dir",
    type=click.Path(path_type=Path, file_okay=False),
    default=utils.RESULTS_DIR,
    show_default=True,
    help="Directory for the generated PNG figures and CSV tables.",
)
@click.option(
    "--seed",
    type=click.IntRange(0, 2**32 - 1),
    default=522,
    show_default=True,
    help="Random seed for the sampled distance scatterplot.",
)
def main(input_path: Path, output_dir: Path, seed: int) -> None:
    """Save six exploratory figures and three summary tables using training data.

    Args:
        input_path: Path to the cleaned training dataset.
        output_dir: Directory in which to write figures and tables.
        seed: Seed used for the scatterplot's random sample.
    """

    train_clean = pd.read_csv(input_path)
    missing_cols = sorted(REQUIRED_COLS - set(train_clean.columns))

    if missing_cols:
        raise click.ClickException(f"Training CSV lacks columns: {missing_cols}")

    if train_clean.empty:
        raise click.ClickException("The training CSV has no rows.")

    # Precautionary: Basic data types should already have been prepared by clean_data.py
    train_clean["target"] = pd.to_numeric(train_clean["target"], errors="coerce")
    if train_clean["target"].notna().sum() == 0:
        raise click.ClickException("No valid numeric delivery-time targets found.")

    output_dir.mkdir(parents=True, exist_ok=True)

    # Three tables, stored as CSV (never as screenshots).
    numeric_summary = (
        train_clean[NUMERIC_COLS]
        .describe()
        .T.rename_axis("Variable")
        .reset_index()
        .round(2)
    )

    categorical_summary = (
        train_clean[CATEGORICAL_COLS]
        .astype("string")
        .describe()
        .T.rename_axis("Variable")
        .reset_index()
    )

    missing_summary = (
        pd.DataFrame(
            {
                "Variable": train_clean.columns,
                "Missing Count": train_clean.isna().sum().to_numpy(),
                "Missing (%)": (train_clean.isna().mean() * 100).to_numpy(),
            }
        )
        .sort_values("Missing Count", ascending=False, kind="stable")
        .round(2)
    )

    for filename, table in {
        "numeric_summary.csv": numeric_summary,
        "categorical_summary.csv": categorical_summary,
        "missing_values.csv": missing_summary,
    }.items():
        table.to_csv(output_dir / filename, index=False)
        click.echo(f"Table: {output_dir / filename}")

    # Figure 1: target distribution
    delivery_counts = (
        train_clean["target"]
        .dropna()
        .value_counts()
        .rename_axis("delivery_time")
        .reset_index(name="count")
    )

    distribution = (
        alt.Chart(delivery_counts)
        .mark_bar()
        .encode(
            x=alt.X(
                "delivery_time:Q",
                bin=alt.Bin(step=2),
                title="Delivery time (minutes)",
                axis=alt.Axis(values=list(range(10, 55, 5)), format=".0f"),
            ),
            y=alt.Y("sum(count):Q", title="Number of orders"),
        )
        .properties(width=650, height=350, title="Distribution of Delivery Times")
    )

    save_chart(distribution, output_dir, "delivery_distribution.png")

    # Figure 2: reproducible sample of points and an OLS trend line
    distance_data = train_clean[["dist_km", "target"]].dropna()
    if distance_data.empty:
        raise click.ClickException("No valid delivery distances for the scatterplot.")
    distance_sample = distance_data.sample(
        n=min(3000, len(distance_data)), random_state=seed
    )
    base = alt.Chart(distance_sample).encode(
        x=alt.X(
            "dist_km:Q",
            title="Straight-line delivery distance (km)",
            scale=alt.Scale(zero=False),
        ),
        y=alt.Y(
            "target:Q",
            title="Delivery time (minutes)",
            scale=alt.Scale(zero=False),
        ),
    )
    scatter = base.mark_circle(opacity=0.25, size=35).encode(
        tooltip=[
            alt.Tooltip("dist_km:Q", format=".2f", title="Distance (km)"),
            alt.Tooltip("target:Q", format=".0f", title="Delivery time (min)"),
        ]
    )
    regression = base.transform_regression("dist_km", "target").mark_line(
        color="red", size=3
    )
    distance_plot = (scatter + regression).properties(
        width=650, height=350, title="Delivery Distance vs. Delivery Time"
    )
    save_chart(distance_plot, output_dir, "distance_time.png")

    # Figures 3, 4 and 6: median delivery time by categorical conditions.
    category_specs = [
        (
            "Road_traffic_density",
            "traffic_time.png",
            "Road traffic density",
            "Delivery Time by Traffic Density",
            ["Low", "Medium", "High", "Jam"],
        ),
        (
            "Weatherconditions",
            "weather_time.png",
            "Weather conditions",
            "Delivery Time by Weather Conditions",
            alt.SortField(field="median", order="descending"),
        ),
        (
            "Type_of_order",
            "order_type.png",
            "Order type",
            "Delivery Time by Order Type",
            alt.SortField(field="median", order="descending"),
        ),
    ]
    for column, filename, xlabel, title, sort in category_specs:
        summary = summarize_delivery_times(train_clean, column)
        plot = (
            alt.Chart(summary)
            .mark_bar()
            .encode(
                x=alt.X(
                    f"{column}:N",
                    sort=sort,
                    title=xlabel,
                    axis=alt.Axis(
                        labelAngle=-30 if column == "Weatherconditions" else 0
                    ),
                ),
                y=alt.Y(
                    "median:Q",
                    title="Median delivery time (minutes)",
                    scale=alt.Scale(zero=True),
                ),
                tooltip=[
                    alt.Tooltip(f"{column}:N", title=xlabel),
                    alt.Tooltip("median:Q", title="Median (min)", format=".1f"),
                    alt.Tooltip("count:Q", title="Number of orders"),
                ],
            )
            .properties(width=650, height=350, title=title)
        )

        save_chart(plot, output_dir, filename)

    # Figure 5: hourly medians across the active service day (08:00 to 00:00).
    hour_summary = (
        train_clean.groupby("order_hour")["target"]
        .agg(["median", "count"])
        .reset_index()
        .sort_values("order_hour")
    )
    if hour_summary.empty:
        raise click.ClickException("No valid order hours for the line chart.")
    hour_summary["order_hour"] = hour_summary["order_hour"].astype(int)
    hour_summary.to_csv(output_dir / "order_hour_summary.csv", index=False)
    click.echo(f"Table: {output_dir / 'order_hour_summary.csv'}")

    # Midnight (00:00) orders are the end of the 23:00-00:00 service window;
    # placing hour 0 at 24 avoids an unexplained empty gap across 01:00-07:00
    # when no overnight orders exist.
    plot_hours = hour_summary.copy()
    has_overnight = plot_hours["order_hour"].between(1, 7).any()
    if has_overnight:
        plot_hours["plot_hour"] = plot_hours["order_hour"]
        domain = [0, 23]
        tick_values = list(range(0, 24, 2))
        subtitle = "24-hour clock"
    else:
        plot_hours["plot_hour"] = plot_hours["order_hour"].replace({0: 24})
        plot_hours = plot_hours.sort_values("plot_hour")
        domain = [8, 24]
        tick_values = list(range(8, 25, 2))
        subtitle = "Active service hours 08:00–00:00 (no orders recorded between 00:01 and 08:09)"
    plot_hours["segment"] = (
        plot_hours["plot_hour"].diff().fillna(1).gt(1).cumsum().astype(str)
    )
    hourly_plot = (
        alt.Chart(plot_hours)
        .mark_line(point=True)
        .encode(
            x=alt.X(
                "plot_hour:Q",
                title="Hour of order placement (24-hour clock)",
                axis=alt.Axis(
                    values=tick_values,
                    labelExpr=(
                        "datum.value === 24 ? '00:00' : "
                        "(datum.value < 10 ? '0' : '') + datum.value + ':00'"
                    ),
                ),
                scale=alt.Scale(domain=domain),
            ),
            y=alt.Y(
                "median:Q",
                title="Median delivery time (minutes)",
                scale=alt.Scale(zero=False),
            ),
            detail="segment:N",
            tooltip=[
                alt.Tooltip("order_hour:Q", title="Order hour", format=".0f"),
                alt.Tooltip("median:Q", title="Median (min)", format=".1f"),
                alt.Tooltip("count:Q", title="Number of orders"),
            ],
        )
        .properties(
            width=650,
            height=350,
            title=alt.TitleParams(
                text="Median Delivery Time by Order Hour",
                subtitle=subtitle,
            ),
        )
    )

    save_chart(hourly_plot, output_dir, "order_hour.png")


if __name__ == "__main__":
    main()
