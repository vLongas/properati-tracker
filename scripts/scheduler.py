"""APScheduler-based daily scraper runner."""
from __future__ import annotations

import asyncio
import logging
import os
import sys
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.run_scraper import run_pipeline

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)-8s %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)


def _scheduled_job() -> None:
    """APScheduler callback: run the async pipeline synchronously."""
    logger.info("Scheduled scrape starting…")
    asyncio.run(run_pipeline())
    logger.info("Scheduled scrape complete.")


def main() -> None:
    """Start the blocking scheduler for daily scrape runs.

    Reads SCRAPE_HOUR and SCRAPE_MINUTE from environment (defaults: 06:00 UTC).
    """
    hour = int(os.getenv("SCRAPE_HOUR", "6"))
    minute = int(os.getenv("SCRAPE_MINUTE", "0"))

    scheduler = BlockingScheduler()
    scheduler.add_job(_scheduled_job, "cron", hour=hour, minute=minute)
    logger.info("Scheduler started — daily scrape at %02d:%02d UTC", hour, minute)
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")


if __name__ == "__main__":
    main()
