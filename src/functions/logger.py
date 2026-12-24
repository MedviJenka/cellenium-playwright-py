import os
import logfire
from dataclasses import dataclass
from functools import cache
from typing import Literal, Optional
from settings import get_config


LogLevel = Literal["info", "error", "debug", "warning", "fatal"]


@cache
def _logfire() -> logfire.Logfire:
    """Configure logfire once per process - every xdist worker is its own process."""
    token = get_config().LOGFIRE_TOKEN
    return logfire.configure(
        token=token.get_secret_value() if token else None,
        send_to_logfire="if-token-present",
        environment=get_config().APP_ENV,
        console=False,
    )


@dataclass
class Logger:

    name: str

    @property
    def config(self) -> logfire.Logfire:
        return _logfire()

    def fire(self, message: str, level: Optional[LogLevel] = 'info', **attributes: object) -> None:
        # The worker id makes interleaved parallel logs traceable to one xdist process.
        attributes.setdefault("worker", os.environ.get("PYTEST_XDIST_WORKER", "main"))
        with self.config.span(self.name):
            match level:
                case "error":
                    self.config.error(message, **attributes)
                case "debug":
                    self.config.debug(message, **attributes)
                case "warning":
                    self.config.warning(message, **attributes)
                case "fatal":
                    self.config.fatal(message, **attributes)
                case _:
                    self.config.info(message, **attributes)
