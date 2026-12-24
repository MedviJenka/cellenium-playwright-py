from pathlib import Path
import gspread
import pytest
from src.functions import sheets
from tests.unit.conftest import ConfigFactory


SHEET_URL = "https://docs.google.com/spreadsheets/d/sheet-id/edit"


class Worksheet:
    def __init__(self, rows: list[list[str]]) -> None:
        self.rows = rows

    def get_all_values(self) -> list[list[str]]:
        return self.rows


@pytest.fixture
def spreadsheet(monkeypatch: pytest.MonkeyPatch) -> dict:
    """A fake service-account client; tabs maps screen names to rows."""
    state: dict = {"tabs": {}, "selected": [], "credentials": None}

    class Spreadsheet:
        def worksheet(self, screen: str) -> Worksheet:
            state["selected"].append(screen)
            if screen not in state["tabs"]:
                raise gspread.WorksheetNotFound(screen)
            return Worksheet(state["tabs"][screen])

    class Client:
        def open_by_url(self, url: str) -> Spreadsheet:
            assert url == SHEET_URL
            return Spreadsheet()

    def service_account(*, filename: str) -> Client:
        state["credentials"] = filename
        return Client()

    monkeypatch.setattr(sheets.gspread, "service_account", service_account)
    return state


def test_reads_only_the_selected_screen(make_config: ConfigFactory, spreadsheet: dict, tmp_path: Path) -> None:
    make_config(GOOGLE_SHEETS_URL=SHEET_URL)
    spreadsheet["tabs"]["Google"] = [
        ["Name", "Locator", "Type", "Actions", "Comments"],
        ["search", "name", " q ", "fill", "Google search input"],
        ["", "CSS", "ignored", "", ""],
    ]

    entries = sheets.fetch_sheet_locators("Google", credentials_path=tmp_path / "credentials.json")

    assert spreadsheet["selected"] == ["Google"]
    assert spreadsheet["credentials"] == str(tmp_path / "credentials.json")
    assert entries == {"search": {"strategy": "NAME", "value": "q", "actions": "fill", "comments": "Google search input"}}


def test_empty_worksheet_has_no_locators(make_config: ConfigFactory, spreadsheet: dict) -> None:
    make_config(GOOGLE_SHEETS_URL=SHEET_URL)
    spreadsheet["tabs"]["Empty"] = []

    assert sheets.fetch_sheet_locators("Empty") == {}


def test_missing_worksheet_is_a_value_error(make_config: ConfigFactory, spreadsheet: dict) -> None:
    make_config(GOOGLE_SHEETS_URL=SHEET_URL)

    with pytest.raises(ValueError, match="No worksheet named 'Nope'"):
        sheets.fetch_sheet_locators("Nope")


def test_screen_is_required(make_config: ConfigFactory) -> None:
    make_config(GOOGLE_SHEETS_URL=SHEET_URL)

    with pytest.raises(ValueError, match="screen"):
        sheets.fetch_sheet_locators(None)


def test_sheet_url_is_required(make_config: ConfigFactory, spreadsheet: dict) -> None:
    make_config()

    with pytest.raises(ValueError, match="GOOGLE_SHEETS_URL is not set"):
        sheets.fetch_sheet_locators("Google")
    assert spreadsheet["credentials"] is None
