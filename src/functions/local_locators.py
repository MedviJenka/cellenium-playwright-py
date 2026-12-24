"""
Read Page Object Model locators from a JSON file per screen: ``<LOCATORS_DIR>/<screen>.json``.

The file maps element names to the same fields as a Google Sheets row::

    {
      "username": {"strategy": "ID", "value": "username", "actions": "fill", "comments": "login field"}
    }

``actions`` and ``comments`` are optional.
"""

import json
from pathlib import Path
from typing import Optional
from settings import get_config


def local_locators_path(screen: str, directory: Optional[Path] = None) -> Path:
    return (directory or get_config().LOCATORS_DIR) / f"{screen}.json"


def fetch_local_locators(screen: Optional[str], directory: Optional[Path] = None) -> dict[str, dict[str, str]]:
    """Read the raw locator entries of one screen; validation happens in locators.py."""
    if not screen:
        raise ValueError('screen is required to select a locators/<screen>.json file')

    path = local_locators_path(screen, directory)
    if not path.is_file():
        raise ValueError(f"No locator file for screen {screen!r}: {path} does not exist")

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ValueError(f"{path} is not valid JSON: {e}") from e

    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a JSON object of {{name: {{strategy, value}}}}")
    return data
