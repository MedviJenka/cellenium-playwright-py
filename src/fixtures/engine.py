import pytest
from playwright.sync_api import Page
from src.core.engine.page_engine import PageEngine


@pytest.fixture
def engine(page: Page, request: pytest.FixtureRequest) -> PageEngine:
    """
    PageEngine over this test's page. The locator screen comes from either:

        @pytest.mark.screen("Login")
        @pytest.mark.parametrize("engine", ["Login"], indirect=True)
    """
    screen = getattr(request, "param", None)
    if screen is None and (marker := request.node.get_closest_marker("screen")):
        screen = marker.args[0]
    return PageEngine(page=page, screen=screen)
