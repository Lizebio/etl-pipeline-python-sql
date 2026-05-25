"""
transform.py — TRANSFORM stage
================================
Takes the raw Open-Meteo JSON and produces two clean DataFrames:
  - hourly_df  : one row per hour, typed and enriched
  - daily_df   : one row per day, aggregated + derived columns

Key transformations:
  1. Parse ISO timestamps → proper datetime objects
  2. Decode WMO weather codes → human-readable descriptions
  3. Derive columns: season, is_weekend, feels_like (wind chill approximation)
  4. Flag data quality issues (nulls, out-of-range values)
  5. Build the daily summary (if only hourly was fetched)
"""

import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

# WMO Weather Interpretation Codes
# https://open-meteo.com/en/docs#weathervariables
WMO_CODES = {
    0:  "Clear sky",
    1:  "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Icy fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain",   63: "Moderate rain",   65: "Heavy rain",
    71: "Slight snow",   73: "Moderate snow",   75: "Heavy snow",
    80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
    95: "Thunderstorm",
    96: "Thunderstorm + slight hail", 99: "Thunderstorm + heavy hail",
}

def decode_wmo(code) -> str:
    if pd.isna(code):
        return "Unknown"
    return WMO_CODES.get(int(code), f"Code {int(code)}")

def get_season(month: int) -> str:
    # Irish meteorological seasons (slightly different from astronomical)
    if month in (12, 1, 2):  return "Winter"
    if month in (3, 4, 5):   return "Spring"
    if month in (6, 7, 8):   return "Summer"
    return "Autumn"

def wind_chill(temp_c: float, wind_kph: float) -> float:
    """
    Simplified wind chill index (valid when temp <= 10°C and wind > 4.8 kph).
    Formula from Environment Canada.
    Not perfect but gives a more human-relevant "feels like" number.
    """
    if temp_c > 10 or wind_kph < 4.8:
        return temp_c
    v16 = wind_kph ** 0.16
    return round(13.12 + 0.6215 * temp_c - 11.37 * v16 + 0.3965 * temp_c * v16, 1)


def transform_hourly(raw: dict) -> pd.DataFrame:
    """
    Build clean hourly DataFrame from raw Open-Meteo JSON.
    """
    hourly = raw.get("hourly", {})
    if not hourly:
        raise ValueError("No hourly data in raw response")

    df = pd.DataFrame(hourly)

    # Parse timestamp
    df["time"] = pd.to_datetime(df["time"])
    df.rename(columns={"time": "datetime"}, inplace=True)

    # Derived time columns
    df["date"]       = df["datetime"].dt.date
    df["hour"]       = df["datetime"].dt.hour
    df["month"]      = df["datetime"].dt.month
    df["year"]       = df["datetime"].dt.year
    df["day_of_week"]= df["datetime"].dt.day_name()
    df["is_weekend"] = df["datetime"].dt.weekday >= 5
    df["season"]     = df["month"].apply(get_season)

    # Decode weather code
    if "weathercode" in df.columns:
        df["weather_description"] = df["weathercode"].apply(decode_wmo)

    # Feels-like temperature
    if "temperature_2m" in df.columns and "windspeed_10m" in df.columns:
        df["feels_like_c"] = df.apply(
            lambda r: wind_chill(r["temperature_2m"], r["windspeed_10m"])
            if pd.notna(r["temperature_2m"]) and pd.notna(r["windspeed_10m"])
            else np.nan,
            axis=1
        )

    # Basic data quality check — log any suspicious values
    null_counts = df.isnull().sum()
    if null_counts.any():
        logger.warning(f"  Null values found:\n{null_counts[null_counts > 0]}")

    if "temperature_2m" in df.columns:
        out_of_range = df[(df["temperature_2m"] < -20) | (df["temperature_2m"] > 45)]
        if len(out_of_range):
            logger.warning(f"  {len(out_of_range)} temperature readings out of plausible range")

    logger.info(f"  Hourly transform done: {len(df)} rows, {len(df.columns)} columns")
    return df


def transform_daily(raw: dict, hourly_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Build clean daily DataFrame.
    Prefers the API's daily summary if present; falls back to aggregating hourly.
    """
    daily_raw = raw.get("daily", {})

    if daily_raw and "time" in daily_raw:
        df = pd.DataFrame(daily_raw)
        df["time"] = pd.to_datetime(df["time"])
        df.rename(columns={"time": "date"}, inplace=True)

        # Derived
        df["month"]      = df["date"].dt.month
        df["year"]       = df["date"].dt.year
        df["day_of_week"]= df["date"].dt.day_name()
        df["is_weekend"] = df["date"].dt.weekday >= 5
        df["season"]     = df["month"].apply(get_season)

        # Temperature range
        if "temperature_2m_max" in df.columns and "temperature_2m_min" in df.columns:
            df["temp_range_c"] = df["temperature_2m_max"] - df["temperature_2m_min"]

        logger.info(f"  Daily transform done (from API): {len(df)} rows")
        return df

    # Fallback: aggregate hourly → daily
    if hourly_df is not None:
        logger.info("  No daily API data — aggregating from hourly...")
        df = hourly_df.groupby("date").agg(
            temp_max  = ("temperature_2m", "max"),
            temp_min  = ("temperature_2m", "min"),
            temp_mean = ("temperature_2m", "mean"),
            precip    = ("precipitation",  "sum"),
            wind_max  = ("windspeed_10m",  "max"),
        ).reset_index()
        df["temp_range_c"] = df["temp_max"] - df["temp_min"]
        df["date"] = pd.to_datetime(df["date"])
        df["month"] = df["date"].dt.month
        df["year"]  = df["date"].dt.year
        df["season"]= df["month"].apply(get_season)
        return df

    raise ValueError("No daily data available and no hourly_df to aggregate from")
