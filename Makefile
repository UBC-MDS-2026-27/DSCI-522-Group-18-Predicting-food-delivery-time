# Makefile for the Predicting Food Delivery Time analysis pipeline.
# Run inside the Docker container from the repository root:
#   docker compose run --rm analysis-env make all

# Pipeline outputs grouped by stage so build rules and clean stay in sync.
RAW_DATA = data/raw/train.csv data/raw/test.csv
VALIDATED_DATA = data/processed/delivery_train_validated.csv
SPLIT_DATA = data/processed/delivery_train_split.csv data/processed/delivery_test_split.csv
CLEAN_DATA = data/processed/delivery_train_clean.csv data/processed/delivery_test_clean.csv
VALIDATION_CHECKS = \
	results/processed_validation_train.csv \
	results/processed_validation_test.csv \
	results/correlations_train.csv
EDA_TABLES = \
	results/numeric_summary.csv \
	results/categorical_summary.csv \
	results/missing_values.csv \
	results/order_hour_summary.csv
EDA_FIGURES = \
	results/delivery_distribution.png \
	results/distance_time.png \
	results/traffic_time.png \
	results/weather_time.png \
	results/order_hour.png \
	results/order_type.png
MODEL_TABLES = \
	results/validation_mae.csv \
	results/tuning.csv \
	results/test_scores.csv \
	results/model_sample_sizes.csv \
	results/model_metadata.csv
MODEL_FIGURE = results/permutation_importance.png
MODEL_FILE = models/delivery_time_model.joblib
REPORT = analysis/food-delivery-time-regression.html
ENV_FILES = pyproject.toml uv.lock

# Remove a target if its recipe fails so invalid outputs are never reused.
.DELETE_ON_ERROR:

# Only group targets that do not match real files are marked phony.
.PHONY: all publish clean

# Run the entire analysis from data download through publishing the report.
all: publish $(MODEL_FILE)

# Download version 1 of the Kaggle food delivery dataset into data/raw/.
# Uses grouped targets (&:, GNU Make 4.3+ in the container) since one command creates both files.
# touch refreshes mtimes because download_data.py uses shutil.copy2, which preserves cached timestamps.
$(RAW_DATA) &: scripts/download_data.py scripts/utils.py src/download_dataset.py $(ENV_FILES)
	uv run --locked python scripts/download_data.py \
		--dataset gauravmalik26/food-delivery-dataset/versions/1 \
		--output-dir data/raw
	touch $(RAW_DATA)

# Validate raw training CSV format, columns, empty rows, and duplicate IDs.
$(VALIDATED_DATA): scripts/validate_data.py scripts/utils.py data/raw/train.csv $(ENV_FILES)
	uv run --locked python scripts/validate_data.py \
		--input data/raw/train.csv \
		--output data/processed/delivery_train_validated.csv

# Split validated orders by date (cutoff: March 27, 2022) into train and test sets.
$(SPLIT_DATA) &: scripts/split_data.py scripts/utils.py src/split_by_date.py $(VALIDATED_DATA) $(ENV_FILES)
	uv run --locked python scripts/split_data.py \
		--input data/processed/delivery_train_validated.csv \
		--train-output data/processed/delivery_train_split.csv \
		--test-output data/processed/delivery_test_split.csv

# Clean both splits and engineer distance, order hour, and day-of-week features.
$(CLEAN_DATA) &: scripts/clean_data.py scripts/utils.py $(SPLIT_DATA) $(ENV_FILES)
	uv run --locked python scripts/clean_data.py \
		--train-input data/processed/delivery_train_split.csv \
		--test-input data/processed/delivery_test_split.csv \
		--train-output data/processed/delivery_train_clean.csv \
		--test-output data/processed/delivery_test_clean.csv

# Validate the cleaned training set (missingness, types, ranges, levels, target).
results/processed_validation_train.csv: \
	scripts/validate_processed_data.py \
	scripts/utils.py \
	src/target_distribution.py \
	data/processed/delivery_train_clean.csv \
	$(ENV_FILES)
	uv run --locked python scripts/validate_processed_data.py \
		--data data/processed/delivery_train_clean.csv \
		--output results/processed_validation_train.csv

# Validate the cleaned test set (missingness, types, ranges, levels, target).
results/processed_validation_test.csv: \
	scripts/validate_processed_data.py \
	scripts/utils.py \
	src/target_distribution.py \
	data/processed/delivery_test_clean.csv \
	$(ENV_FILES)
	uv run --locked python scripts/validate_processed_data.py \
		--data data/processed/delivery_test_clean.csv \
		--output results/processed_validation_test.csv

# Check the cleaned training set for anomalous feature-target and feature-feature correlations.
results/correlations_train.csv: \
	scripts/check_correlations.py \
	scripts/utils.py \
	src/correlation_pairs.py \
	data/processed/delivery_train_clean.csv \
	$(ENV_FILES)
	uv run --locked python scripts/check_correlations.py \
		--train data/processed/delivery_train_clean.csv \
		--output results/correlations_train.csv \
		--threshold 0.9

# Generate exploratory summary tables (including the hourly medians behind Figure 5)
# and Altair figures from the training set only.
$(EDA_TABLES) $(EDA_FIGURES) &: \
	scripts/exploratory_analysis.py \
	scripts/utils.py \
	src/eda_summary.py \
	data/processed/delivery_train_clean.csv \
	results/processed_validation_train.csv \
	results/correlations_train.csv \
	$(ENV_FILES)
	uv run --locked python scripts/exploratory_analysis.py \
		--input data/processed/delivery_train_clean.csv \
		--output-dir results \
		--seed 522

# Compare models, tune the decision tree, evaluate on test data, and save the tuned model,
# the before/after filtering sample sizes, and the permutation importance settings.
$(MODEL_TABLES) $(MODEL_FIGURE) $(MODEL_FILE) &: \
	scripts/train_model.py \
	scripts/utils.py \
	$(CLEAN_DATA) \
	$(VALIDATION_CHECKS) \
	$(ENV_FILES)
	uv run --locked python scripts/train_model.py \
		--train-input data/processed/delivery_train_clean.csv \
		--test-input data/processed/delivery_test_clean.csv \
		--output-dir results \
		--model-output models/delivery_time_model.joblib \
		--seed 0

# Render the self-contained Quarto HTML report from the source QMD, its BibTeX references,
# and every table and figure it displays or reads values from.
$(REPORT): \
	analysis/food-delivery-time-regression.qmd \
	analysis/references.bib \
	_quarto.yml \
	$(EDA_TABLES) \
	$(EDA_FIGURES) \
	$(MODEL_TABLES) \
	$(MODEL_FIGURE) \
	$(ENV_FILES)
	uv run --locked quarto render analysis/food-delivery-time-regression.qmd

# Publish the rendered report to docs/index.html for GitHub Pages.
publish: docs/index.html

docs/index.html: $(REPORT)
	mkdir -p docs
	cp $(REPORT) docs/index.html
	touch docs/.nojekyll

# Delete all pipeline-generated files while keeping docs/ for GitHub Pages.
clean:
	rm -f $(RAW_DATA) $(VALIDATED_DATA) $(SPLIT_DATA) $(CLEAN_DATA) \
		$(VALIDATION_CHECKS) $(EDA_TABLES) $(EDA_FIGURES) \
		$(MODEL_TABLES) $(MODEL_FIGURE) $(MODEL_FILE) $(REPORT)
	rm -rf analysis/food-delivery-time-regression_files .quarto
