#!/usr/bin/env bash
# Run the whole analysis in order: download, validate, split, clean, validate,
# explore, model, render.
# These are the same commands as "Run each step separately" in the README.
# Run it inside the container from the project folder:
#   docker compose run --rm analysis-env bash run_analysis.sh

# Stop at the first command that fails, so later steps never use stale files.
set -euo pipefail

echo "Step 1 of 8: downloading the raw data"
uv run --locked python scripts/download_data.py \
    --dataset gauravmalik26/food-delivery-dataset/versions/1 \
    --output-dir data/raw

echo "Step 2 of 8: validating the raw data"
uv run --locked python scripts/validate_data.py \
    --input data/raw/train.csv \
    --output data/processed/delivery_train_validated.csv

echo "Step 3 of 8: splitting the orders by date"
uv run --locked python scripts/split_data.py \
    --input data/processed/delivery_train_validated.csv \
    --train-output data/processed/delivery_train_split.csv \
    --test-output data/processed/delivery_test_split.csv

echo "Step 4 of 8: cleaning the training and test sets"
uv run --locked python scripts/clean_data.py \
    --train-input data/processed/delivery_train_split.csv \
    --test-input data/processed/delivery_test_split.csv \
    --train-output data/processed/delivery_train_clean.csv \
    --test-output data/processed/delivery_test_clean.csv

echo "Step 5 of 8: validating the cleaned training and test sets"
uv run --locked python scripts/validate_processed_data.py \
    --data data/processed/delivery_train_clean.csv \
    --output results/processed_validation_train.csv
uv run --locked python scripts/validate_processed_data.py \
    --data data/processed/delivery_test_clean.csv \
    --output results/processed_validation_test.csv

echo "Step 6 of 8: saving exploratory tables and figures"
uv run --locked python scripts/exploratory_analysis.py \
    --input data/processed/delivery_train_clean.csv \
    --output-dir results \
    --seed 522

echo "Step 7 of 8: training and evaluating the models"
uv run --locked python scripts/train_model.py \
    --train-input data/processed/delivery_train_clean.csv \
    --test-input data/processed/delivery_test_clean.csv \
    --output-dir results \
    --model-output models/delivery_time_model.joblib \
    --seed 0

echo "Step 8 of 8: rendering the report"
uv run --locked quarto render

echo "Done: open analysis/food-delivery-time-regression.html to read the report."
