"""
Launch a Playwright browser/context/page outside pytest (scripts, notebooks).

Tests do not need this: the pytest-playwright fixtures give every xdist worker one
browser and every test a fresh context and page. One-time setup: `playwright install chromium`.

    with BrowserManager(headless=True) as page:
        engine = PageEngine(page=page, screen="Login")
        engine.get_web("https://example.com")
"""

from dataclasses import dataclass, field
from typing import Literal, Optional, Self
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright
from settings import get_config


@dataclass
class BrowserManager:

    """
    :param headless: run without a window; defaults to TEST_HEADLESS.
    :param browser_name: one of "chromium", "firefox", "webkit".
    :param http_credentials: optional {"username": ..., "password": ...} for HTTP basic
        auth - Playwright only accepts this at context-creation time.
    :param base_url: lets PageEngine.get_web take relative URLs.
    """

    headless: Optional[bool] = None
    browser_name: Literal["chromium", "firefox", "webkit"] = "chromium"
    http_credentials: Optional[dict] = None
    base_url: Optional[str] = None
    playwright: Playwright = field(init=False, repr=False)
    browser: Browser = field(init=False, repr=False)
    context: BrowserContext = field(init=False, repr=False)
    page: Page = field(init=False, repr=False)

    def start(self) -> Self:
        headless = get_config().TEST_HEADLESS if self.headless is None else self.headless
        self.playwright = sync_playwright().start()
        try:
            self.browser = getattr(self.playwright, self.browser_name).launch(headless=headless)
            self.context = self.browser.new_context(http_credentials=self.http_credentials, base_url=self.base_url)
            self.page = self.context.new_page()
        except Exception:
            self.playwright.stop()
            raise
        return self

    def teardown(self) -> None:
        self.context.close()
        self.browser.close()
        self.playwright.stop()

    def __enter__(self) -> Page:
        return self.start().page

    def __exit__(self, *_: object) -> None:
        self.teardown()
