"""
pipeline.py — ETL Orchestrator
================================
Entry point. Ties Extract → Transform → Load together.

Usage:
  # Load last 90 days of historical data
  python src/pipeline.py --mode historical --days 90

  # Append today's forecast (used in GitHub Actions cron)
  python src/pipeline.py --mode forecast

  # Custom date range
  python src/pipeline.py --mode historical --start 2024-01-01 --end 2024-12-31
"""

import argparse
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

# make sure src/ is on path when running from project root
sys.path.insert(0, str(Path(__file__).parent))

from extract   import fetch_historical, fetch_forecast, save_raw
from transform import transform_hourly, transform_daily
from load      import get_connection, create_schema, load_hourly, load_daily, log_run

# ── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)

RAW_DIR = Path(__file__).parent.parent / "output" / "raw"


def run_historical(start: str, end: str):
    logger.info(f"=== ETL | historical | {start} → {end} ===")

    # Extract
    raw = fetch_historical(start, end)
    save_raw(raw, RAW_DIR / f"historical_{start}_{end}.json")

    # Transform
    hourly_df = transform_hourly(raw)
    daily_df  = transform_daily(raw, hourly_df)

    # Load
    conn = get_connection()
    create_schema(conn)
    rows_h = load_hourly(conn, hourly_df)
    rows_d = load_daily(conn, daily_df)
    log_run(conn, "historical", start, end, rows_h, rows_d)
    conn.close()

    logger.info(f"=== Done. {rows_h} hourly + {rows_d} daily rows loaded ===")


def run_forecast(days: int = 7):
    today = date.today().isoformat()
    end   = (date.today() + timedelta(days=days)).isoformat()
    logger.info(f"=== ETL | forecast | {today} → {end} ===")

    raw = fetch_forecast(days)
    save_raw(raw, RAW_DIR / f"forecast_{today}.json")

    hourly_df = transform_hourly(raw)
    daily_df  = transform_daily(raw, hourly_df)

    conn = get_connection()
    create_schema(conn)
    rows_h = load_hourly(conn, hourly_df)
    rows_d = load_daily(conn, daily_df)
    log_run(conn, "forecast", today, end, rows_h, rows_d)
    conn.close()

    logger.info(f"=== Done. {rows_h} hourly + {rows_d} daily rows loaded ===")


def main():
    parser = argparse.ArgumentParser(description="Dublin Weather ETL Pipeline")
    parser.add_argument("--mode",  choices=["historical", "forecast"], default="historical")
    parser.add_argument("--days",  type=int, default=90,
                        help="Days of history to fetch (historical mode)")
    parser.add_argument("--start", help="Start date YYYY-MM-DD (historical mode)")
    parser.add_argument("--end",   help="End date YYYY-MM-DD (historical mode)")
    args = parser.parse_args()

    if args.mode == "historical":
        if args.start and args.end:
            run_historical(args.start, args.end)
        else:
            end   = date.today().isoformat()
            start = (date.today() - timedelta(days=args.days)).isoformat()
            run_historical(start, end)
    else:
        run_forecast()


if __name__ == "__main__":
    main()
