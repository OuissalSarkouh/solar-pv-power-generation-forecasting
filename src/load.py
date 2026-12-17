import pandas as pd
from src.config import COLUMNS, RAW_CSV

def load_raw(path=RAW_CSV, all_columns=False):
    #Return the timestamp, the PV target and the weather columns, with short names.
    # With all_columns=True, return all 210 original columns, for exploration only.
    # Read every column: with `usecols`, pandas would keep the 2 broken lines.
    df = pd.read_csv(path, on_bad_lines="skip", low_memory=False)
    if not all_columns:
        df = df[["timestamp", *COLUMNS]].rename(columns=COLUMNS)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df

if __name__ == "__main__":
    raw = load_raw()
    print(raw.shape)
    print(raw.dtypes)
    print(raw.head())
