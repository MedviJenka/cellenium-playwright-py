"""
Read Page Object Model locators directly from Google Sheets.

Uses gspread with a service-account credentials.json (no "anyone with the
link" sharing required) - the sheet just needs to be shared with the service
account's client_email (see credentials.json) as a Viewer.

Each worksheet (tab) in the spreadsheet is one screen. Callers select the
worksheet by passing the same screen name used by ``PageEngine``.

Sheet columns (per the QA team's POM sheet):
    name     - identifier used to look up the locator in code
    locator  - the strategy, e.g. NAME / XPATH / ID / CSS
    type     - the actual locator value (confusingly named, but matches the sheet)
    actions  - optional
    comments - optional
"""

import gspread
from pathlib import Path
from typing import Optional
from src.functions.logger import Logger
from settings import get_config


log = Logger('sheets-logic')


def _parse_worksheet(worksheet: gspread.Worksheet) -> dict[str, dict[str, str]]:

    rows = worksheet.get_all_values()

    if not rows:
        log.fire(message='no rows were found', level='debug')
        return {}

    header = [h.strip().lower() for h in rows[0]]
    locators: dict[str, dict[str, str]] = {}

    for row in rows[1:]:
        record = dict(zip(header, row))
        name = record.get("name", "").strip()
        if not name:
            continue
        locators[name] = {
            "strategy": record.get("locator", "").strip().upper(),
            "value": record.get("type", "").strip(),
            "actions": record.get("actions", "").strip(),
            "comments": record.get("comments", "").strip(),
        }
    return locators


def fetch_sheet_locators(screen: Optional[str] = None, credentials_path: Optional[Path] = None) -> dict[str, dict[str, str]]:
    """Read all locator rows from one worksheet selected by screen name."""
    if not screen:
        message = 'screen is required to select a Google Sheets worksheet'
        log.fire(message=message, level='error')
        raise ValueError(message)

    config = get_config()
    if not config.GOOGLE_SHEETS_URL:
        raise ValueError(f"GOOGLE_SHEETS_URL is not set, so screen {screen!r} cannot be read from Google Sheets")

    gc = gspread.service_account(filename=str(credentials_path or config.CREDENTIALS_JSON))
    spreadsheet = gc.open_by_url(config.GOOGLE_SHEETS_URL)

    try:
        worksheet = spreadsheet.worksheet(screen)
    except gspread.WorksheetNotFound as e:
        message = f"No worksheet named {screen!r} in the configured Google Sheet"
        log.fire(message, level='error')
        raise ValueError(message) from e

    return _parse_worksheet(worksheet)
