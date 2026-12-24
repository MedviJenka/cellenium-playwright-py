import threading
import pytest
from collections.abc import Generator
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from src.core.engine.page_engine import PageEngine


SITE = Path(__file__).parent / "site"


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_: object) -> None:  # keep pytest output readable
        pass


@pytest.fixture(scope="session")
def demo_site() -> Generator[str]:
    """Serve tests/e2e/site on a free port. Each xdist worker is a process with its own session, so its own server."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(_QuietHandler, directory=str(SITE)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="session")
def base_url(demo_site: str) -> str:
    """pytest-playwright passes base_url to every context, so tests navigate with relative URLs."""
    return demo_site


@pytest.fixture
def logged_in(engine: PageEngine) -> PageEngine:
    """An engine already signed in and on the Dashboard screen."""
    engine.screen = "Login"
    engine.get_web("login.html")
    engine.get_element("username").fill("demo")
    engine.get_element("password").fill("secret")
    engine.get_element("submit").click()
    engine.page.wait_for_url("**/dashboard.html*")
    engine.screen = "Dashboard"
    return engine
