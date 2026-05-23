"""Tests for db.repository.ListingRepository."""
from __future__ import annotations

from db.repository import ListingRepository


def test_upsert_new_listing(session, sample_listing: dict) -> None:
    repo = ListingRepository(session)
    listing, is_new = repo.upsert_listing(sample_listing)
    assert is_new is True
    assert listing.source_id == "test-001"
    assert listing.price_usd == 120_000.0


def test_upsert_existing_listing_updates_price(session, sample_listing: dict) -> None:
    repo = ListingRepository(session)
    repo.upsert_listing(sample_listing)
    session.flush()

    updated = dict(sample_listing, price_usd=130_000.0)
    listing2, is_new2 = repo.upsert_listing(updated)

    assert is_new2 is False
    assert listing2.price_usd == 130_000.0


def test_upsert_records_price_history_on_insert(session, sample_listing: dict) -> None:
    repo = ListingRepository(session)
    listing, _ = repo.upsert_listing(sample_listing)
    session.flush()
    history = repo.get_price_history(listing.id)
    assert len(history) == 1
    assert history.iloc[0]["price_usd"] == 120_000.0


def test_upsert_records_price_history_on_price_change(session, sample_listing: dict) -> None:
    repo = ListingRepository(session)
    listing, _ = repo.upsert_listing(sample_listing)
    session.flush()
    repo.upsert_listing(dict(sample_listing, price_usd=130_000.0))
    session.flush()
    history = repo.get_price_history(listing.id)
    assert len(history) == 2


def test_get_all_active_empty(session) -> None:
    repo = ListingRepository(session)
    assert repo.get_all_active().empty


def test_get_all_active_returns_data(session, sample_listing: dict) -> None:
    repo = ListingRepository(session)
    repo.upsert_listing(sample_listing)
    session.flush()
    df = repo.get_all_active()
    assert len(df) == 1
    assert df.iloc[0]["source_id"] == "test-001"


def test_mark_inactive(session, sample_listing: dict) -> None:
    repo = ListingRepository(session)
    repo.upsert_listing(sample_listing)
    session.flush()
    count = repo.mark_inactive("zonaprop", [])
    assert count == 1
    assert repo.get_all_active().empty


def test_mark_inactive_keeps_active_ids(session, sample_listing: dict) -> None:
    repo = ListingRepository(session)
    repo.upsert_listing(sample_listing)
    session.flush()
    count = repo.mark_inactive("zonaprop", ["test-001"])
    assert count == 0
    assert len(repo.get_all_active()) == 1
