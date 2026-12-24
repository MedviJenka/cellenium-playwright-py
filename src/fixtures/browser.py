"""Browser fixtures layered on pytest-playwright (one browser per xdist worker, one context per test)."""

import shutil
import pytest
from typing import Any
from settings import get_config


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args: dict[str, Any], pytestconfig: pytest.Config) -> dict[str, Any]:
    """Headless follows TEST_HEADLESS unless --headed is passed on the command line."""
    headed = pytestconfig.getoption("--headed") or not get_config().TEST_HEADLESS
    return {**browser_type_launch_args, "headless": not headed}


@pytest.fixture(scope="session", autouse=True)
def delete_output_dir() -> None:
    """
    Replaces pytest-playwright's cleanup of --output, which runs in every xdist worker:
    a worker starting late would delete traces that a faster worker already saved.
    pytest_configure below cleans it once, in the controller, before any worker starts.
    """


def pytest_configure(config: pytest.Config) -> None:
    if hasattr(config, "workerinput"):  # an xdist worker; the controller already cleaned
        return
    output = config.getoption("--output", default=None)
    if output:
        shutil.rmtree(output, ignore_errors=True)
