"""Data enrichment: compute derived fields before database upsert."""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def enrich_listing(listing: dict[str, Any]) -> dict[str, Any]:
    """Add computed fields to a single cleaned listing.

    Currently computes price_per_m2_usd from price_usd and the best
    available area figure (m2_covered preferred over m2_total).

    Args:
        listing: Cleaned listing dictionary.

    Returns:
        New dictionary with additional computed fields.
    """
    enriched = dict(listing)
    area = enriched.get("m2_covered") or enriched.get("m2_total")
    enriched["price_per_m2_usd"] = _compute_price_per_m2(
        enriched.get("price_usd"), area
    )
    return enriched


def enrich_batch(listings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Apply enrich_listing to every item in a batch.

    Args:
        listings: List of cleaned listing dicts.

    Returns:
        List of enriched listing dicts.
    """
    return [enrich_listing(l) for l in listings]


def _compute_price_per_m2(
    price_usd: float | None, m2: float | None
) -> float | None:
    """Compute USD price per square metre.

    Args:
        price_usd: Total price in USD.
        m2: Area in square metres.

    Returns:
        Rounded price/m², or None when inputs are absent or area is zero.
    """
    if price_usd and m2 and m2 > 0:
        return round(price_usd / m2, 2)
    return None
