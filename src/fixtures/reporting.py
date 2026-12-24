import allure
import pytest
from collections.abc import Generator
from playwright.sync_api import Error as PlaywrightError


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Item) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    """Attach a screenshot of the page to the Allure report when a test body fails."""
    report = yield
    page = getattr(item, "funcargs", {}).get("page")
    if report.when == "call" and report.failed and page is not None:
        try:
            allure.attach(page.screenshot(full_page=True), name="failure screenshot", attachment_type=allure.attachment_type.PNG)
        except PlaywrightError:  # a crashed page must not abort the whole session
            pass
    return report
