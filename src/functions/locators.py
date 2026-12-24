from collections.abc import Callable
from functools import cache
from typing import Literal
from playwright.sync_api import Locator, Page
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator
from settings import get_config
from src.functions.local_locators import fetch_local_locators, local_locators_path
from src.functions.sheets import fetch_sheet_locators


Strategy = Literal["NAME", "XPATH", "ID", "CSS", "CLASS_NAME", "LINK_TEXT", "TAG_NAME", "TEST_ID"]


class LocatorEntry(BaseModel):
    """One POM row: how to find a named element on a screen."""
    model_config = ConfigDict(frozen=True)

    strategy: Strategy
    value: str
    actions: str = ""
    comments: str = ""

    @field_validator("strategy", mode="before")
    @classmethod
    def _upper(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value


# Selenium's find_element silently returns the first match; Playwright locators are
# strict-mode by default and raise on multiple matches, so each strategy here resolves
# to the first match (via .first) to keep that same "resolve to one element" semantics.
LOCATOR_MAP: dict[str, Callable[[Page, str], Locator]] = {
    "NAME": lambda page, v: page.locator(f'[name="{v}"]').first,
    "XPATH": lambda page, v: page.locator(f"xpath={v}").first,
    "ID": lambda page, v: page.locator(f'[id="{v}"]').first,
    "CSS": lambda page, v: page.locator(v).first,
    "CLASS_NAME": lambda page, v: page.locator(f".{v}").first,
    "LINK_TEXT": lambda page, v: page.get_by_text(v, exact=True).first,
    "TAG_NAME": lambda page, v: page.locator(v).first,
    "TEST_ID": lambda page, v: page.get_by_test_id(v).first,
}


def _read_raw(screen: str) -> dict[str, dict[str, str]]:
    config = get_config()
    match config.LOCATOR_SOURCE:
        case "local":
            return fetch_local_locators(screen)
        case "sheets":
            return fetch_sheet_locators(screen)
        case _:
            if local_locators_path(screen).is_file():
                return fetch_local_locators(screen)
            if config.GOOGLE_SHEETS_URL:
                return fetch_sheet_locators(screen)
            raise ValueError(
                f"No locators for screen {screen!r}: add {local_locators_path(screen)} "
                "or set GOOGLE_SHEETS_URL to read it from Google Sheets"
            )


@cache
def fetch_locators(screen: str | None) -> dict[str, LocatorEntry]:
    """
    All locator entries of one screen, read once per process.

    Every xdist worker is a separate process, so a parallel run reads each screen
    once per worker instead of once per element lookup (the Sheets API has a quota).
    """
    if not screen:
        raise ValueError("screen is required to look up locators")

    entries: dict[str, LocatorEntry] = {}
    for name, raw in _read_raw(screen).items():
        try:
            entries[name] = LocatorEntry.model_validate(raw)
        except ValidationError as e:
            raise ValueError(f"Invalid locator {name!r} on screen {screen!r}: {e.errors()[0]['msg']}") from e
    return entries


def get_entry(screen: str | None, name: str) -> LocatorEntry:
    """Look up a POM entry of the screen."""
    entries = fetch_locators(screen)
    if name not in entries:
        raise KeyError(f"No locator named {name!r} on screen {screen!r}")
    return entries[name]


def get_locator(page: Page, screen: str | None, name: str) -> Locator:
    """Resolve a POM entry to a Playwright Locator."""
    entry = get_entry(screen, name)
    return LOCATOR_MAP[entry.strategy](page, entry.value)
