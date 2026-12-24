from pathlib import Path
from types import SimpleNamespace
from src.core.engine.page_engine import PageEngine
from tests.unit.conftest import ConfigFactory


class StubPage:
    def __init__(self) -> None:
        self.saved_path: Path | None = None
        self.keys: list[str] = []
        self.wheel: list[tuple[int, int]] = []
        self.keyboard = SimpleNamespace(press=self.keys.append)
        self.mouse = SimpleNamespace(wheel=lambda x, y: self.wheel.append((x, y)))

    def screenshot(self, *, path: str) -> None:
        self.saved_path = Path(path)
        self.saved_path.write_bytes(b"png")


def test_get_screenshot_creates_directory_and_returns_saved_path(make_config: ConfigFactory) -> None:
    config = make_config()
    page = StubPage()

    screenshot = PageEngine(page=page).get_screenshot("home")

    expected = config.SCREENSHOTS_DIR / "home.png"
    assert screenshot == str(expected)
    assert page.saved_path == expected
    assert expected.read_bytes() == b"png"


def test_unnamed_screenshots_never_collide(make_config: ConfigFactory) -> None:
    make_config()
    engine = PageEngine(page=StubPage())

    assert engine.get_screenshot() != engine.get_screenshot()


def test_keyboard_shortcut_defaults_to_control() -> None:
    page = StubPage()
    engine = PageEngine(page=page)

    engine.press_keyboard_key("a")
    engine.press_keyboard_key("Enter", modifier="")

    assert page.keys == ["Control+a", "Enter"]


def test_scroll_direction() -> None:
    page = StubPage()
    engine = PageEngine(page=page)

    engine.scroll_page("down", 300)
    engine.scroll_page("up", 100)

    assert page.wheel == [(0, 300), (0, -100)]
