from dotenv import load_dotenv
from functools import cache
from pathlib import Path
from typing import Literal
from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE = Path('.env')


def _env_encoding(path: Path = ENV_FILE) -> str:
    """
    Detect the .env encoding from its BOM.

    Windows PowerShell 5.1 writes UTF-16 with `echo KEY=value > .env`, which a UTF-8 reader cannot parse.
    """
    try:
        head = path.read_bytes()[:2]
    except OSError:
        return 'utf-8'
    return 'utf-16' if head in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'


# Exports .env into os.environ too, so libraries that read their own variables (e.g. the OpenAI SDK) see them.
load_dotenv(ENV_FILE, encoding=_env_encoding())


class _Config(BaseSettings):

    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding=_env_encoding(), extra='allow')

    APP_ENV:          str                                = Field(default='dev',                     description='environment label attached to logs')
    TEST_HEADLESS:    bool                               = Field(default=True,                      description='run browsers without a window unless --headed is passed')
    SCREENSHOTS_DIR:  Path                               = Field(default=Path('data/screenshots'),  description='where PageEngine.get_screenshot saves files')

    LOCATOR_SOURCE:   Literal['auto', 'local', 'sheets'] = Field(default='auto',                    description='auto: locators/<screen>.json if present, else Google Sheets')
    LOCATORS_DIR:     Path                               = Field(default=Path('locators'),          description='folder with one <screen>.json locator file per screen')
    GOOGLE_SHEETS_URL: str | None                        = Field(default=None,                      description='Google Sheets edit URL of the locator spreadsheet',
                                                                 validation_alias=AliasChoices('GOOGLE_SHEETS_URL', 'GOOGLE_SHEETS'))
    CREDENTIALS_JSON: Path                               = Field(default=Path('credentials.json'),  description='Google service-account key used to read the sheet')

    OPENAI_API_KEY:   SecretStr | None                   = Field(default=None,                      description='needed only by the vision check')
    OPENAI_MODEL:     str                                = Field(default='gpt-5.5',                 description='vision-capable OpenAI model')
    LOGFIRE_TOKEN:    SecretStr | None                   = Field(default=None,                      description='logs stay local when empty')

    @field_validator('GOOGLE_SHEETS_URL', 'OPENAI_API_KEY', 'LOGFIRE_TOKEN', mode='before')
    @classmethod
    def _blank_is_unset(cls, value: object) -> object:
        """An empty CI secret or a blank .env line means "not configured"."""
        return None if isinstance(value, str) and not value.strip() else value

    @field_validator('OPENAI_MODEL')
    @classmethod
    def _strip_litellm_prefix(cls, value: str) -> str:
        """Accept the CrewAI/LiteLLM style 'openai/<model>' used by the original cellenium .env."""
        return value.removeprefix('openai/')


@cache
def get_config() -> _Config:
    return _Config()


Config = get_config()
