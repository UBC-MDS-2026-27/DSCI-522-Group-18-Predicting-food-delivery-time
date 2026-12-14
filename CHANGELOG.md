# Changelog

## Fixes from earlier feedback (Milestone 4)

- **TA, Milestone 1 ([#54](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/issues/54)):** The README did not explain how to clone the repository, and it said "Terminal" as if every reader used macOS.
  Added step-by-step clone instructions (open a terminal, copy the HTTPS URL from the repository's **Code** button, run `git clone`, then `cd` into the folder) and named the terminal for each operating system (PowerShell on Windows, Terminal on macOS, a shell on Linux).
  Evidence: [#58](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/58), [`README.md` (L16–L23)](README.md#L16-L23).

- **Peer review (reviewer: `@Jerry-John-Doviavu`, item 2):** `drop_impossible()` in `scripts/train_model.py` dropped courier ages 15 and 50 and ratings 1 and 6 without explaining why those values are invalid, and the report did not state the final modelling sample sizes after filtering.
  Documented why ages 15/50 and ratings 1/6 are corrupted placeholder records in the training data (all other non-missing training ages lie uniformly across 20–39 with 1,553–1,684 orders per year and 0 in 16–19 or 40–49; 27/27 age-15 rows pair exclusively with rating 1.0, 47/47 age-50 rows originally had rating 6.0, and all 74 flagged training rows are simultaneously missing weather, traffic density, and order hour with vehicle condition 3). Saved the before/after row counts (33,968 training: 27,572 fit and 6,396 validation; 11,534 test) and training-only diagnostic counts to `results/model_sample_sizes.csv` and `results/model_metadata.csv`, tracked them in `Makefile`, and read all numbers into the report via inline Python code and Table 4.
  Evidence: [#96](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/96), [`scripts/train_model.py` (L67–L202, L424–L437)](scripts/train_model.py#L67-L202), [`analysis/food-delivery-time-regression.qmd` (L260–L266)](analysis/food-delivery-time-regression.qmd#L260-L266), [`Makefile` (L26–L31)](Makefile#L26-L31).

- **Peer review (reviewer: `@Jerry-John-Doviavu`, item 3):** The report did not document how permutation importance for Figure 7 was computed (`save_importance()` sampled 2,000 test orders, ran 5 repeats, and used a random seed).
  Extracted the permutation importance parameters as named constants in `scripts/train_model.py`, saved them to `results/model_metadata.csv`, and documented the sampling size (2,000 held-out test orders), repeat count (5), random seed (0), scoring metric (`neg_mean_absolute_error`), and top 8 features displayed in both the Results prose and Figure 7 caption via inline Python code.
  Evidence: [#97](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/97), [`scripts/train_model.py` (L47–L49, L204–L249)](scripts/train_model.py#L204-L249), [`analysis/food-delivery-time-regression.qmd` (L297–L299)](analysis/food-delivery-time-regression.qmd#L297-L299).

- **Peer review (reviewer: `@JerryZeng1220`, item 3):** The report treated all predictors as available at dispatch without examining whether inputs such as road traffic density and weather were only observed during delivery, or who would use the model and what it adds beyond existing delivery-app estimates.
  Revised the opening of the Models section so it no longer assumes all 13 inputs are known pre-delivery, and added a Discussion paragraph addressing intended users (platform ETA and dispatch engineering teams), what an interpretable non-linear model adds beyond a linear regression baseline fitted on the same 13 inputs alongside existing routing and ML pipelines, and the distinction between pre-checkout inputs, dispatch-time courier/batching inputs, and potentially post-hoc `Road_traffic_density` and `Weatherconditions` logs.
  Evidence: [#98](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/98), [`analysis/food-delivery-time-regression.qmd` (L258, L309)](analysis/food-delivery-time-regression.qmd#L258-L309).

- **Peer review (reviewer: `@JerryZeng1220`, item 2):** Figure 5 had an unexplained gap from 00:00 to 08:00, and the accompanying text described the sharpest increase as occurring from 11:00 to 14:00 rather than from 10:00 to 11:00.
  Updated `scripts/exploratory_analysis.py` to save `results/order_hour_summary.csv` (tracked in `Makefile`) and plot Figure 5 chronologically across active service hours (`08:00–00:00`) with a subtitle noting that no orders are recorded between `00:01` and `08:09`. Updated the Figure 5 caption and report text using inline Python code to explain the overnight operating gap and accurately state that the sharpest jump is an 8-minute increase from 10:00 (19 min) to 11:00 (27 min), remaining elevated at 27–28 minutes from 11:00 to 14:00.
  Evidence: [#99](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/99), [`scripts/exploratory_analysis.py` (L243–L313)](scripts/exploratory_analysis.py#L243-L313), [`analysis/food-delivery-time-regression.qmd` (L248–L250)](analysis/food-delivery-time-regression.qmd#L248-L250), [`Makefile` (L14–L18)](Makefile#L14-L18).

- **Peer review (reviewer: `@hans102938`, item 1):** Code showed in the rendered report, including the setup code on the first page and the `pd.read_csv(...)` lines above Tables 1–3, which interrupted reading.
  Set `echo: false` for every cell in `_quarto.yml`, so the report shows only the output of the code.
  Evidence: [#111](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/111), [`_quarto.yml`](_quarto.yml).

- **Peer review (reviewer: `@hans102938`, item 2):** Tables 1–3 used raw variable names such as `target`, `dist_km`, `Age` and `dow`, and the day-of-week coding was not explained.
  Replaced the variable names with readable labels (e.g. "Delivery time (minutes)", "Distance (km)", "Courier age (years)") and explained the day-of-week coding in its label ("Day of week (0 = Monday, 6 = Sunday)").
  Evidence: [#111](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/111), [`analysis/food-delivery-time-regression.qmd`](analysis/food-delivery-time-regression.qmd).


- **Peer review (reviewer: `@Jerry-John-Doviavu`, item 4):** The report listed the authors without affiliations.
  Added "Master of Data Science, University of British Columbia" as the affiliation for each author in the report's front matter.
  Evidence: [#115](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/115), [`analysis/food-delivery-time-regression.qmd` (L3–L15)](analysis/food-delivery-time-regression.qmd#L3-L15).

- **Peer review (reviewer: `@JerryZeng1220`, item 1):** README Step 2 did not explain how to check whether `~/.ssh/id_ed25519.pub` and `~/.gitconfig` exist, or how to create them if they are missing.
  Added commands to check for both files, `ssh-keygen` to create the SSH key, and `git config --global` commands that create `~/.gitconfig`.
  Evidence: [#115](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/115), [`README.md` (L27–L51)](README.md#L27-L51).

- **Peer review (reviewer: `@Jerry-John-Doviavu`, item 1):** CONTRIBUTING.md told contributors to rerun the analysis with `quarto render`, which only re-renders the report from existing outputs.
  Changed the command to `make all`, which reruns the whole pipeline from downloading the data to rendering the report.
  Evidence: [#119](https://github.com/UBC-MDS-2026-27/DSCI-522-Group-18-Predicting-food-delivery-time/pull/119), [`CONTRIBUTING.md` (L140–L144)](CONTRIBUTING.md#L140-L144).
