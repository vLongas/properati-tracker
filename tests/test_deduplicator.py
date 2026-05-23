"""Tests for pipeline.deduplicator."""
from __future__ import annotations

from pipeline.deduplicator import deduplicate


def test_no_duplicates_unchanged() -> None:
    listings = [
        {"source": "zonaprop", "source_id": "1", "price_usd": 100_000},
        {"source": "zonaprop", "source_id": "2", "price_usd": 200_000},
    ]
    assert len(deduplicate(listings)) == 2


def test_duplicate_kept_last_occurrence() -> None:
    listings = [
        {"source": "zonaprop", "source_id": "1", "price_usd": 100_000},
        {"source": "zonaprop", "source_id": "1", "price_usd": 110_000},
    ]
    result = deduplicate(listings)
    assert len(result) == 1
    assert result[0]["price_usd"] == 110_000


def test_different_sources_not_deduplicated() -> None:
    listings = [
        {"source": "zonaprop", "source_id": "1", "price_usd": 100_000},
        {"source": "argenprop", "source_id": "1", "price_usd": 200_000},
    ]
    assert len(deduplicate(listings)) == 2


def test_empty_list() -> None:
    assert deduplicate([]) == []


def test_three_dupes_keeps_last() -> None:
    listings = [
        {"source": "zonaprop", "source_id": "X", "price_usd": 1},
        {"source": "zonaprop", "source_id": "X", "price_usd": 2},
        {"source": "zonaprop", "source_id": "X", "price_usd": 3},
    ]
    result = deduplicate(listings)
    assert len(result) == 1
    assert result[0]["price_usd"] == 3
