from pathlib import Path
import pytest
from playwright.sync_api import expect
from src.core.engine.page_engine import PageEngine


class TestDashboard:

    def test_lists_all_orders(self, logged_in: PageEngine) -> None:
        assert logged_in.count_rows("orders", "tbody tr") == 5
        assert logged_in.count_elements("orders", "th") == 4
        expect(logged_in.get_element("summary")).to_have_text("Showing 5 orders")

    @pytest.mark.parametrize(("status", "rows"), [("Open", 2), ("Shipped", 3), ("All", 5)])
    def test_status_filter(self, logged_in: PageEngine, status: str, rows: int) -> None:
        logged_in.dropdown("status_filter", status)

        expect(logged_in.get_element("orders").locator("tbody tr:visible")).to_have_count(rows)
        expect(logged_in.get_element("summary")).to_have_text(f"Showing {rows} orders")

    def test_about_link_opens_new_tab(self, logged_in: PageEngine) -> None:
        with logged_in.context.expect_page() as new_tab:
            logged_in.get_element("about_link").click()
        expect(new_tab.value.get_by_role("heading")).to_have_text("About this demo")

        logged_in.switch_to_main_tab()
        expect(logged_in.get_element("welcome")).to_have_text("Welcome, demo")

    def test_switch_to_new_tab_and_back(self, logged_in: PageEngine) -> None:
        tab = logged_in.switch_to_new_tab("about.html")
        assert logged_in.page is tab
        expect(tab).to_have_title("Cellenium Demo - About")

        main = logged_in.switch_to_main_tab()
        expect(main).to_have_title("Cellenium Demo - Orders")

    def test_dynamic_element_matches_attribute(self, logged_in: PageEngine) -> None:
        # builds //*[contains(@name, 'status')] from the value of the "status_filter" entry
        expect(logged_in.get_dynamic_element("name", "status_filter")).to_have_count(1)

    def test_scroll_reaches_footer(self, logged_in: PageEngine) -> None:
        footer = logged_in.get_element("footer")
        expect(footer).not_to_be_in_viewport()

        logged_in.scroll_page("down", 5_000)
        expect(footer).to_be_in_viewport()

        logged_in.scroll_page("up", 5_000)
        expect(logged_in.get_element("welcome")).to_be_in_viewport()

    def test_logout_returns_to_login(self, logged_in: PageEngine) -> None:
        logged_in.get_element("logout").click()
        logged_in.screen = "Login"
        expect(logged_in.get_element("title")).to_have_text("Sign in")

    def test_screenshot_is_saved(self, logged_in: PageEngine, worker_id: str) -> None:
        path = Path(logged_in.get_screenshot(f"dashboard-{worker_id}"))
        assert path.is_file()
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
