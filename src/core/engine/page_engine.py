import uuid
from dataclasses import dataclass
from typing import Literal, Optional
from playwright.sync_api import BrowserContext, Locator, Page
from settings import get_config
from src.functions.locators import fetch_locators, get_entry, get_locator
from src.functions.logger import Logger


log = Logger(name='page-engine')


@dataclass
class PageEngine:

    """
    Page helpers that resolve element names through the POM of the current screen.

    The engine does not own the browser: in tests the ``engine`` fixture wraps the
    per-test ``page`` from pytest-playwright, in scripts use ``BrowserManager``.
    Switch screens after a navigation with ``engine.screen = "Dashboard"``.
    """

    page: Page
    screen: Optional[str] = None

    @property
    def context(self) -> BrowserContext:
        return self.page.context

    def get_web(self, url: str) -> None:
        # Relative URLs resolve against the context base_url (--base-url or the base_url fixture).
        self.page.goto(url)
        log.fire(message=f'web opened: {url} using: {self.screen} screen')

    def get_element(self, name: str, timeout: int = 10_000) -> Locator:
        """
        Resolve an element by name.

        A name defined in the current screen's POM uses that entry. Any other name is
        matched against user-facing attributes, in Playwright's recommended order:
        label, placeholder, title, then data-testid.
        """
        if self.screen and name in fetch_locators(self.screen):
            locator = get_locator(self.page, self.screen, name)
        else:
            locator = self._user_facing(name)
        # A Locator is a lazy query and always truthy, so wait to fail fast with a clear timeout.
        locator.wait_for(state="attached", timeout=timeout)
        log.fire(message=f'element used: {name}')
        return locator

    def _user_facing(self, name: str) -> Locator:
        page = self.page
        return (
            page.get_by_label(name, exact=True)
            .or_(page.get_by_placeholder(name, exact=True))
            .or_(page.get_by_title(name, exact=True))
            .or_(page.get_by_test_id(name))
        ).first

    def get_dynamic_element(self, attribute: str, name: str) -> Locator:
        # explanation ............ //*[contains(@<attribute>, <value of name>)]
        # example ................ //*[contains(@name, "btnK")]
        entry = get_entry(self.screen, name)
        path = f"//*[contains(@{attribute}, '{entry.value}')]"
        return self.page.locator(f"xpath={path}")

    def wait_for_element(self, name: str, timeout: int = 5_000) -> Locator:
        locator = get_locator(self.page, self.screen, name)
        locator.wait_for(state="visible", timeout=timeout)
        log.fire(message=f'waiting for element: {name}')
        return locator

    def get_screenshot(self, name: Optional[str] = None) -> str:
        directory = get_config().SCREENSHOTS_DIR
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{name or uuid.uuid4()}.png"
        self.page.screenshot(path=str(path))
        return str(path)

    def dropdown(self, name: str, label: str) -> None:
        self.get_element(name).select_option(label=label)

    def count_elements(self, name: str, tag: str) -> int:
        count = self.get_element(name).locator(tag).count()
        log.fire(message=f'{count} {tag} elements in {name}')
        return count

    def count_rows(self, name: str, structure: str) -> int:
        return self.get_element(name).locator(structure).count()

    def press_keyboard_key(self, key: str, modifier: str = "Control") -> None:
        self.page.keyboard.press(f"{modifier}+{key}" if modifier else key)

    def scroll_page(self, direction: Literal['up', 'down'], px: int) -> None:
        match direction:
            case "up":
                self.page.mouse.wheel(0, -px)
            case "down":
                self.page.mouse.wheel(0, px)

    def switch_to_new_tab(self, url: Optional[str] = None) -> Page:
        """Open a new tab (optionally at url) and make it the engine's page."""
        self.page = self.context.new_page()
        if url:
            self.page.goto(url)
        log.fire(message=f'switched to new tab {url or ""}')
        return self.page

    def switch_to_main_tab(self) -> Page:
        self.page = self.context.pages[0]
        self.page.bring_to_front()
        return self.page
