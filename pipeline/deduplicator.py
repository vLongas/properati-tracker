"""In-memory deduplication of listing batches before database upsert."""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


def deduplicate(listings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove duplicate listings from a batch, keeping the last occurrence.

    Uniqueness is determined by the (source, source_id) pair.

    Args:
        listings: List of cleaned listing dicts.

    Returns:
        Deduplicated list (order is preserved for first occurrences).
    """
    seen: dict[tuple[str, str], dict[str, Any]] = {}
    for listing in listings:
        key = (listing.get("source", ""), listing.get("source_id", ""))
        if key in seen:
            logger.debug("Duplicate key %s — keeping latest occurrence", key)
        seen[key] = listing

    result = list(seen.values())
    removed = len(listings) - len(result)
    if removed:
        logger.info(
            "Removed %d duplicate(s) from %d total listings", removed, len(listings)
        )
    return result
