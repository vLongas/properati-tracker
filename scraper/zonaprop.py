"""ZonaProp scraper — CABA departamentos en venta in USD."""
from __future__ import annotations

import logging
from typing import Any

from playwright.async_api import Page, TimeoutError as PlaywrightTimeout

from .base import BaseScraper
from .utils import build_retry_decorator, parse_area, parse_int, parse_price

logger = logging.getLogger(__name__)

# CABA apartments for sale priced in USD
_BASE_URL = (
    "https://www.zonaprop.com.ar"
    "/departamentos-venta-capital-federal-en-dolares.html"
)

_retry = build_retry_decorator(max_attempts=3)


class ZonaPropScraper(BaseScraper):
    """Scrapes ZonaProp listings with pagination and retry on timeout."""

    SOURCE_NAME = "zonaprop"

    async def scrape(self) -> list[dict[str, Any]]:
        """Paginate through ZonaProp results and collect all listings.

        Returns:
            Combined list of raw listing dicts from all pages.
        """
        all_listings: list[dict[str, Any]] = []
        for page_num in range(1, self.max_pages + 1):
            url = (
                _BASE_URL
                if page_num == 1
                else _BASE_URL.replace(".html", f"-pagina-{page_num}.html")
            )
            logger.info("ZonaProp page %d: %s", page_num, url)
            try:
                page_listings = await self._scrape_page(url)
            except Exception as exc:
                logger.error("Page %d failed: %s", page_num, exc)
                break
            if not page_listings:
                logger.info("No listings on page %d — pagination complete", page_num)
                break
            all_listings.extend(page_listings)
            self._delay()
        return all_listings

    @_retry
    async def _scrape_page(self, url: str) -> list[dict[str, Any]]:
        """Scrape a single results page.

        Args:
            url: Full URL of the ZonaProp search page.

        Returns:
            List of raw listing dicts extracted from the page.
        """
        page = await self._new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            await page.wait_for_selector("[data-id]", timeout=15_000)
        except PlaywrightTimeout:
            logger.warning("Timeout waiting for ZonaProp listings: %s", url)
            await page.close()
            return []

        elements = await page.query_selector_all("[data-id]")
        results: list[dict[str, Any]] = []
        for el in elements:
            try:
                raw = await self._extract_listing(el, page)
                if raw:
                    results.append(raw)
            except Exception as exc:
                logger.warning("Extraction error on ZonaProp element: %s", exc)
        await page.close()
        return results

    async def _extract_listing(self, el: Any, page: Page) -> dict[str, Any] | None:
        """Parse a single listing card element into a structured dict.

        Args:
            el: Playwright ElementHandle for the listing card.
            page: Parent page (unused but kept for symmetry with subclasses).

        Returns:
            Structured listing dict, or None if source_id is missing.
        """
        source_id = await el.get_attribute("data-id") or ""
        if not source_id:
            return None

        title = await _safe_text(el, "h2, .listing-title, [class*='title']")
        price_text = await _safe_text(el, "[class*='price'], .price")
        address_text = await _safe_text(
            el, "[class*='address'], .address, [class*='location']"
        )
        area_text = await _safe_text(el, "[class*='surface'], [class*='area'], .area")
        rooms_text = await _safe_text(el, "[class*='room'], .rooms")
        neighborhood_text = await _safe_text(
            el, "[class*='neighborhood'], [class*='barrio']"
        )
        href = await _safe_attr(el, "a", "href")

        url = (
            f"https://www.zonaprop.com.ar{href}"
            if href and href.startswith("/")
            else (href or "")
        )
        price_usd, price_ars = parse_price(price_text)
        m2_total, m2_covered = parse_area(area_text)
        neighborhood = (neighborhood_text or address_text or "").strip() or None

        return {
            "source": self.SOURCE_NAME,
            "source_id": source_id,
            "title": title,
            "price_usd": price_usd,
            "price_ars": price_ars,
            "m2_total": m2_total,
            "m2_covered": m2_covered,
            "neighborhood": neighborhood[:100] if neighborhood else None,
            "address": address_text[:300] if address_text else None,
            "rooms": parse_int(rooms_text),
            "bathrooms": None,
            "url": url,
        }


# ---------------------------------------------------------------------------
# Private element helpers
# ---------------------------------------------------------------------------

async def _safe_text(parent: Any, selector: str) -> str | None:
    """Return stripped text of the first child matching selector, or None."""
    try:
        el = await parent.query_selector(selector)
        if el:
            text = await el.text_content()
            return text.strip() if text else None
    except Exception:
        pass
    return None


async def _safe_attr(parent: Any, selector: str, attr: str) -> str | None:
    """Return an attribute value of the first child matching selector, or None."""
    try:
        el = await parent.query_selector(selector)
        if el:
            return await el.get_attribute(attr)
    except Exception:
        pass
    return None
