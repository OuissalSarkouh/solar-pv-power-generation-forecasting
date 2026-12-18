import pandas as pd

# Weather columns used as past values. wind_dir is left out: it has many impossible negative values.
WEATHER = ["ghi", "gti", "dhi", "temp_c", "humidity", "rain_mm"]


def lags_intraday(hourly):
    # Scenario B: forecast hour t, issued at the start of hour t.
    # Row t-1 (the hour that just ended) is the most recent value we are allowed to use.
    pv = hourly["pv_kw"]
    features = pd.DataFrame(index=hourly.index)
    for lag in [1, 2, 3, 24]:
        features[f"pv_lag_{lag}h"] = pv.shift(lag)
    # shift(1) first, so that the rolling window ends at t-1 and never includes hour t itself.
    past = pv.shift(1)
    for window in [3, 24]:
        features[f"pv_mean_{window}h"] = past.rolling(window).mean()
        features[f"pv_std_{window}h"] = past.rolling(window).std()
    for column in WEATHER:
        features[f"{column}_lag_1h"] = hourly[column].shift(1)
    return features


def lags_dayahead(hourly):
    # Scenario A: forecast the 24 hours of day D+1, issued at 18:00 on day D.
    # Row 17:00 of day D (17:00 to 17:55) is the most recent value we are allowed to use.

    # Add the 24 hours after the last data row, so that predict.py can forecast tomorrow.
    index = pd.date_range(hourly.index[0], hourly.index[-1] + pd.Timedelta(hours=24), freq="h", name="timestamp")
    data = hourly.reindex(index)
    # Target hours 18 to 23: the same hour on day D has not happened yet at 18:00.
    late = pd.Series(index.hour >= 18, index=index)
    features = pd.DataFrame(index=index)

    def same_hour(series, days_back):
        # Same hour, days_back days before the target day; one more day back for late hours.
        return series.shift(24 * days_back).where(~late, series.shift(24 * (days_back + 1)))

    pv = data["pv_kw"]
    features["pv_same_hour_latest"] = same_hour(pv, 1)
    features["pv_same_hour_previous"] = same_hour(pv, 2)
    # Same hour one week before day D. Already old enough for every target hour.
    features["pv_same_hour_week"] = pv.shift(24 * 8)
    for column in WEATHER:
        features[f"{column}_same_hour_latest"] = same_hour(data[column], 1)

    # Summaries of day D, computed at row 17:00 and copied to the 24 target hours of day D+1.
    at_17 = pd.DataFrame({
        "pv_mean_3h_at_issue": pv.rolling(3).mean(),     # 15:00, 16:00 and 17:00
        "pv_std_3h_at_issue": pv.rolling(3).std(),
        "pv_mean_24h_at_issue": pv.rolling(24).mean(),   # 18:00 on D-1 to 17:00 on D
        "pv_std_24h_at_issue": pv.rolling(24).std(),
        "pv_energy_at_issue": pv.rolling(18).sum(),      # kWh produced on D, 00:00 to 17:00
        "ghi_mean_24h_at_issue": data["ghi"].rolling(24).mean(),
    })
    issue_row = index.normalize() - pd.Timedelta(days=1) + pd.Timedelta(hours=17)
    for column in at_17:
        features[column] = at_17[column].reindex(issue_row).to_numpy()
    return features


def measured_weather(hourly):
    # Scenario C only (nowcast): weather measured during the target hour itself.
    # Not allowed in scenarios A and B, because it is not known in advance.
    return hourly[["ghi", "gti", "temp_c"]].add_suffix("_now")


if __name__ == "__main__":
    from src.config import HOURLY_PARQUET

    hourly = pd.read_parquet(HOURLY_PARQUET)
    for name, function in [("intraday", lags_intraday), ("day-ahead", lags_dayahead), ("nowcast", measured_weather)]:
        features = function(hourly)
        print(f"{name}: {features.shape[0]} rows, {features.shape[1]} features")
        print("  ", ", ".join(features.columns))
