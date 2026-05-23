"""Tests for pipeline.enricher."""
from __future__ import annotations

from pipeline.enricher import _compute_price_per_m2, enrich_batch, enrich_listing


def test_enrich_listing_adds_price_per_m2(sample_listing: dict) -> None:
    result = enrich_listing(sample_listing)
    assert "price_per_m2_usd" in result
    expected = round(120_000 / 55, 2)  # m2_covered = 55
    assert result["price_per_m2_usd"] == expected


def test_enrich_listing_falls_back_to_m2_total() -> None:
    listing = {
        "source": "test", "source_id": "2",
        "price_usd": 100_000, "m2_covered": None, "m2_total": 50.0,
    }
    result = enrich_listing(listing)
    assert result["price_per_m2_usd"] == 2_000.0


def test_enrich_listing_no_area() -> None:
    listing = {
        "source": "test", "source_id": "3",
        "price_usd": 100_000, "m2_covered": None, "m2_total": None,
    }
    assert enrich_listing(listing)["price_per_m2_usd"] is None


def test_compute_price_per_m2_valid() -> None:
    assert _compute_price_per_m2(100_000, 50) == 2_000.0


def test_compute_price_per_m2_zero_area() -> None:
    assert _compute_price_per_m2(100_000, 0) is None


def test_compute_price_per_m2_none_price() -> None:
    assert _compute_price_per_m2(None, 50) is None


def test_compute_price_per_m2_none_area() -> None:
    assert _compute_price_per_m2(100_000, None) is None


def test_enrich_batch_all_items_enriched() -> None:
    listings = [
        {
            "source": "test", "source_id": "1",
            "price_usd": 100_000, "m2_covered": 50.0, "m2_total": 60.0,
        },
        {
            "source": "test", "source_id": "2",
            "price_usd": 200_000, "m2_covered": 80.0, "m2_total": 90.0,
        },
    ]
    result = enrich_batch(listings)
    assert len(result) == 2
    assert result[0]["price_per_m2_usd"] == 2_000.0
    assert result[1]["price_per_m2_usd"] == 2_500.0


def test_enrich_batch_empty() -> None:
    assert enrich_batch([]) == []
