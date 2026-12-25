from pathlib import Path
import pytest
from src.functions.local_locators import fetch_local_locators, local_locators_path


def test_reads_screen_file(tmp_path: Path) -> None:
    (tmp_path / "Login.yaml").write_text("user:\n  strategy: ID\n  value: username\n", encoding="utf-8")

    assert fetch_local_locators("Login", tmp_path) == {"user": {"strategy": "ID", "value": "username"}}


def test_path_is_screen_name_dot_yaml(tmp_path: Path) -> None:
    assert local_locators_path("Login", tmp_path) == tmp_path / "Login.yaml"


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="No locator file for screen 'Login'"):
        fetch_local_locators("Login", tmp_path)


def test_invalid_yaml(tmp_path: Path) -> None:
    (tmp_path / "Login.yaml").write_text("user: [unclosed", encoding="utf-8")

    with pytest.raises(ValueError, match="not valid YAML"):
        fetch_local_locators("Login", tmp_path)


def test_top_level_must_be_an_object(tmp_path: Path) -> None:
    (tmp_path / "Login.yaml").write_text("- user\n- password\n", encoding="utf-8")

    with pytest.raises(ValueError, match="must map element names"):
        fetch_local_locators("Login", tmp_path)


def test_empty_file_has_no_locators(tmp_path: Path) -> None:
    (tmp_path / "Login.yaml").write_text("# nothing yet\n", encoding="utf-8")

    assert fetch_local_locators("Login", tmp_path) == {}


def test_yaml_tags_cannot_build_python_objects(tmp_path: Path) -> None:
    (tmp_path / "Login.yaml").write_text("user: !!python/object/apply:os.system [echo hi]\n", encoding="utf-8")

    with pytest.raises(ValueError, match="not valid YAML"):
        fetch_local_locators("Login", tmp_path)


def test_screen_is_required(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="screen is required"):
        fetch_local_locators("", tmp_path)


def test_repository_locator_files_are_valid() -> None:
    """The demo screens shipped in locators/ must load through the real validation."""
    from src.functions.locators import LocatorEntry

    directory = Path(__file__).resolve().parents[2] / "locators"
    assert list(directory.glob("*.yaml")), f"no locator files in {directory}"
    for path in directory.glob("*.yaml"):
        for name, raw in fetch_local_locators(path.stem, directory).items():
            assert LocatorEntry.model_validate(raw), f"{path}: {name}"
