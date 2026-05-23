"""Abstract base scraper with Playwright browser management and anti-bot protections."""
from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from typing import Any

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from .utils import get_random_user_agent, random_delay

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Playwright-based scraper base with user-agent rotation and random delays."""

    SOURCE_NAME: str = "base"

    def __init__(self) -> None:
        """Initialise configuration from environment variables."""
        self.headless: bool = os.getenv("HEADLESS", "true").lower() == "true"
        self.delay_min: float = float(os.getenv("SCRAPE_DELAY_MIN", "2"))
        self.delay_max: float = float(os.getenv("SCRAPE_DELAY_MAX", "6"))
        self.max_pages: int = int(os.getenv("MAX_PAGES", "10"))
        self.max_retries: int = int(os.getenv("MAX_RETRIES", "3"))
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

    async def _start_browser(self) -> None:
        """Launch Chromium with stealth headers and Argentine locale."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=self.headless)
        self._context = await self._browser.new_context(
            user_agent=get_random_user_agent(),
            viewport={"width": 1366, "height": 768},
            locale="es-AR",
            timezone_id="America/Argentina/Buenos_Aires",
            extra_http_headers={
                "Accept-Language": "es-AR,es;q=0.9,en;q=0.8",
                "Accept": (
                    "text/html,application/xhtml+xml,application/xml;"
                    "q=0.9,image/webp,*/*;q=0.8"
                ),
            },
        )
        # Remove the webdriver flag that reveals headless Chrome
        await self._context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

    async def _stop_browser(self) -> None:
        """Close the browser and release all Playwright resources."""
        if self._context:
            await self._context.close()
        if self._browser:
            await self._browser.close()
        if hasattr(self, "_playwright"):
            await self._playwright.stop()

    async def _new_page(self) -> Page:
        """Open and return a new browser page.

        Returns:
            A freshly created Playwright Page.

        Raises:
            RuntimeError: If the browser has not been started yet.
        """
        if not self._context:
            raise RuntimeError("Browser not started — call _start_browser() first.")
        return await self._context.new_page()

    def _delay(self) -> None:
        """Apply a human-like random delay between page requests."""
        random_delay(self.delay_min, self.delay_max)

    @abstractmethod
    async def scrape(self) -> list[dict[str, Any]]:
        """Execute the source-specific scrape logic.

        Returns:
            List of raw listing dictionaries.
        """
        ...

    async def run(self) -> list[dict[str, Any]]:
        """Start the browser, run the scrape, stop the browser.

        Catches all exceptions so a single failing source never crashes the pipeline.

        Returns:
            List of raw listing dictionaries (empty on failure).
        """
        try:
            await self._start_browser()
            results = await self.scrape()
            logger.info("%s finished: %d listings collected", self.SOURCE_NAME, len(results))
            return results
        except Exception as exc:
            logger.error("%s scrape failed: %s", self.SOURCE_NAME, exc, exc_info=True)
            return []
        finally:
            await self._stop_browser()
