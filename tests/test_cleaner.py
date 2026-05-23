"""Tests for pipeline.cleaner."""
from __future__ import annotations

from pipeline.cleaner import (
    _normalize_neighborhood,
    _validate_area,
    _validate_price,
    clean_listing,
)


def test_clean_listing_valid(sample_listing: dict) -> None:
    result = clean_listing(sample_listing)
    assert result is not None
    assert result["source_id"] == "test-001"
    assert result["price_usd"] == 120_000.0
    assert result["neighborhood"] == "Palermo"


def test_clean_listing_missing_source_id() -> None:
    raw = {"source": "zonaprop", "url": "http://example.com", "price_usd": 100_000}
    assert clean_listing(raw) is None


def test_clean_listing_missing_url() -> None:
    raw = {"source": "zonaprop", "source_id": "1", "price_usd": 100_000}
    assert clean_listing(raw) is None


def test_clean_listing_no_price() -> None:
    raw = {"source": "zonaprop", "source_id": "2", "url": "http://example.com"}
    assert clean_listing(raw) is None


def test_normalize_neighborhood_alias_palermo() -> None:
    assert _normalize_neighborhood("palermo soho, CABA") == "Palermo"
    assert _normalize_neighborhood("palermo hollywood") == "Palermo"


def test_normalize_neighborhood_title_case() -> None:
    assert _normalize_neighborhood("caballito") == "Caballito"


def test_normalize_neighborhood_comma_split() -> None:
    result = _normalize_neighborhood("Villa Urquiza, CABA")
    assert result == "Villa Urquiza"


def test_validate_price_valid() -> None:
    assert _validate_price(120_000) == 120_000.0
    assert _validate_price("80000") == 80_000.0


def test_validate_price_too_low() -> None:
    assert _validate_price(50) is None


def test_validate_price_too_high() -> None:
    assert _validate_price(100_000_000) is None


def test_validate_area_valid() -> None:
    assert _validate_area(65) == 65.0


def test_validate_area_too_small() -> None:
    assert _validate_area(5) is None


def test_validate_area_too_large() -> None:
    assert _validate_area(20_000) is None
