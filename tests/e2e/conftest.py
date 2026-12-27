"""Fixtures for the browser tests: server, page and JavaScript coverage."""

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import pytest
from fakes import PHOTO_COLOR

from scripts.js_coverage import read_scripts, uncovered_offsets

ROOT = Path(__file__).parents[2]
SCRIPTS = read_scripts()


@pytest.fixture(scope="session")
def base_url(tmp_path_factory):
    """Start the app with the fake AI on a free port."""
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]

    url = f"http://127.0.0.1:{port}"
    log_path = tmp_path_factory.mktemp("streamlit") / "server.log"
    with log_path.open("wb") as log:
        server = subprocess.Popen(
            [
                sys.executable, "-m", "streamlit", "run", str(Path(__file__).with_name("fake_app.py")),
                "--server.headless=true", "--server.address=127.0.0.1", f"--server.port={port}",
                "--server.fileWatcherType=none", "--browser.gatherUsageStats=false",
            ],
            cwd=ROOT,
            env=os.environ | {"PYTHONPATH": str(ROOT)},
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            wait_until_ready(server, url, log_path)
            yield url
        finally:
            server.terminate()
            server.wait(timeout=10)


def wait_until_ready(server, url, log_path):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and server.poll() is None:
        try:
            with urlopen(f"{url}/_stcore/health", timeout=1):
                return
        except (URLError, OSError):
            time.sleep(0.1)

    pytest.fail("Streamlit no ha arrancado:\n" + log_path.read_text(encoding="utf-8", errors="replace"))


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    # Without animations the tests are fast and stable; the animation has its own tests
    return browser_context_args | {"locale": "es-ES", "reduced_motion": "reduce", "color_scheme": "light"}


@pytest.fixture(scope="session")
def js_missing():
    """Collect what no test has run and save it to the JS_COVERAGE folder, if set."""
    missing = {}
    yield missing

    if target := os.environ.get("JS_COVERAGE"):
        report = {name: sorted(offsets) for name, offsets in missing.items()}
        (Path(target) / f"{os.getpid()}.json").write_text(json.dumps(report), encoding="utf-8")


@pytest.fixture(autouse=True)
def measure_js(page, js_missing):
    """Record which parts of the interface's JavaScript each test runs."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("Debugger.enable")
    cdp.send("Profiler.enable")
    cdp.send("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True})

    yield

    for script in cdp.send("Profiler.takePreciseCoverage")["result"]:
        source = cdp.send("Debugger.getScriptSource", {"scriptId": script["scriptId"]})["scriptSource"]
        for name, expected in SCRIPTS.items():
            # Streamlit appends a line with sourceURL
            if source.startswith(expected):
                offsets = uncovered_offsets(script["functions"])
                js_missing[name] = js_missing.get(name, offsets) & offsets


@pytest.fixture(autouse=True)
def no_js_errors(page):
    """Make the test fail on any uncaught JavaScript error."""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield
    assert errors == []


@pytest.fixture
def app(page):
    """Open the app, in Spanish, and wait until it is ready."""
    page.goto("/")
    page.get_by_role("group", name="Tema").wait_for()
    return page


@pytest.fixture
def upload(app, make_photo, to_bytes):
    """Upload a plain photo and return the page."""

    def _upload(color=PHOTO_COLOR, size=(400, 300)):
        content = to_bytes(make_photo(size=size, color=color))
        app.locator('input[type="file"]').set_input_files(
            {"name": "abuela.png", "mimeType": "image/png", "buffer": content}
        )
        app.locator(".stage").wait_for()
        return app

    return _upload


@pytest.fixture
def compare(upload):
    """Restore a photo and return the page with the slider ready."""

    def _compare(**options):
        page = upload(**options)
        page.get_by_role("button", name="Mejorar foto").click()
        page.locator(".stage.comparing").wait_for()
        return page

    return _compare
