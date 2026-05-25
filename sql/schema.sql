-- ============================================================
-- schema.sql — Weather Dublin ETL Database
-- ============================================================
-- Standard SQL (SQLite + PostgreSQL compatible)
-- Run once to initialise the schema.
-- ============================================================

CREATE TABLE IF NOT EXISTS weather_hourly (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    datetime             TEXT    NOT NULL UNIQUE,   -- ISO 8601: '2024-03-15T14:00'
    date                 TEXT    NOT NULL,           -- '2024-03-15'
    hour                 INTEGER NOT NULL,           -- 0-23
    year                 INTEGER NOT NULL,
    month                INTEGER NOT NULL,           -- 1-12
    day_of_week          TEXT,                       -- 'Monday' ... 'Sunday'
    is_weekend           INTEGER,                    -- 0=weekday, 1=weekend
    season               TEXT,                       -- 'Winter'|'Spring'|'Summer'|'Autumn'
    temperature_2m       REAL,                       -- °C at 2m height
    feels_like_c         REAL,                       -- °C wind chill adjusted
    relative_humidity_2m REAL,                       -- %
    precipitation        REAL,                       -- mm
    windspeed_10m        REAL,                       -- km/h at 10m
    weathercode          INTEGER,                    -- WMO weather code
    weather_description  TEXT,                       -- decoded WMO label
    loaded_at            TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS weather_daily (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    date                TEXT    NOT NULL UNIQUE,
    year                INTEGER NOT NULL,
    month               INTEGER NOT NULL,
    day_of_week         TEXT,
    is_weekend          INTEGER,
    season              TEXT,
    temperature_2m_max  REAL,   -- °C
    temperature_2m_min  REAL,   -- °C
    temp_range_c        REAL,   -- daily temperature swing
    precipitation_sum   REAL,   -- mm (total for day)
    windspeed_10m_max   REAL,   -- km/h
    sunrise             TEXT,   -- 'HH:MM'
    sunset              TEXT,   -- 'HH:MM'
    loaded_at           TEXT DEFAULT (datetime('now'))
);

-- Audit log — one row per pipeline run
CREATE TABLE IF NOT EXISTS etl_runs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_at        TEXT    NOT NULL DEFAULT (datetime('now')),
    source        TEXT,           -- 'historical' | 'forecast'
    date_from     TEXT,
    date_to       TEXT,
    rows_hourly   INTEGER,
    rows_daily    INTEGER,
    status        TEXT,           -- 'success' | 'error'
    error_message TEXT
);

-- Performance indexes
CREATE INDEX IF NOT EXISTS idx_hourly_date    ON weather_hourly(date);
CREATE INDEX IF NOT EXISTS idx_hourly_month   ON weather_hourly(month, year);
CREATE INDEX IF NOT EXISTS idx_hourly_season  ON weather_hourly(season);
CREATE INDEX IF NOT EXISTS idx_daily_date     ON weather_daily(date);
CREATE INDEX IF NOT EXISTS idx_daily_month    ON weather_daily(month, year);
