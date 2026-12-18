import pandas as pd

from src.config import HOURLY_PARQUET
from src.load import load_raw


def to_grid(df):
    # Step 1: one row every 5 minutes, with no duplicates and no holes.
    df = df.copy()
    # A few timestamps are a few seconds late (10:45:01); move them to 10:45:00.
    df["timestamp"] = df["timestamp"].dt.round("5min")
    # Some readings are split in two rows with the same time: weather in one, PV in the other.
    # first() takes the first non-empty value of each column, so the two rows merge into one.
    df = df.groupby("timestamp").first()
    # Add an empty row for every missing 5-minute step, so that the time gaps become visible NaN.
    full = pd.date_range(df.index.min(), df.index.max(), freq="5min", name="timestamp")
    return df.reindex(full)


def mask_frozen(df, column="pv_kw", min_run=4):
    # Step 2: a working meter never repeats exactly the same value; a frozen one does.
    # Any run of min_run or more identical values in a row (4 = 20 minutes) becomes NaN.
    df = df.copy()
    values = df[column]
    # Each time the value changes, the run number goes up by one.
    run_id = values.ne(values.shift()).cumsum()
    # Length of the run each row belongs to.
    run_length = values.groupby(run_id).transform("size")
    frozen = (run_length >= min_run) & values.notna()
    df.loc[frozen, column] = float("nan")
    return df


STATION = ["ghi", "dhi", "temp_c", "humidity", "rain_mm", "wind_dir"]


def fix_impossible(df):
    # Step 3: values that cannot be physically true.
    df = df.copy()
    # When the weather station restarts, it writes 0 everywhere for one reading
    # (0 W/m2, 0 degrees C and 0% humidity at the same time). Those readings become NaN.
    # gti and dti come from other sensors and are not affected.
    restart = (df[["ghi", "dhi", "temp_c", "humidity", "wind_dir"]] == 0).all(axis=1)
    df.loc[restart, STATION] = float("nan")
    # A working meter never reads exactly 0 (about -0.5 kW at night): an exact 0 is a lost reading.
    df.loc[df["pv_kw"] == 0, "pv_kw"] = float("nan")
    # At night the inverters draw a little power (about -0.5 kW). The site produces 0.
    df["pv_kw"] = df["pv_kw"].clip(lower=0)
    # Humidity cannot be above 100%; the sensor reads up to 102% when saturated.
    df["humidity"] = df["humidity"].clip(upper=100)
    # Sunlight above 1,500 W/m2 is impossible at ground level.
    df.loc[df["ghi"] > 1500, "ghi"] = float("nan")
    return df


def fill_short_gaps(df, max_gap=6):
    # Step 4: fill gaps of max_gap values or fewer (6 = 30 minutes) by drawing a straight
    # line between the values on each side. Longer gaps stay NaN.
    df = df.copy()
    for column in df.columns:
        missing = df[column].isna()
        # Same trick as in mask_frozen: each run of missing (or present) values gets a number.
        gap_id = missing.ne(missing.shift()).cumsum()
        # Number of missing values in the run each row belongs to.
        gap_length = missing.groupby(gap_id).transform("sum")
        # "inside" only fills between two known values, never at the start or end of the data.
        line = df[column].interpolate(limit_area="inside")
        short = missing & (gap_length <= max_gap)
        df.loc[short, column] = line[short]
    return df


def to_hourly(df):
    # Step 5: one row per hour. Row 12:00 covers the 12 readings from 12:00 to 12:55.
    hourly = df.resample("h").mean()
    # rain_mm is a running total since midnight: keep its value at the end of the hour.
    hourly["rain_mm"] = df["rain_mm"].resample("h").last()
    # An hour with even one reading still missing is not trusted: it becomes NaN.
    complete = df.resample("h").count() == 12
    return hourly.where(complete)


def clean(raw):
    # Runs the cleaning steps in order.
    df = to_grid(raw)
    # Frozen readings must be found before clipping: clipping turns many values into
    # exactly 0, which would look frozen.
    df = mask_frozen(df)
    df = fix_impossible(df)
    df = fill_short_gaps(df)
    return to_hourly(df)


if __name__ == "__main__":
    raw = load_raw()
    hourly = clean(raw)
    HOURLY_PARQUET.parent.mkdir(parents=True, exist_ok=True)
    hourly.to_parquet(HOURLY_PARQUET)
    print("raw rows:", len(raw))
    print("hourly rows:", len(hourly))
    print("missing hours:")
    print(hourly.isna().sum())
    print("saved to", HOURLY_PARQUET)
