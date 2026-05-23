"""Repository pattern for Listing and PriceHistory CRUD operations."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, UTC

import pandas as pd
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from .models import Listing, PriceHistory

logger = logging.getLogger(__name__)

_LISTING_COLUMNS = {c.name for c in Listing.__table__.columns}


class ListingRepository:
    """All database interactions for listings and their price history."""

    def __init__(self, session: Session) -> None:
        """Initialise with an active database session.

        Args:
            session: Active SQLAlchemy Session.
        """
        self.session = session

    def upsert_listing(self, data: dict) -> tuple[Listing, bool]:
        """Insert a new listing or update an existing one by (source, source_id).

        Automatically records a price snapshot when the USD price changes.

        Args:
            data: Dictionary of listing fields. Extra keys are silently ignored.

        Returns:
            Tuple of (Listing instance, is_new). is_new is True for fresh inserts.
        """
        db_data = {k: v for k, v in data.items() if k in _LISTING_COLUMNS}
        source = db_data["source"]
        source_id = db_data["source_id"]

        existing = self.session.execute(
            select(Listing).where(
                and_(Listing.source == source, Listing.source_id == source_id)
            )
        ).scalar_one_or_none()

        if existing:
            price_changed = existing.price_usd != db_data.get("price_usd")
            for key, value in db_data.items():
                if key != "first_seen_at":
                    setattr(existing, key, value)
            existing.last_seen_at = datetime.now(UTC)
            existing.is_active = True
            if price_changed and db_data.get("price_usd") is not None:
                self._record_price(existing.id, db_data["price_usd"])
            logger.debug("Updated listing %s/%s", source, source_id)
            return existing, False

        listing = Listing(**db_data)
        listing.first_seen_at = datetime.now(UTC)
        listing.last_seen_at = datetime.now(UTC)
        self.session.add(listing)
        self.session.flush()
        if db_data.get("price_usd") is not None:
            self._record_price(listing.id, db_data["price_usd"])
        logger.debug("Inserted new listing %s/%s", source, source_id)
        return listing, True

    def _record_price(self, listing_id: int, price_usd: float) -> None:
        """Append a price snapshot to price_history.

        Args:
            listing_id: Parent listing ID.
            price_usd: USD price to record.
        """
        self.session.add(PriceHistory(listing_id=listing_id, price_usd=price_usd))

    def mark_inactive(self, source: str, active_source_ids: list[str]) -> int:
        """Mark listings not present in the latest scrape as inactive.

        Args:
            source: Scraper source name.
            active_source_ids: Source IDs that were seen in the latest run.

        Returns:
            Number of listings marked inactive.
        """
        stale = (
            self.session.query(Listing)
            .filter(
                Listing.source == source,
                Listing.is_active == True,
                ~Listing.source_id.in_(active_source_ids),
            )
            .all()
        )
        for listing in stale:
            listing.is_active = False
        self.session.flush()
        logger.info("Marked %d listings inactive for source %s", len(stale), source)
        return len(stale)

    def get_all_active(self) -> pd.DataFrame:
        """Return all active listings as a Pandas DataFrame.

        Returns:
            DataFrame with all listing fields, or empty DataFrame if none exist.
        """
        rows = (
            self.session.execute(select(Listing).where(Listing.is_active == True))
            .scalars()
            .all()
        )
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([
            {
                "id": r.id,
                "source": r.source,
                "source_id": r.source_id,
                "title": r.title,
                "price_usd": r.price_usd,
                "price_ars": r.price_ars,
                "m2_total": r.m2_total,
                "m2_covered": r.m2_covered,
                "neighborhood": r.neighborhood,
                "address": r.address,
                "rooms": r.rooms,
                "bathrooms": r.bathrooms,
                "url": r.url,
                "first_seen_at": r.first_seen_at,
                "last_seen_at": r.last_seen_at,
            }
            for r in rows
        ])

    def get_new_today(self) -> pd.DataFrame:
        """Return listings first seen within the last 24 hours.

        Returns:
            DataFrame of new listings.
        """
        cutoff = datetime.now(UTC) - timedelta(days=1)
        rows = (
            self.session.execute(
                select(Listing).where(
                    and_(Listing.first_seen_at >= cutoff, Listing.is_active == True)
                )
            )
            .scalars()
            .all()
        )
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([
            {
                "id": r.id,
                "title": r.title,
                "neighborhood": r.neighborhood,
                "price_usd": r.price_usd,
                "m2_total": r.m2_total,
                "url": r.url,
                "first_seen_at": r.first_seen_at,
            }
            for r in rows
        ])

    def get_price_history(self, listing_id: int) -> pd.DataFrame:
        """Return the price history for a specific listing, oldest first.

        Args:
            listing_id: Database ID of the target listing.

        Returns:
            DataFrame with price_usd and recorded_at columns.
        """
        rows = (
            self.session.execute(
                select(PriceHistory)
                .where(PriceHistory.listing_id == listing_id)
                .order_by(PriceHistory.recorded_at)
            )
            .scalars()
            .all()
        )
        if not rows:
            return pd.DataFrame()
        return pd.DataFrame([
            {"price_usd": r.price_usd, "recorded_at": r.recorded_at} for r in rows
        ])
