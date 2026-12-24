import pytest
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any
from settings import _Config
from src.core.ai import vision
from src.core.engine import page_engine
from src.functions import local_locators, locators, sheets


ConfigFactory = Callable[..., _Config]

# Modules that bind `get_config` at import time; patching each keeps unit tests independent of .env.
_CONFIG_USERS = (locators, local_locators, sheets, vision, page_engine)


@pytest.fixture
def make_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Generator[ConfigFactory]:
    """Build a config that ignores .env and the environment, and make every module use it."""

    def factory(**overrides: Any) -> _Config:
        values = {
            "LOCATORS_DIR": tmp_path / "locators",
            "SCREENSHOTS_DIR": tmp_path / "screenshots",
            "GOOGLE_SHEETS_URL": None,
            "OPENAI_API_KEY": None,
            "LOGFIRE_TOKEN": None,
            **overrides,
        }
        config = _Config(_env_file=None, **values)
        for module in _CONFIG_USERS:
            monkeypatch.setattr(module, "get_config", lambda: config)
        return config

    locators.fetch_locators.cache_clear()
    vision._client.cache_clear()
    yield factory
    locators.fetch_locators.cache_clear()
    vision._client.cache_clear()
