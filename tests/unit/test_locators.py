import json
from dataclasses import dataclass, field
from pathlib import Path
import pytest
from src.functions import locators
from tests.unit.conftest import ConfigFactory


@dataclass
class FakeLocator:
    call: tuple
    first_taken: bool = False

    @property
    def first(self) -> "FakeLocator":
        self.first_taken = True
        return self


@dataclass
class FakePage:
    """Records which Playwright locator method each strategy calls."""
    calls: list[tuple] = field(default_factory=list)

    def locator(self, selector: str) -> FakeLocator:
        return self._record("locator", selector)

    def get_by_text(self, text: str, exact: bool = False) -> FakeLocator:
        return self._record("get_by_text", text, exact)

    def get_by_test_id(self, test_id: str) -> FakeLocator:
        return self._record("get_by_test_id", test_id)

    def _record(self, *call: object) -> FakeLocator:
        self.calls.append(call)
        return FakeLocator(call=call)


def write_screen(directory: Path, screen: str, entries: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / f"{screen}.json").write_text(json.dumps(entries), encoding="utf-8")


@pytest.mark.parametrize(("strategy", "value", "expected"), [
    ("NAME", "q", ("locator", '[name="q"]')),
    ("XPATH", "//input", ("locator", "xpath=//input")),
    ("ID", "main", ("locator", '[id="main"]')),
    ("CSS", "form > input", ("locator", "form > input")),
    ("CLASS_NAME", "error", ("locator", ".error")),
    ("LINK_TEXT", "About", ("get_by_text", "About", True)),
    ("TAG_NAME", "h1", ("locator", "h1")),
    ("TEST_ID", "submit", ("get_by_test_id", "submit")),
])
def test_every_strategy_resolves_to_the_first_match(
    make_config: ConfigFactory, strategy: str, value: str, expected: tuple
) -> None:
    config = make_config()
    write_screen(config.LOCATORS_DIR, "Home", {"element": {"strategy": strategy, "value": value}})
    page = FakePage()

    locator = locators.get_locator(page, "Home", "element")

    assert page.calls == [expected]
    assert locator.first_taken


def test_strategy_is_case_insensitive(make_config: ConfigFactory) -> None:
    config = make_config()
    write_screen(config.LOCATORS_DIR, "Home", {"search": {"strategy": " name ", "value": "q"}})

    assert locators.get_entry("Home", "search").strategy == "NAME"


def test_unknown_strategy_is_rejected(make_config: ConfigFactory) -> None:
    config = make_config()
    write_screen(config.LOCATORS_DIR, "Home", {"search": {"strategy": "SHADOW", "value": "q"}})

    with pytest.raises(ValueError, match="Invalid locator 'search' on screen 'Home'"):
        locators.fetch_locators("Home")


def test_missing_element_name_raises_key_error(make_config: ConfigFactory) -> None:
    config = make_config()
    write_screen(config.LOCATORS_DIR, "Home", {"search": {"strategy": "NAME", "value": "q"}})

    with pytest.raises(KeyError, match="No locator named 'missing' on screen 'Home'"):
        locators.get_entry("Home", "missing")


def test_screen_is_required(make_config: ConfigFactory) -> None:
    make_config()

    with pytest.raises(ValueError, match="screen is required"):
        locators.fetch_locators(None)


class TestSourceSelection:

    SHEET_ROW = {"search": {"strategy": "NAME", "value": "from-sheet", "actions": "", "comments": ""}}

    @pytest.fixture
    def sheet_calls(self, monkeypatch: pytest.MonkeyPatch) -> list[str]:
        calls: list[str] = []
        monkeypatch.setattr(locators, "fetch_sheet_locators", lambda screen: calls.append(screen) or self.SHEET_ROW)
        return calls

    def test_auto_prefers_local_file(self, make_config: ConfigFactory, sheet_calls: list[str]) -> None:
        config = make_config(GOOGLE_SHEETS_URL="https://sheet")
        write_screen(config.LOCATORS_DIR, "Home", {"search": {"strategy": "NAME", "value": "from-file"}})

        assert locators.get_entry("Home", "search").value == "from-file"
        assert sheet_calls == []

    def test_auto_falls_back_to_sheets(self, make_config: ConfigFactory, sheet_calls: list[str]) -> None:
        make_config(GOOGLE_SHEETS_URL="https://sheet")

        assert locators.get_entry("Home", "search").value == "from-sheet"
        assert sheet_calls == ["Home"]

    def test_auto_without_any_source_explains_both_options(self, make_config: ConfigFactory, sheet_calls: list[str]) -> None:
        make_config()

        with pytest.raises(ValueError, match="add .*Home.json or set GOOGLE_SHEETS_URL"):
            locators.fetch_locators("Home")
        assert sheet_calls == []

    def test_sheets_mode_ignores_local_files(self, make_config: ConfigFactory, sheet_calls: list[str]) -> None:
        config = make_config(LOCATOR_SOURCE="sheets", GOOGLE_SHEETS_URL="https://sheet")
        write_screen(config.LOCATORS_DIR, "Home", {"search": {"strategy": "NAME", "value": "from-file"}})

        assert locators.get_entry("Home", "search").value == "from-sheet"

    def test_local_mode_never_calls_sheets(self, make_config: ConfigFactory, sheet_calls: list[str]) -> None:
        make_config(LOCATOR_SOURCE="local", GOOGLE_SHEETS_URL="https://sheet")

        with pytest.raises(ValueError, match="does not exist"):
            locators.fetch_locators("Home")
        assert sheet_calls == []

    def test_each_screen_is_read_once_per_process(self, make_config: ConfigFactory, sheet_calls: list[str]) -> None:
        make_config(GOOGLE_SHEETS_URL="https://sheet")

        for _ in range(3):
            locators.get_entry("Home", "search")
        locators.get_entry("Other", "search")

        assert sheet_calls == ["Home", "Other"]
