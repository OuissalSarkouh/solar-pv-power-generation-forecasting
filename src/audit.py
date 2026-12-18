import numpy as np
import pandas as pd

from src.config import HOURLY_PARQUET, ISSUE_HOUR, ROOT
from src.features_lags import lags_dayahead, lags_intraday, measured_weather

AUDIT_CSV = ROOT / "reports" / "leakage_audit.csv"
HOUR = pd.Timedelta(hours=1)
DAY = pd.Timedelta(days=1)


def latest_rows_used(function, hourly, targets, max_back=220):
    # For each feature, find the most recent data row it depends on.
    # Method: change one row of the data, recompute, and see which features move.
    # Returns one row per target hour and one column per feature.
    before = function(hourly).loc[targets]
    latest = pd.DataFrame(pd.NaT, index=targets, columns=before.columns, dtype="datetime64[ns]")
    for row in pd.date_range(targets[0] - max_back * HOUR, targets[-1], freq="h"):
        changed = hourly.copy()
        changed.loc[row] += 1000
        after = function(changed).loc[targets]
        moved = ~np.isclose(before, after, atol=1e-6)
        # Rows are tried from oldest to newest, so the last one written is the most recent.
        latest = latest.mask(moved, row)
    return latest


def audit_table():
    # Made-up data is enough: the audit checks which hours are used, not their values.
    index = pd.date_range("2025-03-01", "2025-03-20 23:00", freq="h", name="timestamp")
    columns = pd.read_parquet(HOURLY_PARQUET).columns
    hourly = pd.DataFrame(np.random.default_rng(0).uniform(0, 100, (len(index), len(columns))), index, columns)

    day_d = pd.Timestamp("2025-03-15")
    issue = day_d + ISSUE_HOUR * HOUR
    rows = []

    # Scenario A: the 24 hours of day D+1, all issued at 18:00 on day D.
    tomorrow = pd.date_range(day_d + DAY, periods=24, freq="h")
    for feature, used in latest_rows_used(lags_dayahead, hourly, tomorrow).items():
        latest = used.max()  # the most recent row over the 24 target hours
        days_before = (day_d - latest.normalize()).days
        rows.append({
            "scenario": "A day-ahead",
            "feature": feature,
            "latest_hour_used": "day D" + (f"-{days_before}" if days_before else "") + f", {latest:%H:%M}",
            "forecast_issued_at": f"day D, {ISSUE_HOUR}:00",
            # A row is only complete one hour after it starts.
            "margin_hours": (issue - (latest + HOUR)) / HOUR,
        })

    # Scenario B: hour t, issued at the start of hour t.
    t = pd.DatetimeIndex([day_d + 12 * HOUR])
    for feature, used in latest_rows_used(lags_intraday, hourly, t).items():
        latest = used.iloc[0]
        rows.append({
            "scenario": "B intraday",
            "feature": feature,
            "latest_hour_used": f"t-{int((t[0] - latest) / HOUR)}",
            "forecast_issued_at": "start of hour t",
            "margin_hours": (t[0] - (latest + HOUR)) / HOUR,
        })

    # Scenario C: uses the target hour itself, so it is a benchmark and not a forecast.
    for feature, used in latest_rows_used(measured_weather, hourly, t).items():
        rows.append({
            "scenario": "C nowcast",
            "feature": feature,
            "latest_hour_used": "t" if used.iloc[0] == t[0] else "unexpected",
            "forecast_issued_at": "not a forecast",
            "margin_hours": (t[0] - (used.iloc[0] + HOUR)) / HOUR,
        })

    table = pd.DataFrame(rows)
    table["available_at_issue_time"] = np.where(table["margin_hours"] >= 0, "yes", "NO")
    return table


def hide_future_test(hourly, n_days=40, n_hours=200, seed=0):
    # Second proof, on the real data: delete everything from the issue time on and recompute.
    # If a feature used the future, its value would change and this function would stop with an error.
    rng = np.random.default_rng(seed)
    full_a, full_b = lags_dayahead(hourly), lags_intraday(hourly)
    for day in rng.choice(pd.date_range("2025-01-10", "2025-12-30"), n_days, replace=False):
        day = pd.Timestamp(day)
        past = hourly.copy()
        past.loc[day + ISSUE_HOUR * HOUR:] = np.nan
        tomorrow = pd.date_range(day + DAY, periods=24, freq="h", name="timestamp")
        pd.testing.assert_frame_equal(lags_dayahead(past).loc[tomorrow], full_a.loc[tomorrow], check_freq=False)
    for t in rng.choice(hourly.index[48:], n_hours, replace=False):
        past = hourly.copy()
        past.loc[pd.Timestamp(t):] = np.nan
        pd.testing.assert_series_equal(lags_intraday(past).loc[t], full_b.loc[t])
    return f"OK: {n_days} day-ahead forecasts and {n_hours} intraday hours unchanged when the future is hidden"


if __name__ == "__main__":
    table = audit_table()
    AUDIT_CSV.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(AUDIT_CSV, index=False)
    print(table.to_string(index=False))
    print(hide_future_test(pd.read_parquet(HOURLY_PARQUET)))
    print("saved to", AUDIT_CSV)
