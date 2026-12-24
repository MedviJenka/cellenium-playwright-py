# Cellenium Playwright (Python)

A pytest + [Playwright](https://playwright.dev/python/) test framework that runs tests **in parallel** with [pytest-xdist](https://pytest-xdist.readthedocs.io/).

- Element locators live in a Page Object Model (POM): one JSON file per screen, or one Google Sheets tab per screen.
- An optional AI vision check asks an OpenAI model what a screenshot shows.

This is the Python 3.14 successor to [cellenium-playwright-ts](https://github.com/MedviJenka/cellenium-playwright-ts).

## Features

- **Parallel by default.** `-n auto` starts one worker process per CPU.
  - Each worker launches one browser.
  - Each test gets a fresh browser context and page.
  - Tests are spread freely across workers (`--dist loadgroup`).
- **`PageEngine` helpers**:
  - navigation, named elements, dynamic XPath elements
  - dropdowns, row counts, scrolling, keyboard shortcuts
  - tabs and screenshots
- **POM locators**:
  - from `locators/<Screen>.json` or Google Sheets
  - read once per screen per worker
- **Strategies:** `NAME`, `XPATH`, `ID`, `CSS`, `CLASS_NAME`, `LINK_TEXT`, `TAG_NAME`, `TEST_ID`.
- **Reports:**
  - Allure results on every run, with a screenshot attached when a test fails.
  - A Playwright trace and screenshot in `test-results/` for each failed test.
- **AI vision check** with OpenAI structured outputs, parsed into a typed `VisionSchema`.
- **Sample tests** run against a small local site that each worker serves itself, so CI needs no secrets.

## Requirements

- Python 3.14
- [`uv`](https://docs.astral.sh/uv/)

## Quick start

```sh
git clone https://github.com/MedviJenka/cellenium-playwright-py.git
cd cellenium-playwright-py
uv sync
uv run playwright install chromium     # on Linux CI: --with-deps chromium
uv run pytest
```

## Configuration

Copy `.env.example` to `.env`. Every setting is optional, and environment variables override `.env`.

| Setting | Default | Purpose |
|---|---|---|
| `TEST_HEADLESS` | `true` | Run browsers without a window. `--headed` always opens one. |
| `LOCATOR_SOURCE` | `auto` | `auto` uses `locators/<screen>.json` when it exists, otherwise Google Sheets. `local` and `sheets` force one source. |
| `LOCATORS_DIR` | `locators` | Folder for the JSON locator files. |
| `GOOGLE_SHEETS_URL` | empty | Edit URL of the locator spreadsheet. The older name `GOOGLE_SHEETS` also works. |
| `CREDENTIALS_JSON` | `credentials.json` | Google service-account key. |
| `OPENAI_API_KEY` | empty | Needed only for the vision check. Tests marked `vision` are skipped without it. |
| `OPENAI_MODEL` | `gpt-5.5` | A vision-capable model. The `openai/` prefix from the older `.env` is removed. |
| `LOGFIRE_TOKEN` | empty | Sends logs to Logfire. Without it, logs stay local. |
| `SCREENSHOTS_DIR` | `data/screenshots` | Where `get_screenshot` saves files. |

Never commit `.env` or `credentials.json`. `.gitignore` excludes both.

The `.env` file can be UTF-8 or UTF-16. Windows PowerShell 5.1 writes UTF-16 when you run `echo KEY=value > .env`, and the settings loader reads both.

## Locators (Page Object Model)

Tests refer to elements by name. The *screen* selects which set of names to use.

### JSON file per screen

`locators/Login.json`:

```json
{
  "username": {"strategy": "ID", "value": "username", "actions": "fill", "comments": "username field"},
  "submit":   {"strategy": "TEST_ID", "value": "login-submit"}
}
```

### Google Sheets

Each worksheet tab is one screen. The first row must contain these columns:

| Column | Purpose |
|---|---|
| `name` | Element name used by tests |
| `locator` | Strategy, such as `NAME`, `XPATH`, `ID` or `CSS` |
| `type` | Locator value. The column name is kept for compatibility with the original sheet. |
| `actions` | Optional |
| `comments` | Optional |

To set it up:

1. Save the service-account key as `credentials.json`.
2. Share the sheet with the key's `client_email` as a Viewer.
3. Set `GOOGLE_SHEETS_URL` to the sheet's edit URL.

Each worker reads a screen once and caches it, which keeps parallel runs well below the Sheets API quota.

## Writing tests

```python
import pytest
from playwright.sync_api import expect
from src.core.engine.page_engine import PageEngine


@pytest.mark.screen("Login")
def test_login(engine: PageEngine) -> None:
    engine.get_web("login.html")                 # relative to base_url
    engine.get_element("username").fill("demo")
    engine.get_element("password").fill("secret")
    engine.get_element("submit").click()

    engine.screen = "Dashboard"                  # switch screens after navigating
    expect(engine.get_element("welcome")).to_have_text("Welcome, demo")
```

- The screen can also come from `@pytest.mark.parametrize("engine", ["Login"], indirect=True)`, which is the style the original repo used.
- `engine.page` is the plain Playwright `Page`. Use it for anything the engine does not wrap.
- For your own application, pass `--base-url https://your.app`, or override the `base_url` fixture as `tests/e2e/conftest.py` does.
- Make every test independent. Any worker can run any test, in any order.

For scripts outside pytest:

```python
from src.core.engine.manager import BrowserManager
from src.core.engine.page_engine import PageEngine

with BrowserManager(headless=True, base_url="https://example.com") as page:
    PageEngine(page=page, screen="Home").get_web("/")
```

## Running

```sh
uv run pytest                            # everything, one worker per CPU
uv run pytest -n 4                       # 4 workers
uv run pytest -n 0 tests/e2e/test_login.py -k valid   # serial, for debugging
uv run pytest tests/e2e --headed -n 2    # watch 2 browsers side by side
uv run pytest --browser firefox --browser chromium    # every test on both (run `playwright install firefox` first)
uv run pytest -m "not vision"            # skip the AI check
```

To put tests on the same worker (for example, ones that share a slow class-scoped fixture), mark them with `@pytest.mark.xdist_group("name")`.

## Reports

- **Allure.** Results go to `allure-results/`, and a failed test has a full-page screenshot attached.
  - To view them: `npx allure-commandline@2.38.0 serve allure-results` (needs Java).
  - Results accumulate between runs, so delete the folder when you want a fresh start.
  - Do not use `--clean-alluredir` with `-n`: every worker would wipe the folder.
- **Playwright output.** `test-results/<test>/` keeps `trace.zip` and a screenshot for each failed test.
  - To open a trace: `uv run playwright show-trace test-results/<test>/trace.zip`.
  - The folder is cleaned once at the start of a run, by the xdist controller rather than by each worker, so a slow worker cannot delete another worker's traces.

## AI vision check

```python
from src.core.ai.vision import run_vision_agent

result = run_vision_agent(prompt="what is displayed?", image=[engine.get_screenshot()])
assert result.output.confidence_level > 80
```

The function sends the prompt and the images to OpenAI with structured outputs and returns `VisionSchema(input=..., output=...)`, as defined in `src/schemas/vision.py`. The output fields are:

- `human_language`
- `confidence_level` (0–100)
- `items_found`
- `colors`
- `names`
- `dates`

Images are sent as JPEG, at most 2048 px on the long side. The original repo used CrewAI for this check, but CrewAI does not support Python 3.14, so this version calls the OpenAI SDK directly.

## CI

`.github/workflows/tests.yml` runs these steps on Python 3.14:

1. Locked install (`uv sync --frozen`).
2. Install Chromium.
3. flake8.
4. The parallel test suite.
5. Upload the Allure report and the traces of failed tests as artifacts.

Add an `OPENAI_API_KEY` repository secret to include the vision test.

## Project layout

```text
settings.py                     environment-backed configuration
conftest.py                     registers the fixtures in src/fixtures
locators/                       JSON POM, one file per screen
src/core/engine/                PageEngine and BrowserManager
src/core/ai/                    vision check and image encoder
src/schemas/                    vision schemas
src/functions/                  locator resolution (JSON and Google Sheets) and the logfire logger
src/fixtures/                   browser, engine and Allure reporting fixtures
tests/unit/                     no browser, no network
tests/e2e/                      browser tests and the local demo site (tests/e2e/site)
.github/workflows/tests.yml     CI
```

## License

[ISC](LICENSE). Copyright © 2026 Jenia Petrusenko.
