"""Shared utilities: user-agent rotation, random delays, retry decorator, number parsing."""
from __future__ import annotations

import logging
import random
import re
import time
from typing import Callable

from tenacity import before_sleep_log, retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

USER_AGENTS: list[str] = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4_1) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.4.1 Safari/605.1.15",
]


def get_random_user_agent() -> str:
    """Return a random User-Agent string from a curated desktop browser list.

    Returns:
        A User-Agent header value string.
    """
    return random.choice(USER_AGENTS)


def random_delay(min_seconds: float = 2.0, max_seconds: float = 6.0) -> None:
    """Sleep for a random duration to simulate human browsing behaviour.

    Args:
        min_seconds: Lower bound of the sleep range.
        max_seconds: Upper bound of the sleep range.
    """
    delay = random.uniform(min_seconds, max_seconds)
    logger.debug("Sleeping %.2fs between requests", delay)
    time.sleep(delay)


def build_retry_decorator(max_attempts: int = 3) -> Callable:
    """Build a tenacity retry decorator with exponential backoff.

    Args:
        max_attempts: Maximum number of attempts before giving up.

    Returns:
        Configured tenacity retry decorator.
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=2, min=4, max=60),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )


# ---------------------------------------------------------------------------
# Number / price / area parsing helpers (used by all scrapers)
# ---------------------------------------------------------------------------

def parse_price(text: str | None) -> tuple[float | None, float | None]:
    """Extract USD and ARS amounts from a raw price string.

    Handles Argentine locale (dot = thousands separator, comma = decimal).

    Args:
        text: Raw price string, e.g. "USD 120.000" or "$ 15.000.000".

    Returns:
        Tuple of (price_usd, price_ars). Either value may be None.
    """
    if not text:
        return None, None

    usd_match = re.search(r"USD\s*([\d.,]+)", text, re.IGNORECASE)
    ars_match = re.search(r"\$\s*([\d.,]+)", text)

    price_usd = clean_number(usd_match.group(1)) if usd_match else None
    price_ars = clean_number(ars_match.group(1)) if ars_match else None
    return price_usd, price_ars


def parse_area(text: str | None) -> tuple[float | None, float | None]:
    """Extract total and covered m² from a raw area string.

    Args:
        text: Raw area string, e.g. "80 m² total / 65 m² cubiertos".

    Returns:
        Tuple of (m2_total, m2_covered). Either value may be None.
    """
    if not text:
        return None, None
    numbers = re.findall(r"([\d.,]+)\s*m²?", text, re.IGNORECASE)
    m2_total = clean_number(numbers[0]) if numbers else None
    m2_covered = clean_number(numbers[1]) if len(numbers) > 1 else None
    return m2_total, m2_covered


def parse_int(text: str | None) -> int | None:
    """Extract the first integer from a string.

    Args:
        text: Raw string that may contain a number.

    Returns:
        First integer found, or None.
    """
    if not text:
        return None
    match = re.search(r"\d+", text)
    return int(match.group()) if match else None


def clean_number(text: str | None) -> float | None:
    """Convert an Argentine-locale number string to float.

    Removes dot thousands separators and replaces comma decimal separator.

    Args:
        text: Number string like "1.200.000" or "65,5".

    Returns:
        Float value, or None if conversion fails.
    """
    if not text:
        return None
    cleaned = text.replace(".", "").replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None
