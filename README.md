# Solar PV Power Generation Forecasting with Machine Learning

A supervised machine learning project that forecasts the hourly power output (kW) of the solar
photovoltaic (PV) site at the DKA Solar Centre in Alice Springs, Australia. It uses past production,
past weather measurements, and calendar and solar-position features.

**Team:** Ouissal and Rim

**Status:** in progress. The project structure is ready; data preparation is next. Results will be added here.

## Business problem

PV system operators and energy managers need to know how much solar power will be available in the
coming hours and the next day, so they can plan energy use, schedule battery charging and move
flexible loads into high-production hours.

> How accurately can we forecast solar PV power generation using information available at the time of prediction?

## Forecasting scenarios

| Scenario | Forecast | Issued | Role |
|---|---|---|---|
| A. Day-ahead | 24 hourly values for the next day | 18:00 the day before | Main |
| B. Intraday | The next hour | Every hour | Secondary |
| C. Nowcast | The same hour, using measured weather | Not a forecast | Shows how much weather alone explains |

## Dataset

`Alice_Springs_2025.csv` contains 105,391 readable rows and 210 columns at a 5-minute step, from
2025-01-01 to 2026-01-01, in local time (UTC+9:30). The file is 213 MB, too large for GitHub, so it is not
in this repository.

We keep the target, `241_DKA_Totals_PV_Active_Power`, and eight weather-station columns. Individual meters,
site demand, grid and battery columns are excluded because they would reveal the answer to the model.

### Known data issues

| Issue | Treatment |
|---|---|
| PV meter frozen in 10 periods: the longest from 2025-09-27 14:05 to 2025-10-01 14:10 (stuck at 194.65 kW), and outages on 2025-11-21 and 2025-12-19 | Any 4 or more identical readings in a row are set to missing |
| About 21 days without most weather measurements, from 2025-01-06 18:15 | Leave as missing |
| 2 malformed lines and 23 empty columns | Drop |
| Slightly negative PV at night | Set to 0 |
| Humidity slightly above 100% (maximum 102.4) | Cap at 100 |
| 6 weather-station restarts, where every station value reads exactly 0 | Set to missing |
| 6 isolated PV readings of exactly 0 (lost readings; a working meter never reads exactly 0) | Set to missing |

## Method

1. **Prepare:** clean the data, fill gaps of 30 minutes or less, and average to hourly values.
2. **Build features:** calendar, solar position, clear-sky irradiance, and past PV and weather values.
3. **Set baselines:** persistence, climatology and smart persistence.
4. **Train models:** Ridge/Lasso, Random Forest, and XGBoost/LightGBM.
5. **Evaluate:** score daytime hours only, then explain the results with SHAP.

### Data split

The split is chronological, with no shuffling.

| Set | Period | Use |
|---|---|---|
| Train | January to August 2025 | Fit the models |
| Validation | September to October 2025 | Tune and select |
| Test | November to December 2025 | Final evaluation, used once |

### Preventing data leakage

- Every feature uses only information known when the forecast is issued.
- For day-ahead forecasts, target hours 18 to 23 cannot use the same hour on the issue day, because it has
  not happened yet. They use the day before instead.
- Scalers and imputers are fitted on the training period only.

### Metrics and targets

We report MAE, RMSE, nRMSE, R², daily energy error and forecast skill (`1 - RMSE_model / RMSE_persistence`).

- **Day-ahead:** skill of at least 20% over the same hour on the previous day.
- **Intraday:** skill above 0% over 1-hour persistence.

## Project structure

```text
├── data/
│   ├── raw/            original CSV (not in git)
│   └── processed/      clean hourly dataset
├── notebooks/          analysis, from exploration to evaluation
├── src/                reusable code; config.py holds the shared settings
├── models/             trained models (not in git)
├── reports/figures/    plots for the report
└── requirements.txt    Python packages
```

## Getting started

Requires Python 3.11 or later. These commands are for Windows PowerShell.

```powershell
git clone https://github.com/OuissalSarkouh/solar-pv-power-generation-forecasting.git
cd solar-pv-power-generation-forecasting
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Then put `Alice_Springs_2025.csv` in `data/raw/` and start Jupyter with `jupyter lab`.

## Who does what

| Phase | Person A: Ouissal (data, intraday) | Person B: Rim (evaluation, day-ahead) |
|---|---|---|
| 1. Exploration | `01_eda`: missing data, outliers, frozen readings | `01_eda_patterns`: daily and seasonal patterns, clear and cloudy days |
| 2. Preparation | `load.py`, `clean.py`, `02_preprocessing`, data dictionary | `evaluate.py`: metrics, daytime filter, data split |
| 3. Features and baselines | Past PV and weather values, rolling statistics, leakage audit table | Calendar, solar and clear-sky features, `04_baselines` |
| 4. Models | Scenarios B and C | Scenario A |
| 5. Evaluation | Errors by month and hour, `predict.py` | Clear and cloudy day errors, SHAP, results table |
| 6. Report | Data, features, scenarios B and C | Method, scenario A, conclusions |

Rim's part can start before the clean data is ready: solar features need only timestamps, and the metrics can be
tested on made-up numbers.

### Shared data file

Ouissal produces `data/processed/pv_hourly.parquet`, and both parts use it.

- **Index:** `timestamp`, hourly, local time. The row `12:00` is the average of 12:00 to 12:55.
- **Columns:** the short names defined in `src/config.py`, such as `pv_kw`, `ghi` and `temp_c`.
- **Missing hours:** kept as `NaN`, not deleted, so that past values stay aligned.

### Working together

- Each person works on their own branch and merges into `main` through a pull request that the other reviews.
- Merge after each phase, not only at the end, and run `git pull origin main` regularly.
- Only one person edits a given notebook at a time. Reusable code goes in `src/`.
- Nobody looks at test-set scores before the final evaluation.

### Open decisions

- [ ] Climatology baseline: averages by month and hour cannot cover November and December, which are not in the
      training data. Proposal: use the average clear-sky index per hour, multiplied by the clear-sky expectation.
- [ ] Whether to add historical weather forecasts (Open-Meteo) for the day-ahead model
- [ ] Deadline for each phase

## Limitations

- With one year of data, each season is seen only once, and the test months never appear in training.
- The dataset contains no weather forecasts, which limits day-ahead accuracy on cloudy days.
- The installed capacity is unknown, so nRMSE uses the highest observed output (about 230 kW).
