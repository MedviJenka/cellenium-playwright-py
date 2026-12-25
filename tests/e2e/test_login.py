import re
import pytest
from playwright.sync_api import expect
from src.core.engine.page_engine import PageEngine


@pytest.mark.screen("Login")
class TestLogin:

    def test_page_shows_sign_in_heading(self, engine: PageEngine) -> None:
        engine.get_web("login.html")
        expect(engine.get_element("title")).to_have_text("Sign in")
        expect(engine.page).to_have_title(re.compile("Sign in"))

    def test_valid_credentials_open_dashboard(self, engine: PageEngine) -> None:
        engine.get_web("login.html")
        engine.get_element("username").fill("demo")
        engine.get_element("password").fill("secret")
        engine.get_element("submit").click()

        expect(engine.page).to_have_url(re.compile(r"dashboard\.html\?user=demo$"))
        engine.screen = "Dashboard"
        expect(engine.get_element("welcome")).to_have_text("Welcome, demo")

    @pytest.mark.parametrize(("username", "password", "message"), [
        ("demo", "wrong", "Invalid username or password"),
        ("nobody", "secret", "Invalid username or password"),
        ("", "secret", "Username and password are required"),
        ("demo", "", "Username and password are required"),
    ])
    def test_invalid_credentials_show_error(self, engine: PageEngine, username: str, password: str, message: str) -> None:
        engine.get_web("login.html")
        engine.get_element("username").fill(username)
        engine.get_element("password").fill(password)
        engine.get_element("submit").click()

        expect(engine.wait_for_element("error")).to_have_text(message)
        expect(engine.page).to_have_url(re.compile(r"login\.html$"))


@pytest.mark.parametrize("engine", ["Login"], indirect=True)
def test_screen_by_indirect_parametrize(engine: PageEngine) -> None:
    """The source repo's style of choosing the screen still works."""
    engine.get_web("login.html")
    expect(engine.get_element("submit")).to_be_visible()


def test_names_outside_the_pom_fall_back_to_user_facing_locators(engine: PageEngine) -> None:
    """No screen set: "Username" matches the field's <label>, "login-submit" its data-testid."""
    engine.get_web("login.html")
    engine.get_element("Username").fill("demo")
    expect(engine.page.locator("#username")).to_have_value("demo")
    expect(engine.get_element("login-submit")).to_have_text("Sign in")


def test_unknown_name_fails_within_the_timeout(engine: PageEngine) -> None:
    engine.get_web("login.html")
    with pytest.raises(Exception, match="Timeout 500ms"):
        engine.get_element("No such thing", timeout=500)
