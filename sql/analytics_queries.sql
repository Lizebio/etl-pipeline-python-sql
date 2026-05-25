-- ============================================================
-- analytics_queries.sql — Example Analytical Queries
-- ============================================================
-- Run these against weather_dublin.db after the ETL pipeline.
-- All queries use standard SQL — work on both SQLite and PostgreSQL.
-- ============================================================


-- ── 1. Monthly Temperature Summary ────────────────────────────────────────
-- How does temperature vary month-to-month? (useful for seasonal planning)

SELECT
    year,
    month,
    ROUND(AVG(temperature_2m_max), 1)  AS avg_daily_max_c,
    ROUND(AVG(temperature_2m_min), 1)  AS avg_daily_min_c,
    ROUND(AVG(temp_range_c),       1)  AS avg_temp_range_c,
    ROUND(SUM(precipitation_sum),  1)  AS total_rainfall_mm,
    COUNT(*)                           AS days_in_sample
FROM weather_daily
GROUP BY year, month
ORDER BY year, month;


-- ── 2. Rainiest Days (top 10) ─────────────────────────────────────────────
-- Which days had the most rainfall? Useful for event planning / flood risk.

SELECT
    date,
    day_of_week,
    season,
    ROUND(precipitation_sum, 1) AS rainfall_mm,
    ROUND(temperature_2m_max, 1) AS max_temp_c,
    ROUND(windspeed_10m_max,  1) AS max_wind_kph
FROM weather_daily
ORDER BY precipitation_sum DESC
LIMIT 10;


-- ── 3. Season Comparison ──────────────────────────────────────────────────
-- Is Dublin's "summer" noticeably warmer? (spoiler: not by much)

SELECT
    season,
    COUNT(*)                             AS total_days,
    ROUND(AVG(temperature_2m_max), 1)   AS avg_max_c,
    ROUND(AVG(temperature_2m_min), 1)   AS avg_min_c,
    ROUND(AVG(precipitation_sum),  2)   AS avg_daily_rain_mm,
    ROUND(AVG(windspeed_10m_max),  1)   AS avg_max_wind_kph,
    ROUND(SUM(precipitation_sum),  0)   AS total_rain_mm
FROM weather_daily
GROUP BY season
ORDER BY avg_max_c DESC;


-- ── 4. Coldest Mornings ───────────────────────────────────────────────────
-- Hours between 06:00-09:00 with lowest feels-like temperature.
-- Relevant for commuters in Dublin.

SELECT
    datetime,
    date,
    hour,
    day_of_week,
    ROUND(temperature_2m, 1)  AS temp_c,
    ROUND(feels_like_c,   1)  AS feels_like_c,
    ROUND(windspeed_10m,  1)  AS wind_kph,
    weather_description
FROM weather_hourly
WHERE hour BETWEEN 6 AND 9
ORDER BY feels_like_c ASC
LIMIT 20;


-- ── 5. Weekend vs Weekday Weather ─────────────────────────────────────────
-- Purely for fun — does Dublin's weather "cooperate" on weekends?

SELECT
    CASE WHEN is_weekend = 1 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*)                              AS days,
    ROUND(AVG(temperature_2m_max),  1)   AS avg_max_c,
    ROUND(AVG(precipitation_sum),   2)   AS avg_rain_mm,
    ROUND(AVG(windspeed_10m_max),   1)   AS avg_max_wind_kph
FROM weather_daily
GROUP BY is_weekend;


-- ── 6. Hourly Pattern by Season ───────────────────────────────────────────
-- At what hour does each season tend to peak in temperature?
-- Useful for understanding Dublin's daily temperature cycle.

SELECT
    season,
    hour,
    ROUND(AVG(temperature_2m), 1)  AS avg_temp_c,
    ROUND(AVG(precipitation),  2)  AS avg_precip_mm
FROM weather_hourly
GROUP BY season, hour
ORDER BY season, hour;


-- ── 7. ETL Run History ────────────────────────────────────────────────────
-- Monitor the pipeline — how often has it run and how many rows loaded?

SELECT
    run_at,
    source,
    date_from,
    date_to,
    rows_hourly,
    rows_daily,
    status,
    error_message
FROM etl_runs
ORDER BY run_at DESC
LIMIT 20;


-- ── 8. Data Completeness Check ────────────────────────────────────────────
-- Are there any gaps in the hourly data? (missing hours = pipeline issue)

SELECT
    date,
    COUNT(*) AS hours_recorded,
    24 - COUNT(*) AS missing_hours
FROM weather_hourly
GROUP BY date
HAVING COUNT(*) < 24
ORDER BY date;
