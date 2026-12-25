"""
Read Page Object Model locators from a YAML file per screen: ``<LOCATORS_DIR>/<screen>.yaml``.

The file maps element names to their locator fields::

    username:
      strategy: ID
      value: username
      actions: fill          # optional
      comments: login field  # optional
"""

from pathlib import Path
from typing import Optional
import yaml
from settings import get_config


def local_locators_path(screen: str, directory: Optional[Path] = None) -> Path:
    return (directory or get_config().LOCATORS_DIR) / f"{screen}.yaml"


def fetch_local_locators(screen: Optional[str], directory: Optional[Path] = None) -> dict[str, dict[str, str]]:
    """Read the raw locator entries of one screen; validation happens in locators.py."""
    if not screen:
        raise ValueError('screen is required to select a locators/<screen>.yaml file')

    path = local_locators_path(screen, directory)
    if not path.is_file():
        raise ValueError(f"No locator file for screen {screen!r}: {path} does not exist")

    try:
        # safe_load builds only plain data (dicts, lists, strings), never Python objects.
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ValueError(f"{path} is not valid YAML: {e}") from e

    if data is None:  # empty file
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must map element names to {{strategy, value}}")
    return data
