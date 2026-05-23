"""CLI entry point: run the full scrape-and-ETL pipeline once."""
from __future__ import annotations

import asyncio
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent.parent))

from db.database import get_engine, get_session, get_session_factory, init_db
from db.repository import ListingRepository
from pipeline.cleaner import clean_listing
from pipeline.deduplicator import deduplicate
from pipeline.enricher import enrich_batch
from scraper.argenprop import ArgenpropScraper
from scraper.zonaprop import ZonaPropScraper

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)-8s %(name)s  %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(os.getenv("LOG_FILE", "logs/scraper.log")),
    ],
)
logger = logging.getLogger(__name__)

# Fields added by enricher that must not reach the ORM
_COMPUTED_FIELDS: frozenset[str] = frozenset({"price_per_m2_usd"})


async def run_pipeline() -> None:
    """Execute scrape → clean → deduplicate → enrich → upsert for every source."""
    engine = get_engine()
    init_db(engine)
    session_factory = get_session_factory(engine)

    scrapers = [ZonaPropScraper(), ArgenpropScraper()]

    for scraper in scrapers:
        logger.info("=== Starting %s ===", scraper.SOURCE_NAME)
        try:
            raw_listings = await scraper.run()
            logger.info("%s: %d raw listings", scraper.SOURCE_NAME, len(raw_listings))

            cleaned = [c for raw in raw_listings if (c := clean_listing(raw))]
            logger.info("%s: %d passed cleaning", scraper.SOURCE_NAME, len(cleaned))

            deduped = deduplicate(cleaned)
            logger.info("%s: %d after dedup", scraper.SOURCE_NAME, len(deduped))

            enriched = enrich_batch(deduped)

            active_ids: list[str] = []
            new_count = 0

            with get_session(session_factory) as session:
                repo = ListingRepository(session)
                for data in enriched:
                    db_data = {k: v for k, v in data.items() if k not in _COMPUTED_FIELDS}
                    _, is_new = repo.upsert_listing(db_data)
                    active_ids.append(data["source_id"])
                    if is_new:
                        new_count += 1
                inactive = repo.mark_inactive(scraper.SOURCE_NAME, active_ids)

            logger.info(
                "%s: +%d new  |  %d updated  |  %d inactive",
                scraper.SOURCE_NAME,
                new_count,
                len(enriched) - new_count,
                inactive,
            )
        except Exception as exc:
            logger.error(
                "%s pipeline error: %s", scraper.SOURCE_NAME, exc, exc_info=True
            )


def main() -> None:
    """Synchronous entry point for the scraper CLI."""
    asyncio.run(run_pipeline())


if __name__ == "__main__":
    main()
