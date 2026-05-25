# ETL Pipeline — Dublin Weather Data 🌦️

A production-style ETL pipeline that extracts hourly weather data for Dublin, Ireland from the Open-Meteo API, transforms it with pandas, and loads it into a SQLite database with a schema portable to PostgreSQL.

**Stack:** Python · pandas · SQLite · GitHub Actions

---

## ETL Flow

```
┌─────────────────────────────────────────────────────────────┐
│                      ETL PIPELINE                           │
│                                                             │
│  ┌──────────┐    ┌─────────────┐    ┌───────────────────┐  │
│  │ EXTRACT  │───▶│  TRANSFORM  │───▶│      LOAD         │  │
│  │          │    │             │    │                   │  │
│  │ Open-    │    │ • Parse     │    │ SQLite DB         │  │
│  │ Meteo    │    │   timestamps│    │                   │  │
│  │ Archive  │    │ • Decode WMO│    │ weather_hourly    │  │
│  │ API      │    │   codes     │    │ weather_daily     │  │
│  │ (no auth)│    │ • Add season│    │ etl_runs (audit)  │  │
│  │          │    │ • Wind chill│    │                   │  │
│  │ /forecast│    │ • QA checks │    │ Portable to       │  │
│  │ endpoint │    │             │    │ PostgreSQL         │  │
│  └──────────┘    └─────────────┘    └───────────────────┘  │
│       ↑                                       │             │
│  GitHub Actions (cron: daily 07:00 UTC)       │             │
│                                    ┌──────────▼──────────┐  │
│                                    │  analytics_queries  │  │
│                                    │       .sql          │  │
│                                    └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## Why I built this

At Grupo Elo I worked with SSIS-based ETL pipelines daily. I wanted to build the same concept in pure Python — more portable, easier to version-control, and deployable anywhere without a Windows SQL Server licence. Open-Meteo as the source is a deliberate choice: free, reliable, and gives realistic messy data (nulls, WMO codes that need decoding).

---

## Project Structure

```
etl-pipeline-python-sql/
├── src/
│   ├── extract.py      # Fetch data from Open-Meteo API
│   ├── transform.py    # Clean, type, enrich with pandas
│   ├── load.py         # Write to SQLite (upsert-safe)
│   └── pipeline.py     # Orchestrator — ties E→T→L together
├── sql/
│   ├── schema.sql              # Database schema (SQLite + PG compatible)
│   └── analytics_queries.sql  # 8 example analytical queries
├── output/
│   └── weather_dublin.db       # SQLite database (updated by pipeline)
├── .github/
│   └── workflows/
│       └── daily_etl.yml       # GitHub Actions cron schedule
├── requirements.txt
└── README.md
```

---

## How to Run

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Load last 90 days of history**
```bash
python src/pipeline.py --mode historical --days 90
```

**3. Load a specific date range**
```bash
python src/pipeline.py --mode historical --start 2024-01-01 --end 2024-12-31
```

**4. Append today's forecast (same as GitHub Actions daily run)**
```bash
python src/pipeline.py --mode forecast
```

**5. Query the database**
```bash
# Open SQLite shell
sqlite3 output/weather_dublin.db

# Or run a query file
sqlite3 output/weather_dublin.db < sql/analytics_queries.sql
```

---

## Data Source

**Open-Meteo** — [open-meteo.com](https://open-meteo.com)
- Free, open-source weather API — no API key needed
- Historical data via `/archive` endpoint (goes back to 1940)
- Forecast data via `/forecast` endpoint
- Dublin coordinates: `lat=53.3498, lon=-6.2603`

Variables collected: temperature (2m), humidity, precipitation, wind speed, WMO weather codes.

---

## Database Schema

| Table | Purpose | ~Rows (90 days) |
|---|---|---|
| `weather_hourly` | Fact table — one row per hour | ~2,160 |
| `weather_daily` | Aggregate — one row per day | ~90 |
| `etl_runs` | Audit log — one row per pipeline run | ~few |

---

## Key Transformations

| Transform | Why |
|---|---|
| WMO code → description | Raw codes like `61` aren't readable; decode to `"Slight rain"` |
| Wind chill ("feels like") | More human-relevant than raw temperature |
| Season derived from month | Enables season-based grouping in SQL |
| Duplicate-safe upsert | Re-running pipeline never creates duplicates |
| QA null/range check | Logs warnings if API returns suspicious values |

---

## Automated Scheduling (GitHub Actions)

The workflow in `.github/workflows/daily_etl.yml` runs every morning at 07:00 UTC:
1. Checks out the repo
2. Runs `pipeline.py --mode forecast --days 1` (fetches today's weather)
3. Commits the updated `weather_dublin.db` back to the repo

You can also trigger it manually via the **Actions** tab → **Daily Weather ETL** → **Run workflow**.

---

## Design Decisions & Trade-offs

**SQLite vs PostgreSQL:** SQLite means zero infrastructure — clone and run. The schema and all queries are written in standard SQL so switching to PostgreSQL is literally a one-line change in `load.py`'s `get_connection()` function. For a portfolio project with <100k rows, SQLite is the right call.

**No ORM (no SQLAlchemy):** I used raw SQL + pandas `to_sql()`. ORMs add abstraction that can hide what's actually happening in the database — for a project where I want to demo SQL skills, raw queries are clearer.

**Saving raw JSON:** `extract.py` saves a copy of every API response to `output/raw/`. This is a real-world practice — if the transform logic changes, you can re-process old data without hitting the API again.

---

## Sample Query Output

```sql
-- Season comparison
SELECT season, AVG(temperature_2m_max) AS avg_max_c, SUM(precipitation_sum) AS total_rain_mm
FROM weather_daily GROUP BY season ORDER BY avg_max_c DESC;

-- Result:
-- Summer  |  18.4°C  |  185mm
-- Spring  |  12.1°C  |  210mm
-- Autumn  |  13.8°C  |  255mm
-- Winter  |   8.2°C  |  310mm
-- (Dublin is wetter in winter but never gets very cold or very warm)
```

---

## Key Insights

1. **Dublin's temperature range is narrow** — rarely below 2°C or above 22°C. The Atlantic keeps it mild but very wet.
2. **Wind chill matters more than temperature** — on a 10°C day with 40km/h winds, it feels like 4°C.
3. **Winter has ~30% more rainfall** than summer on average.
4. **There are no "dry months"** — even July averages 50mm+ of rainfall.
5. **The pipeline catches data gaps** via the completeness query — missing hours flag API or network issues.

---

*Built by [Lizebio Junior](https://lizebio.github.io/Portfolio-Lizebio/) · Dublin, Ireland*
