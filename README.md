# Predicting Delivery Time for Online Food Orders

**Authors:** Steven Mou, Owen Lin, Rachel Lee, Shravan Chandra  
**Rendered report:** [Read the published report on GitHub Pages](https://ubc-mds-2026-27.github.io/DSCI-522-Group-18-Predicting-food-delivery-time/)

## Summary

In this project, we examine whether food delivery time can be predicted from order details and external conditions. Using a tuned decision tree, we predicted delivery times on held-out orders with a Mean Absolute Error (MAE) of 3.37 minutes and an R² of 0.80, compared to a linear regression baseline (MAE 4.77 minutes, R² of 0.60). Using permutation importance, we find that weather and traffic density were the most important inputs to our delivery time model, followed by distance and courier rating. This suggests delivery platforms could improve delivery time estimates by adjusting for weather and traffic, and a consumer at home should be prepared to wait a little longer for orders on days with cloudy or foggy weather and/or poor traffic conditions.

## How to run the analysis

### Prerequisites

You need [Git](https://git-scm.com/install) and [Docker Desktop](https://www.docker.com/products/docker-desktop/), which includes Docker Compose. Start Docker Desktop before running the commands below. The project's Docker image already includes Quarto, `uv`, and the Python environment locked in [`uv.lock`](uv.lock).

### 1. Clone the repository

Open a terminal (PowerShell on Windows, Terminal on macOS, or your preferred shell on Linux) in the folder where you want to store the project. On the project's GitHub page, select **Code**, choose **HTTPS**, and copy the URL. Then run:

```sh
git clone https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time.git
cd DSCI-522-Group-18-Predicting-food-delivery-time
```

Run all remaining commands from inside this folder.

### 2. Check mounted host files

Docker Compose mounts `~/.ssh/id_ed25519.pub` and `~/.gitconfig` into the container (on Windows, `~` is your user profile folder). Check that both files exist:

```sh
ls ~/.ssh/id_ed25519.pub
ls ~/.gitconfig
```

If the first command reports that the file doesn't exist, generate an SSH key and press Enter at each prompt to accept the defaults:

```sh
ssh-keygen -t ed25519
```

If the second command reports that the file doesn't exist, set your Git name and email, which creates the file:

```sh
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
```

> [!NOTE]
> If you run the container before creating the SSH key, Docker may create an empty directory at `~/.ssh/id_ed25519.pub`; remove that directory before running `ssh-keygen`. If `~/.gitconfig` doesn't exist yet, create an empty file at that path before starting the container.

### 3. Pull the Docker image

Download the project image specified in [`docker-compose.yml`](docker-compose.yml):

```sh
docker compose pull
```

### 4. Run the full analysis and render the report

Run [`run_analysis.sh`](run_analysis.sh) to execute every stage in order and build the final report. This requires internet access to download the dataset from Kaggle (no Kaggle account or API token is needed) and stops immediately if any step fails:

```sh
docker compose run --rm analysis-env bash run_analysis.sh
```

When it finishes, open `analysis/food-delivery-time-regression.html` in a browser to read the report. The `--rm` flag removes the container automatically when the command exits, while all generated outputs stay in your project folder.

### Run each step separately

If you want to rerun a single stage or inspect what each script does, you can run the commands from [`run_analysis.sh`](run_analysis.sh) individually after completing steps 1–3 above. Run them in order, since each stage depends on the outputs from the previous one. The validation steps stop with an error if the data fails a check, so later steps never run on bad data:

| Step | Stage | Script | Key outputs |
| :---: | :--- | :--- | :--- |
| 1 | Download raw data (Kaggle v1) | `scripts/download_data.py` | `data/raw/` |
| 2 | Validate raw data | `scripts/validate_data.py` | `data/processed/delivery_train_validated.csv` |
| 3 | Split by date (cutoff: Mar 27, 2022) | `scripts/split_data.py` | `data/processed/delivery_{train,test}_split.csv` |
| 4 | Clean & engineer features | `scripts/clean_data.py` | `data/processed/delivery_{train,test}_clean.csv` |
| 5 | Validate cleaned data (train and test) | `scripts/validate_processed_data.py` | `results/processed_validation_{train,test}.csv` |
| 6 | Check correlations (train only) | `scripts/check_correlations.py` | `results/correlations_train.csv` |
| 7 | Exploratory analysis (train only) | `scripts/exploratory_analysis.py` | Summary CSVs & PNG figures in `results/` |
| 8 | Train, tune & evaluate models | `scripts/train_model.py` | Result tables, feature plot in `results/`, `models/delivery_time_model.joblib` |
| 9 | Render Quarto report | `quarto render` | `analysis/food-delivery-time-regression.html` |

1. Download version 1 of the public Food Delivery Dataset from Kaggle into `data/raw/`:

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/download_data.py --dataset gauravmalik26/food-delivery-dataset/versions/1 --output-dir data/raw
   ```

2. Check the raw data's file format, column names, empty rows and duplicate IDs, and save a validated copy:

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/validate_data.py --input data/raw/train.csv --output data/processed/delivery_train_validated.csv
   ```

3. Split the validated orders by date, putting orders before March 27, 2022 into the training set and later orders into the test set:

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/split_data.py --input data/processed/delivery_train_validated.csv --train-output data/processed/delivery_train_split.csv --test-output data/processed/delivery_test_split.csv
   ```

4. Clean both splits by standardizing the columns and deriving delivery distance, order hour, and day of the week:

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/clean_data.py --train-input data/processed/delivery_train_split.csv --test-input data/processed/delivery_test_split.csv --train-output data/processed/delivery_train_clean.csv --test-output data/processed/delivery_test_clean.csv
   ```

5. Check the cleaned training and test sets for missing values, data types, value ranges, category levels and the target's distribution, saving a summary for each:

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/validate_processed_data.py --data data/processed/delivery_train_clean.csv --output results/processed_validation_train.csv
   docker compose run --rm analysis-env uv run --locked python scripts/validate_processed_data.py --data data/processed/delivery_test_clean.csv --output results/processed_validation_test.csv
   ```

6. Check the cleaned training set for features that are too strongly correlated with the target (stops the run) or with each other (prints a warning), saving every correlation to `results/correlations_train.csv`:

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/check_correlations.py --train data/processed/delivery_train_clean.csv --output results/correlations_train.csv --threshold 0.9
   ```

7. Run exploratory analysis on the training set only, saving the summary tables (CSV) and figures (PNG) to `results/`:

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/exploratory_analysis.py --input data/processed/delivery_train_clean.csv --output-dir results --seed 522
   ```

8. Compare models on a validation week, tune the decision tree, evaluate all models on the test set, and save the result tables and feature importance figure to `results/` (along with the tuned model in `models/delivery_time_model.joblib`). This is the slowest step and can take 5–10 minutes; it prints a message as it starts each stage:

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/train_model.py --train-input data/processed/delivery_train_clean.csv --test-input data/processed/delivery_test_clean.csv --output-dir results --model-output models/delivery_time_model.joblib --seed 0
   ```

9. Render the Quarto report using the tables and figures from `results/` to generate `analysis/food-delivery-time-regression.html`:

   ```sh
   docker compose run --rm analysis-env uv run --locked quarto render
   ```

### Run the tests

The reusable functions used by the scripts live in [`src/`](src), and their unit tests live in [`tests/`](tests). The tests use [pytest](https://docs.pytest.org/), which is already installed in the Docker image. Run them from the root of the repository so that Python can find the `src` package:

```sh
docker compose run --rm analysis-env uv run --locked python -m pytest
```

Pytest prints one dot for each passing test and a summary at the end. Running plain `uv run pytest` instead gives `ModuleNotFoundError: No module named 'src'`, because only `python -m pytest` adds the repository root to the places Python looks for modules.

## Limitations

The original source of the Food Delivery Dataset is not documented, so the data may be partly or fully synthetic. In addition, 91 rows contain impossible values (courier age 15 or 50, or a rating of 1 or 6 on a 1–5 scale); we keep these rows in the cleaned dataset so they can be examined, then remove them before modeling. Finally, the records cover a short window from February to April 2022, with gaps from February 19–28 and on March 22.

## Contributing and community guidelines

See our [contributing guidelines](CONTRIBUTING.md) for how to report issues and suggest changes, and our [code of conduct](CODE_OF_CONDUCT.md) for expected behaviour in this project.

## Licenses

The code in this repository is licensed under the MIT License, while the report and other non-code materials are licensed under CC BY-NC-ND 4.0 (see [LICENSE.md](LICENSE.md) for full terms). For the [Food Delivery Dataset](https://www.kaggle.com/datasets/gauravmalik26/food-delivery-dataset) (Gaurav Malik), Kaggle lists the license as "Other (specified in description)" without stating any terms; we use it strictly for non-commercial, educational purposes.

## AI use statement

### General team use

Code is written by a human team member with AI assistance during debugging. Ultimately, all decisions regarding what code to use were also made by a human team member. Claude was used to correct grammar during writing. No AI instruction files were used. Example prompts are as follows:

Grammar:
> Given the following sentence, are there any errors in grammar? Identify where but make no changes to the writing. "sentence"

Debugging:
> Why is this code giving a "[error message]" error? "code"

### @shravnchandr

I used Claude Code (Opus 5.5) to assist with implementing and integrating the data downloading, cleaning, and splitting code into Quarto, cross-checking outputs against project requirements, and debugging errors. Example prompts *(no instruction file like `CLAUDE.md` was used)*:

> Why does the report fail to render on Windows? Make no code changes.

> Cross-check the numbers and metrics in the Quarto report against the script outputs.
