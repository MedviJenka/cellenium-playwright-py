from pathlib import Path
import pytest
from src.functions.local_locators import fetch_local_locators, local_locators_path


def test_reads_screen_file(tmp_path: Path) -> None:
    (tmp_path / "Login.json").write_text('{"user": {"strategy": "ID", "value": "username"}}', encoding="utf-8")

    assert fetch_local_locators("Login", tmp_path) == {"user": {"strategy": "ID", "value": "username"}}


def test_path_is_screen_name_dot_json(tmp_path: Path) -> None:
    assert local_locators_path("Login", tmp_path) == tmp_path / "Login.json"


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="No locator file for screen 'Login'"):
        fetch_local_locators("Login", tmp_path)


def test_invalid_json(tmp_path: Path) -> None:
    (tmp_path / "Login.json").write_text("{not json", encoding="utf-8")

    with pytest.raises(ValueError, match="not valid JSON"):
        fetch_local_locators("Login", tmp_path)


def test_top_level_must_be_an_object(tmp_path: Path) -> None:
    (tmp_path / "Login.json").write_text("[]", encoding="utf-8")

    with pytest.raises(ValueError, match="must contain a JSON object"):
        fetch_local_locators("Login", tmp_path)


def test_screen_is_required(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="screen is required"):
        fetch_local_locators("", tmp_path)


def test_repository_locator_files_are_valid() -> None:
    """The demo screens shipped in locators/ must load through the real validation."""
    from src.functions.locators import LocatorEntry

    directory = Path(__file__).resolve().parents[2] / "locators"
    assert list(directory.glob("*.json")), f"no locator files in {directory}"
    for path in directory.glob("*.json"):
        for name, raw in fetch_local_locators(path.stem, directory).items():
            assert LocatorEntry.model_validate(raw), f"{path}: {name}"
