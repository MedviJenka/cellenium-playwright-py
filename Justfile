# Run `just` to list recipes. Extra arguments pass through to pytest: `just e2e -k valid --headed`.
# Recipes are single commands that work in PowerShell (Windows) and sh (Linux/macOS).

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]
set dotenv-load := false

allure  := "npx --yes allure-commandline@2.38.0"
results := "allure-results"
report  := "allure-report"

# List recipes
default:
    @just --list --unsorted

# Install dependencies and the Chromium browser
install:
    uv sync
    uv run playwright install chromium

# ── test suites ───────────────────────────────────────────────

# Every test, one worker per CPU
test *args:
    uv run pytest {{args}}

# Unit tests only (no browser)
unit *args:
    uv run pytest tests/unit {{args}}

# Browser tests against the local demo site
e2e *args:
    uv run pytest tests/e2e {{args}}

# AI vision tests only (needs OPENAI_API_KEY in .env)
vision *args:
    uv run pytest -m vision {{args}}

# Everything except the AI vision tests
no-vision *args:
    uv run pytest -m "not vision" {{args}}

# Watch browsers run: e2e tests headed on 2 workers
headed *args:
    uv run pytest tests/e2e --headed -n 2 {{args}}

# One test or file, serially, for debugging: just debug tests/e2e/test_login.py -k valid
debug target *args:
    uv run pytest -n 0 {{target}} {{args}}

# Lint the same way CI does
lint:
    uvx --from flake8==7.4.1 flake8 settings.py conftest.py src tests --count --select=E9,F63,F7,F82 --show-source --statistics
    uvx --from flake8==7.4.1 flake8 settings.py conftest.py src tests --count --exit-zero --max-complexity=10 --max-line-length=127 --statistics

# Lint, then run every test, as CI does
ci: lint test

# ── reports ───────────────────────────────────────────────────

# Open the Allure report of the results on disk in a browser (needs Java)
report:
    {{allure}} serve {{results}}

# Build a static Allure report into allure-report/
report-build:
    {{allure}} generate {{results}} --clean -o {{report}}

# Open the static report built by report-build
report-open:
    {{allure}} open {{report}}

# Wipe old results, run tests, then open the report: just fresh tests/e2e
fresh *args: clean
    -uv run pytest {{args}}
    {{allure}} serve {{results}}

# List the Playwright traces of failed tests, newest last
traces:
    uv run python -c "import pathlib; t = sorted(pathlib.Path('test-results').glob('*/trace.zip'), key=lambda p: p.stat().st_mtime); print(*t, sep='\n') if t else print('no traces: no test failed in the last run')"

# Open a trace in the Playwright viewer; the newest one when no path is given
trace path="":
    uv run python -c "import pathlib, subprocess, sys; p = '{{path}}' or max(pathlib.Path('test-results').glob('*/trace.zip'), key=lambda p: p.stat().st_mtime, default=''); sys.exit('no traces: no test failed in the last run') if not p else subprocess.run([sys.executable, '-m', 'playwright', 'show-trace', str(p)])"

# Delete Allure results, the built report and Playwright output
clean:
    uv run python -c "import shutil; [shutil.rmtree(d, ignore_errors=True) for d in ('{{results}}', '{{report}}', 'test-results')]"
