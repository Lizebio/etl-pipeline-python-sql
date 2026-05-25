"""
extract.py — EXTRACT stage
===========================
Fetches hourly weather data from Open-Meteo API for Dublin, Ireland.
No API key required — Open-Meteo is free and open for non-commercial use.

API docs: https://open-meteo.com/en/docs
Endpoint: https://api.open-meteo.com/v1/forecast (or /archive for historical)

Why Open-Meteo?
  - No auth, no rate limits for reasonable usage
  - Returns clean JSON, easy to parse
  - Historical data goes back to 1940 via /archive endpoint
  - Dublin coords: lat=53.3498, lon=-6.2603
"""

import requests
import json
import logging
from datetime import date, timedelta
from pathlib import Path

logger = logging.getLogger(__name__)

# Dublin, Ireland
LAT = 53.3498
LON = -6.2603

# Variables we want — temperature, wind, precipitation, etc.
HOURLY_VARS = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "windspeed_10m",
    "weathercode",        # WMO code — we decode this in transform
]

DAILY_VARS = [
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_sum",
    "windspeed_10m_max",
    "sunrise",
    "sunset",
]


def fetch_historical(start_date: str, end_date: str) -> dict:
    """
    Pull historical weather data from Open-Meteo archive endpoint.
    start_date / end_date: 'YYYY-MM-DD' strings.

    Returns raw JSON dict from the API.
    """
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude":    LAT,
        "longitude":   LON,
        "start_date":  start_date,
        "end_date":    end_date,
        "hourly":      ",".join(HOURLY_VARS),
        "daily":       ",".join(DAILY_VARS),
        "timezone":    "Europe/Dublin",
    }

    logger.info(f"  Fetching {start_date} → {end_date} from Open-Meteo archive...")
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    data = r.json()
    logger.info(f"  Got {len(data.get('hourly', {}).get('time', []))} hourly records")
    return data


def fetch_forecast(days_ahead: int = 7) -> dict:
    """
    Pull forecast data (next N days) from the forecast endpoint.
    Used in the scheduled GitHub Actions run to append fresh data.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude":    LAT,
        "longitude":   LON,
        "hourly":      ",".join(HOURLY_VARS),
        "daily":       ",".join(DAILY_VARS),
        "forecast_days": days_ahead,
        "timezone":    "Europe/Dublin",
    }

    logger.info(f"  Fetching {days_ahead}-day forecast from Open-Meteo...")
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def save_raw(data: dict, path: Path):
    """Persist raw API response as JSON — useful for debugging / re-processing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    logger.info(f"  Raw data saved → {path}")
