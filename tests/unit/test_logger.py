from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from src.functions import logger


class FakeLogfire:
    def __init__(self) -> None:
        self.records: list[tuple[str, str, dict]] = []
        self.spans: list[str] = []

    @contextmanager
    def span(self, name: str):
        self.spans.append(name)
        yield

    def __getattr__(self, level: str):
        return lambda message, **attributes: self.records.append((level, message, attributes))


@pytest.fixture
def configure_calls(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    calls: list[dict] = []
    fake = FakeLogfire()
    monkeypatch.setattr(logger, "get_config", lambda: SimpleNamespace(LOGFIRE_TOKEN=None, APP_ENV="test"))
    monkeypatch.setattr(logger.logfire, "configure", lambda **kwargs: calls.append(kwargs) or fake)
    logger._logfire.cache_clear()
    yield calls
    logger._logfire.cache_clear()


def test_logfire_is_configured_once_per_process(configure_calls: list[dict]) -> None:
    logger.Logger(name="a").fire("one")
    logger.Logger(name="b").fire("two", level="error")

    assert configure_calls == [{"token": None, "send_to_logfire": "if-token-present", "environment": "test", "console": False}]


@pytest.mark.parametrize("level", ["info", "error", "debug", "warning", "fatal"])
def test_level_and_worker_are_recorded(configure_calls: list[dict], monkeypatch: pytest.MonkeyPatch, level: str) -> None:
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw3")
    log = logger.Logger(name="engine")

    log.fire("hello", level=level, element="search")

    fake = log.config
    assert fake.spans == ["engine"]
    assert fake.records == [(level, "hello", {"element": "search", "worker": "gw3"})]
