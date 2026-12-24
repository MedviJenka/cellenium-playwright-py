# Framework fixtures and hooks live in src/fixtures; pytest only accepts pytest_plugins in the root conftest.
pytest_plugins = [
    "src.fixtures.browser",
    "src.fixtures.engine",
    "src.fixtures.reporting",
]
