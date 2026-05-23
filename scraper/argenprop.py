"""Argenprop scraper — CABA departamentos en venta."""
from __future__ import annotations

import logging
from typing import Any

from playwright.async_api import TimeoutError as PlaywrightTimeout

from .base import BaseScraper
from .utils import build_retry_decorator, parse_area, parse_int, parse_price

logger = logging.getLogger(__name__)

_BASE_URL = "https://www.argenprop.com/departamento/venta/capital-federal"

_retry = build_retry_decorator(max_attempts=3)


class ArgenpropScraper(BaseScraper):
    """Scrapes Argenprop listings with pagination and retry on timeout."""

    SOURCE_NAME = "argenprop"

    async def scrape(self) -> list[dict[str, Any]]:
        """Paginate through Argenprop results and collect all listings.

        Returns:
            Combined list of raw listing dicts from all pages.
        """
        all_listings: list[dict[str, Any]] = []
        for page_num in range(1, self.max_pages + 1):
            url = (
                _BASE_URL
                if page_num == 1
                else f"{_BASE_URL}--pagina-{page_num}"
            )
            logger.info("Argenprop page %d: %s", page_num, url)
            try:
                page_listings = await self._scrape_page(url)
            except Exception as exc:
                logger.error("Argenprop page %d failed: %s", page_num, exc)
                break
            if not page_listings:
                logger.info("No listings on Argenprop page %d — done", page_num)
                break
            all_listings.extend(page_listings)
            self._delay()
        return all_listings

    @_retry
    async def _scrape_page(self, url: str) -> list[dict[str, Any]]:
        """Scrape a single Argenprop results page.

        Args:
            url: Full URL of the Argenprop search page.

        Returns:
            List of raw listing dicts.
        """
        page = await self._new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30_000)
            await page.wait_for_selector(".listing__item, .card", timeout=15_000)
        except PlaywrightTimeout:
            logger.warning("Timeout on Argenprop page %s", url)
            await page.close()
            return []

        elements = await page.query_selector_all(".listing__item, .card")
        results: list[dict[str, Any]] = []
        for el in elements:
            try:
                raw = await self._extract_listing(el)
                if raw:
                    results.append(raw)
            except Exception as exc:
                logger.warning("Argenprop extraction error: %s", exc)
        await page.close()
        return results

    async def _extract_listing(self, el: Any) -> dict[str, Any] | None:
        """Parse a single Argenprop listing card.

        Args:
            el: Playwright ElementHandle for the listing card.

        Returns:
            Structured listing dict, or None if href is missing.
        """
        href: str | None = None
        try:
            a_el = await el.query_selector("a")
            if a_el:
                href = await a_el.get_attribute("href")
        except Exception:
            pass

        if not href:
            return None

        source_id = href.rstrip("/").split("/")[-1] or href

        title_el = await el.query_selector("h2, h3, .card__title")
        title = (
            (await title_el.text_content()).strip() if title_el else None
        )

        price_el = await el.query_selector(".price, .card__price, [class*='price']")
        price_text = (
            (await price_el.text_content()).strip() if price_el else None
        )

        address_el = await el.query_selector(
            ".card__address, .address, [class*='location']"
        )
        address_text = (
            (await address_el.text_content()).strip() if address_el else None
        )

        area_el = await el.query_selector(
            "[class*='surface'], [class*='area'], .card__details"
        )
        area_text = (
            (await area_el.text_content()).strip() if area_el else None
        )

        rooms_el = await el.query_selector("[class*='room'], .card__rooms")
        rooms_text = (
            (await rooms_el.text_content()).strip() if rooms_el else None
        )

        price_usd, price_ars = parse_price(price_text)
        m2_total, m2_covered = parse_area(area_text)
        url = (
            f"https://www.argenprop.com{href}" if href.startswith("/") else href
        )

        return {
            "source": self.SOURCE_NAME,
            "source_id": source_id,
            "title": title,
            "price_usd": price_usd,
            "price_ars": price_ars,
            "m2_total": m2_total,
            "m2_covered": m2_covered,
            "neighborhood": None,
            "address": address_text[:300] if address_text else None,
            "rooms": parse_int(rooms_text),
            "bathrooms": None,
            "url": url,
        }
