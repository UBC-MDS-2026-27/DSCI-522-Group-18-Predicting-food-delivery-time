# Predicting Delivery Time for Online Food Orders

**Authors:** Steven Mou, Owen Lin, Rachel Lee, Shravan Chandra

## Summary

In this project, we examine whether food delivery time can be predicted from order details and external conditions. Using a tuned decision tree, we predicted delivery times on held-out orders with a Mean Absolute Error (MAE) of 3.37 minutes with an R² of 0.80 compared to a linear regression baseline with MAE 4.77 minutes with an R² of 0.60. Using permutation importance, we find that weather and traffic density were the most important inputs to our delivery time model, followed by distance and courier rating. This suggests delivery platforms could improve delivery time estimates by adjusting for weather and traffic, and a consumer at home should be prepared to wait a little longer for orders on days with cloudy or foggy weather and/or poor traffic conditions.

## How to run the analysis

### Clone the repository

Install [Git](https://git-scm.com/install). On the project’s GitHub page, select **Code**, choose **HTTPS**, and copy the repository URL. Open a command-line shell (PowerShell on Windows, Terminal on macOS, or your usual shell on Linux). From the folder where you want to keep the project, paste the URL after `git clone` and then enter the new project folder.

```sh
git clone https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time.git
cd DSCI-522-Group-18-Predicting-food-delivery-time
```

Run the remaining commands from that folder.

### Run with Docker Compose

Install and start [Docker Desktop](https://www.docker.com/products/docker-desktop/), which includes Docker Compose. The project image supplies Quarto, uv, and the Python environment from [`uv.lock`](uv.lock).

1. Check that `~/.ssh/id_ed25519.pub` is a file. If you need a key, run the following command and press Enter at each prompt to accept the defaults. Docker mounts this public key. If you run the container before creating the key, Docker can create a directory at that path. Remove the empty directory before generating the key.

   ```sh
   ssh-keygen -t ed25519
   ```

   Compose also mounts `~/.gitconfig`. If the file is missing, create an empty file at that path before starting the container. On Windows, `~` here means your user profile folder.

2. Download the project image from Docker Hub. Docker Compose reads the image tag from `docker-compose.yml`.

   ```sh
   docker compose pull
   ```

3. Run the whole analysis and render the report. The [`run_analysis.sh`](run_analysis.sh) script runs every step below in order inside one container. It needs internet access to download the data from Kaggle, but not a Kaggle account or API token, and it stops at the first step that fails.

   ```sh
   docker compose run --rm analysis-env bash run_analysis.sh
   ```

   When it finishes, open `analysis/food-delivery-time-regression.html` in a web browser to read the report. The container is removed when the command finishes, and all the files that the scripts write stay in your project folder.

#### Run each step separately

You can also run the scripts one at a time, for example to rerun a single step or to see what each one does. These are the same commands that `run_analysis.sh` runs, in the same order. Run them after steps 1 and 2 above, in this order, because each script reads the files that the previous one saved.

1. Download the raw data. This script downloads version 1 of the public Food Delivery Dataset from Kaggle and saves its original CSV files in `data/raw/`.

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/download_data.py --dataset gauravmalik26/food-delivery-dataset/versions/1 --output-dir data/raw
   ```

2. Split the orders by date. Orders placed before March 27, 2022 become the training set, and later orders become the test set.

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/split_data.py --input data/raw/train.csv --train-output data/processed/delivery_train_split.csv --test-output data/processed/delivery_test_split.csv
   ```

3. Clean both sets. This script standardizes the columns, derives the delivery distance, order hour and day of the week, and saves the cleaned training and test CSVs.

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/clean_data.py --train-input data/processed/delivery_train_split.csv --test-input data/processed/delivery_test_split.csv --train-output data/processed/delivery_train_clean.csv --test-output data/processed/delivery_test_clean.csv
   ```

4. Explore the training data. This script saves the report's summary tables as CSV files and its exploratory figures as PNG files in `results/`. It uses only the training set.

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/exploratory_analysis.py --input data/processed/delivery_train_clean.csv --output-dir results --seed 522
   ```

5. Train and evaluate the models. This script compares the models on a validation week, tunes the decision tree, scores every model on the test set, and saves the result tables and the feature importance figure in `results/`. It also saves the tuned model to `models/delivery_time_model.joblib`.

   ```sh
   docker compose run --rm analysis-env uv run --locked python scripts/train_model.py --train-input data/processed/delivery_train_clean.csv --test-input data/processed/delivery_test_clean.csv --output-dir results --model-output models/delivery_time_model.joblib --seed 0
   ```

6. Render the report. Quarto reads the saved tables and figures from `results/` and writes `analysis/food-delivery-time-regression.html`, which you can open in a web browser.

   ```sh
   docker compose run --rm analysis-env uv run --locked quarto render
   ```

Each command starts a new container and removes it when the command finishes, so you do not need to stop anything afterwards.

## Contributing and community guidelines

- [Contributing guidelines](CONTRIBUTING.md): how to report issues and suggest changes
- [Code of conduct](CODE_OF_CONDUCT.md): expected behaviour in this project

## Licenses

- Report and other non-code materials: CC BY-NC-ND 4.0
- Code: MIT
- [Food Delivery Dataset](https://www.kaggle.com/datasets/gauravmalik26/food-delivery-dataset) (Gaurav Malik): Kaggle lists the license as "Other (specified in description)", but the description does not state any terms. We use it only for non-commercial, educational purposes.

Full license terms can be viewed [here](LICENSE.md).

## Limitations

- The original source of the Food Delivery Dataset is not documented; it may be partly or fully synthetic.
- 91 rows have impossible values (courier age 15 or 50, rating 1 or 6 on a 1-5 scale). They are kept in the cleaned data so they can be examined, and are removed before modeling.
- The data covers a short period (February to April 2022, with gaps from 19-28 February and on 22 March).

## AI use statement

Code is written by a human team member with AI assistance during debugging. Ultimately, all decisions regarding what code to use were also made by a human team member. Claude was used to correct grammar during writing. No AI instruction files were used. Example prompts are as follows:

Grammar:
> Given the following sentence, are there any errors in grammar? Identify where but make no changes to the writing. "sentence"

Debugging:
> Why is this code giving a "[error message]" error? "code"

@shravnchandr: I used Claude Code (Opus 5.5) to assist with implementing and integrating the data downloading, cleaning, and splitting code into Quarto, cross-checking outputs against project requirements, and debugging errors.

Example prompts *(no instruction file like `CLAUDE.md` was used)*:

> Why does the report fail to render on Windows? Make no code changes.

> Cross-check the numbers and metrics in the Quarto report against the script outputs.

## Rendered report

[Read the published report on GitHub Pages](https://ubc-mds-2026-27.github.io/DSCI-522-Group-18-Predicting-food-delivery-time/).
