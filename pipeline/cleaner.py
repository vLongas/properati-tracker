"""Data cleaning and normalisation for raw scraped listings."""
from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Canonical names for well-known sub-barrio aliases in CABA
_NEIGHBORHOOD_ALIASES: dict[str, str] = {
    "palermo soho": "Palermo",
    "palermo hollywood": "Palermo",
    "palermo chico": "Palermo",
    "palermo queens": "Palermo",
    "belgrano c": "Belgrano",
    "belgrano r": "Belgrano",
    "almagro norte": "Almagro",
    "almagro sur": "Almagro",
    "villa del parque": "Villa del Parque",
    "villa urquiza": "Villa Urquiza",
    "villa devoto": "Villa Devoto",
    "villa pueyrredon": "Villa Pueyrredón",
}


def clean_listing(raw: dict[str, Any]) -> dict[str, Any] | None:
    """Validate and normalise a raw listing dict.

    Discards records missing source_id, url, or any price value.

    Args:
        raw: Raw listing dictionary as returned by a scraper.

    Returns:
        Cleaned dictionary ready for deduplication, or None if invalid.
    """
    if not raw.get("source_id") or not raw.get("url"):
        logger.debug("Discarding listing with missing source_id or url")
        return None

    cleaned = dict(raw)
    cleaned["title"] = _clean_text(cleaned.get("title"))
    cleaned["address"] = _clean_text(cleaned.get("address"))
    cleaned["neighborhood"] = _normalize_neighborhood(
        cleaned.get("neighborhood") or cleaned.get("address")
    )
    cleaned["price_usd"] = _validate_price(cleaned.get("price_usd"))
    cleaned["price_ars"] = _validate_price(cleaned.get("price_ars"))

    if cleaned["price_usd"] is None and cleaned["price_ars"] is None:
        logger.debug("Discarding listing with no valid price: %s", cleaned.get("source_id"))
        return None

    cleaned["m2_total"] = _validate_area(cleaned.get("m2_total"))
    cleaned["m2_covered"] = _validate_area(cleaned.get("m2_covered"))
    cleaned["rooms"] = _validate_count(cleaned.get("rooms"))
    cleaned["bathrooms"] = _validate_count(cleaned.get("bathrooms"))
    return cleaned


def _clean_text(text: str | None) -> str | None:
    """Strip and collapse whitespace in a string.

    Args:
        text: Raw string value.

    Returns:
        Cleaned string or None.
    """
    if not text:
        return None
    return re.sub(r"\s+", " ", text).strip() or None


def _normalize_neighborhood(text: str | None) -> str | None:
    """Map a raw location string to a canonical neighbourhood name.

    Args:
        text: Raw neighbourhood or address string.

    Returns:
        Normalised neighbourhood name or None.
    """
    if not text:
        return None
    lower = text.lower().strip()
    for alias, canonical in _NEIGHBORHOOD_ALIASES.items():
        if alias in lower:
            return canonical
    first_part = text.split(",")[0].strip()
    return first_part.title() if first_part else None


def _validate_price(value: Any) -> float | None:
    """Return value as float only if it falls within realistic price bounds.

    Args:
        value: Raw price value.

    Returns:
        Validated float or None.
    """
    try:
        f = float(value)
        return f if 1_000 <= f <= 50_000_000 else None
    except (TypeError, ValueError):
        return None


def _validate_area(value: Any) -> float | None:
    """Return value as float only if it represents a plausible m² area.

    Args:
        value: Raw area value.

    Returns:
        Validated float or None.
    """
    try:
        f = float(value)
        return f if 10 <= f <= 10_000 else None
    except (TypeError, ValueError):
        return None


def _validate_count(value: Any) -> int | None:
    """Return value as int only if it represents a plausible room/bathroom count.

    Args:
        value: Raw count value.

    Returns:
        Validated int or None.
    """
    try:
        i = int(value)
        return i if 1 <= i <= 20 else None
    except (TypeError, ValueError):
        return None
