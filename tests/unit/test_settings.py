from pathlib import Path
import pytest
from settings import _Config, _env_encoding


ENV_NAMES = (
    "APP_ENV", "TEST_HEADLESS", "LOCATOR_SOURCE", "GOOGLE_SHEETS_URL", "GOOGLE_SHEETS",
    "OPENAI_API_KEY", "OPENAI_MODEL", "LOGFIRE_TOKEN",
)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_defaults_need_no_configuration() -> None:
    config = _Config(_env_file=None)

    assert config.TEST_HEADLESS is True
    assert config.LOCATOR_SOURCE == "auto"
    assert config.LOCATORS_DIR == Path("locators")
    assert config.GOOGLE_SHEETS_URL is None
    assert config.OPENAI_API_KEY is None
    assert config.LOGFIRE_TOKEN is None


def test_blank_secrets_count_as_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("LOGFIRE_TOKEN", "   ")
    monkeypatch.setenv("GOOGLE_SHEETS_URL", "")

    config = _Config(_env_file=None)

    assert config.OPENAI_API_KEY is None
    assert config.LOGFIRE_TOKEN is None
    assert config.GOOGLE_SHEETS_URL is None


def test_secret_values_are_masked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")

    config = _Config(_env_file=None)

    assert config.OPENAI_API_KEY.get_secret_value() == "sk-test"
    assert "sk-test" not in repr(config)


def test_legacy_google_sheets_name_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_SHEETS", "https://docs.google.com/spreadsheets/d/id/edit")

    assert _Config(_env_file=None).GOOGLE_SHEETS_URL == "https://docs.google.com/spreadsheets/d/id/edit"


def test_litellm_model_prefix_is_stripped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_MODEL", "openai/gpt-5.5")

    assert _Config(_env_file=None).OPENAI_MODEL == "gpt-5.5"


@pytest.mark.parametrize(("encoding", "expected"), [("utf-16", "utf-16"), ("utf-8", "utf-8-sig"), ("utf-8-sig", "utf-8-sig")])
def test_env_encoding_is_detected(tmp_path: Path, encoding: str, expected: str) -> None:
    env = tmp_path / ".env"
    env.write_text("APP_ENV=qa\n", encoding=encoding)

    assert _env_encoding(env) == expected


def test_utf16_env_file_is_read(tmp_path: Path) -> None:
    """Windows PowerShell 5.1 `echo KEY=value > .env` writes UTF-16."""
    env = tmp_path / ".env"
    env.write_text("APP_ENV=qa\nTEST_HEADLESS=false\n", encoding="utf-16")

    config = _Config(_env_file=env, _env_file_encoding=_env_encoding(env))

    assert config.APP_ENV == "qa"
    assert config.TEST_HEADLESS is False


def test_missing_env_file_defaults_to_utf8(tmp_path: Path) -> None:
    assert _env_encoding(tmp_path / "missing.env") == "utf-8"
