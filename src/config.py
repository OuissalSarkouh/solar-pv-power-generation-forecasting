"""Constants shared by every module and notebook. Change them only by agreement."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = ROOT / "data" / "raw" / "Alice_Springs_2025.csv"
HOURLY_PARQUET = ROOT / "data" / "processed" / "pv_hourly.parquet"
FIGURES = ROOT / "reports" / "figures"
MODELS = ROOT / "models"

# Site
LAT, LON, TZ = -23.76, 133.87, "Australia/Darwin"  # ACST, UTC+9:30, no DST
CAPACITY_KW = 230.0  # max observed, not the true installed capacity

# Raw column name -> name used in pv_hourly.parquet
COLUMNS = {
    "241_DKA_Totals_PV_Active_Power": "pv_kw",
    "101_DKA_WeatherStation_Global_Horizontal_Radiation": "ghi",
    "101_DKA_WeatherStation_Diffuse_Horizontal_Radiation": "dhi",
    "101_DKA_WeatherStation_Radiation_Global_Tilted": "gti",
    "101_DKA_WeatherStation_Radiation_Diffuse_Tilted": "dti",
    "101_DKA_WeatherStation_Weather_Temperature_Celsius": "temp_c",
    "101_DKA_WeatherStation_Weather_Relative_Humidity": "humidity",
    "101_DKA_WeatherStation_Weather_Daily_Rainfall": "rain_mm",
    "101_DKA_WeatherStation_Wind_Direction": "wind_dir",
}
TARGET = "pv_kw"

# Chronological split (end dates are inclusive)
TRAIN = ("2025-01-01", "2025-08-31")
VALID = ("2025-09-01", "2025-10-31")
TEST = ("2025-11-01", "2025-12-31")  # used once, at the very end

ISSUE_HOUR = 18  # day-ahead forecast issued at 18:00 on day D
SEED = 42
