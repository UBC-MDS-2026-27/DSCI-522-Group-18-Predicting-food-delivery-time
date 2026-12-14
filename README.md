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

### 4. Run the full analysis with Make

Use the [`Makefile`](Makefile) inside the container to run every stage of the pipeline in order, render the Quarto report, and copy it to `docs/index.html` for GitHub Pages. This requires internet access to download version 1 of the Food Delivery Dataset from Kaggle (no Kaggle account or API token is needed), stops immediately if any validation check or script fails, and takes about 5–10 minutes because of the model comparison and tuning step:

```sh
docker compose run --rm analysis-env make all
```

When the command finishes, open `analysis/food-delivery-time-regression.html` or `docs/index.html` in a browser to read the report. The `--rm` flag removes the container automatically when the command exits, while all generated outputs remain in your project folder.

### Using the Makefile

The [`Makefile`](Makefile) defines real file targets and dependencies for every stage of the analysis, so GNU Make only reruns a stage when its script or input files have changed. Running `make all` a second time without modifying any inputs or scripts does nothing.

To delete every file created by the pipeline and rerun the analysis from a clean slate, run `make clean` followed by `make all`. The `clean` target removes the downloaded raw CSVs, processed splits, validation summaries, figures, result tables, saved model, and rendered HTML under `analysis/`, while keeping `docs/` intact so GitHub Pages continues serving the published report until the next `make all` replaces it:

```sh
docker compose run --rm analysis-env make clean
docker compose run --rm analysis-env make all
```

To rebuild only the published report in `docs/index.html` (and any upstream outputs whose inputs or scripts changed), run the `publish` target:

```sh
docker compose run --rm analysis-env make publish
```

After `make all` or `make publish` updates `docs/index.html`, commit and push `docs/` so GitHub Pages serves the updated report.

You can also ask Make to build any specific output file directly, such as `docker compose run --rm analysis-env make analysis/food-delivery-time-regression.html`, and Make will run only the stages required to bring that file up to date. The table below summarizes the stages managed by the [`Makefile`](Makefile) and their outputs:

| Stage | Script or tool | Key outputs |
| :--- | :--- | :--- |
| Download raw data (Kaggle v1) | `scripts/download_data.py` (uses `src/download_dataset.py`) | `data/raw/train.csv`, `data/raw/test.csv` |
| Validate raw data | `scripts/validate_data.py` | `data/processed/delivery_train_validated.csv` |
| Split by date (cutoff: Mar 27, 2022) | `scripts/split_data.py` (uses `src/split_by_date.py`) | `data/processed/delivery_{train,test}_split.csv` |
| Clean & engineer features | `scripts/clean_data.py` | `data/processed/delivery_{train,test}_clean.csv` |
| Validate cleaned data (train and test) | `scripts/validate_processed_data.py` (uses `src/target_distribution.py`) | `results/processed_validation_{train,test}.csv` |
| Check correlations (train only) | `scripts/check_correlations.py` (uses `src/correlation_pairs.py`) | `results/correlations_train.csv` |
| Exploratory analysis (train only) | `scripts/exploratory_analysis.py` (uses `src/eda_summary.py`) | Summary CSVs (including `order_hour_summary.csv`) & PNG figures in `results/` |
| Train, tune & evaluate models | `scripts/train_model.py` | Score tables, sample sizes (`model_sample_sizes.csv`), model settings (`model_metadata.csv`) & feature plot in `results/`, `models/delivery_time_model.joblib` |
| Render Quarto report | `quarto render` | `analysis/food-delivery-time-regression.html` |
| Publish report for GitHub Pages | `make publish` | `docs/index.html`, `docs/.nojekyll` |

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
