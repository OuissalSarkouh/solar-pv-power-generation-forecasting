# Solar PV Power Generation Forecasting with Machine Learning

An supervised machine learning project designed to forecast
photovoltaic power generation using historical production data,
environmental measurements, and time-based features.


## Business Problem

A photovoltaic system operator needs to anticipate how much solar
power will be available over an upcoming period.

The business question addressed by this project is:

> How accurately can we forecast solar PV power generation using
> information available at the time of prediction?

The intended users are PV system operators and energy managers.
The forecasts are intended to support energy planning and the
scheduling of flexible electricity consumption.



The full method is in the project specification PDF.

## Setup

Requires Python 3.11 or later.

1. Clone the repo.
2. Get `Alice_Springs_2025.csv` from your teammate and put it in `data/raw/`. It is too large for GitHub.
3. Create the environment (Windows PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
jupyter lab
```

Paths, column names, split dates and site constants are in `src/config.py`. Import them instead of retyping them.

## Who does what

| Phase | Person A (data, intraday) | Person B (evaluation, day-ahead) |
|---|---|---|
| 1. EDA | `01_eda`: missing data, outliers, frozen readings | `01_eda_patterns`: daily and seasonal patterns, clear vs cloudy days |
| 2. Preparation | `src/load.py`, `src/clean.py`, `02_preprocessing`, data dictionary | `src/evaluate.py`: metrics, daytime filter, split function |
| 3. Features and baselines | PV and weather lags, rolling stats, leakage audit table | Calendar, solar and clear-sky features; `04_baselines` |
| 4. Models | Scenario B (intraday) and C (nowcast) | Scenario A (day-ahead) |
| 5. Evaluation | Error by month and hour, `predict.py` | Clear vs cloudy errors, SHAP, results table |
| Report | Data, features, scenarios B and C | Method, scenario A, conclusions |

Person B does not need to wait for the clean data: solar features need only timestamps,
and the metrics can be tested on made-up numbers.

### The hand-off file

`data/processed/pv_hourly.parquet` connects the two halves. Person A produces it, and it is committed to git.

- Index: `timestamp`, hourly, local time. The row `12:00` is the mean of 12:00 to 12:55.
- Columns: the short names in `src/config.py` (`pv_kw`, `ghi`, `temp_c`, ...).
- Hours that cannot be trusted are `NaN`, not deleted, so that lags stay aligned.

## Working together

- One branch per task (`a/clean-data`, `b/metrics`), merged into `main` by pull request after the other person has read it.
- Only one person edits a given notebook at a time. Notebooks merge badly, so put reusable code in `src/`.
- Run `git pull` on `main` before starting a new branch.
- Nobody looks at test-set scores (November and December) until the final evaluation.

## Issues found in the data and the spec

Checked against the raw CSV. The first four are not in the spec.

1. **Frozen PV readings.** The target is stuck at 194.65 kW, day and night, from 2025-09-27 14:05 to
   2025-10-01 14:10. This is inside the validation set. Set it to `NaN`.
2. **Long weather gap.** Most of the missing weather is one gap of about 21 days from 2025-01-06 18:15.
   Weather lags are unavailable for most of January.
3. **Day-ahead lag leak.** The spec uses "same hour on D" as a feature, but at 18:00 the hours from 18:00 onwards
   have not happened yet. For target hours 18 to 23, use D-1 instead. The same applies to the persistence baseline.
4. **Climatology cannot score the test set.** It averages by (month, hour), but November and December never appear
   in training. Proposed fix: average clear-sky index per hour, multiplied by the clear-sky expectation.
5. **Humidity slightly above 100%** (maximum 102.4). Cap it at 100.

## Decisions to make together

- [ ] Who is Person A and who is Person B
- [ ] Accept the fixes for issues 3 and 4
- [ ] Whether to include the weather-forecast extension (Open-Meteo)
- [ ] Deadlines for each phase
