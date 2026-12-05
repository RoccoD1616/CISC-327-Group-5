"""Shared Playwright setup for the Assignment 4 end-to-end tests.

The E2E tests drive the real web interface over HTTP, so the application
must already be running, either locally (python run.py) or in Docker
(docker run --rm -p 5000:5000 cisc327-a4). Nothing here starts or resets
the server: every test creates the data it needs, with unique names, so
the tests do not depend on each other or on what is already in memory.

The server address defaults to http://127.0.0.1:5000. Override it with
--base-url <url> or the E2E_BASE_URL environment variable.
"""
import os
import urllib.error
import urllib.request
import uuid

import pytest

DEFAULT_BASE_URL = "http://127.0.0.1:5000"


@pytest.fixture(scope="session")
def base_url(pytestconfig):
    """Overrides pytest-playwright's base_url so page.goto("/...") works."""
    return (
        pytestconfig.getoption("--base-url")
        or os.environ.get("E2E_BASE_URL")
        or DEFAULT_BASE_URL
    ).rstrip("/")


@pytest.fixture(scope="session", autouse=True)
def _require_running_app(base_url):
    """Fail with a clear message if the application is not reachable."""
    try:
        with urllib.request.urlopen(base_url + "/", timeout=5) as response:
            if response.status != 200:
                pytest.fail(f"{base_url}/ returned HTTP {response.status}")
    except (urllib.error.URLError, OSError) as exc:
        pytest.fail(
            f"Cannot reach the application at {base_url} ({exc}). Start it "
            "first with 'python run.py' or "
            "'docker run --rm -p 5000:5000 cisc327-a4'."
        )


@pytest.fixture
def unique():
    """Short random suffix so each test's records are easy to find."""
    return uuid.uuid4().hex[:8]
