# Data dictionary: `pv_hourly.parquet`

One row per hour, from 2025-01-01 00:00 to 2026-01-01 23:00 (8,784 rows), produced by `src/clean.py`.

- **Index:** `timestamp`, local time (UTC+9:30, no daylight saving). Row `12:00` covers 12:00 to 12:55.
- **Values:** hourly averages, except `rain_mm` (last value of the hour).
- **Missing hours:** `NaN`. An hour is missing if a gap longer than 30 minutes touches it.

| Name | Unit | Description | Min | Max | Missing in raw data | Missing hours |
|---|---|---|---|---|---|---|
| `pv_kw` | kW | Total PV active power of the site. **Target.** | 0.0 | 223.4 | 0.1% | 122 (1.4%) |
| `ghi` | W/m² | Global horizontal irradiance: all sunlight on a flat surface | 0.4 | 1239.4 | 5.9% | 515 (5.9%) |
| `dhi` | W/m² | Diffuse horizontal irradiance: sunlight scattered by the sky and clouds | 0.4 | 671.7 | 5.9% | 515 (5.9%) |
| `gti` | W/m² | Global irradiance on a tilted surface, like the panels | 0.7 | 1232.4 | 1.5% | 97 (1.1%) |
| `dti` | W/m² | Diffuse irradiance on a tilted surface | 0.2 | 662.0 | 1.5% | 97 (1.1%) |
| `temp_c` | °C | Air temperature | -2.1 | 43.7 | 5.9% | 515 (5.9%) |
| `humidity` | % | Relative humidity, capped at 100 | 4.3 | 100.0 | 5.9% | 515 (5.9%) |
| `rain_mm` | mm (assumed) | Rain since midnight, at the end of the hour | 0.0 | 23.0 | 5.9% | 515 (5.9%) |
| `wind_dir` | degrees (assumed) | Wind direction. Unreliable (negative values), not used | -11.7 | 86.5 | 5.9% | 515 (5.9%) |

The low raw missing rate of `pv_kw` hides 10 periods when the meter was frozen; cleaning marks them as missing.

## Original column names

| Name | Column in `Alice_Springs_2025.csv` |
|---|---|
| `pv_kw` | `241_DKA_Totals_PV_Active_Power` |
| `ghi` | `101_DKA_WeatherStation_Global_Horizontal_Radiation` |
| `dhi` | `101_DKA_WeatherStation_Diffuse_Horizontal_Radiation` |
| `gti` | `101_DKA_WeatherStation_Radiation_Global_Tilted` |
| `dti` | `101_DKA_WeatherStation_Radiation_Diffuse_Tilted` |
| `temp_c` | `101_DKA_WeatherStation_Weather_Temperature_Celsius` |
| `humidity` | `101_DKA_WeatherStation_Weather_Relative_Humidity` |
| `rain_mm` | `101_DKA_WeatherStation_Weather_Daily_Rainfall` |
| `wind_dir` | `101_DKA_WeatherStation_Wind_Direction` |
