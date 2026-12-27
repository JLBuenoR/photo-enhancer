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
    """Arranca la aplicación con la IA simulada en un puerto libre."""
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
    # Sin animaciones los tests son rápidos y estables; la animación tiene el suyo propio
    return browser_context_args | {"locale": "es-ES", "reduced_motion": "reduce", "color_scheme": "light"}


@pytest.fixture(scope="session")
def js_missing():
    """Reúne lo que ningún test ha ejecutado y lo guarda en la carpeta JS_COVERAGE, si se indica."""
    missing = {}
    yield missing

    if target := os.environ.get("JS_COVERAGE"):
        report = {name: sorted(offsets) for name, offsets in missing.items()}
        (Path(target) / f"{os.getpid()}.json").write_text(json.dumps(report), encoding="utf-8")


@pytest.fixture(autouse=True)
def measure_js(page, js_missing):
    cdp = page.context.new_cdp_session(page)
    cdp.send("Debugger.enable")
    cdp.send("Profiler.enable")
    cdp.send("Profiler.startPreciseCoverage", {"callCount": True, "detailed": True})

    yield

    for script in cdp.send("Profiler.takePreciseCoverage")["result"]:
        source = cdp.send("Debugger.getScriptSource", {"scriptId": script["scriptId"]})["scriptSource"]
        for name, expected in SCRIPTS.items():
            # Streamlit añade al final una línea con sourceURL
            if source.startswith(expected):
                offsets = uncovered_offsets(script["functions"])
                js_missing[name] = js_missing.get(name, offsets) & offsets


@pytest.fixture(autouse=True)
def no_js_errors(page):
    """Cualquier error de JavaScript sin capturar hace fallar el test."""
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield
    assert errors == []


@pytest.fixture
def app(page):
    page.goto("/")
    page.get_by_role("group", name="Tema").wait_for()
    return page


@pytest.fixture
def upload(app, make_photo, to_bytes):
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
    """Restaura una foto y devuelve la página con el comparador listo."""

    def _compare(**options):
        page = upload(**options)
        page.get_by_role("button", name="Mejorar foto").click()
        page.locator(".stage.comparing").wait_for()
        return page

    return _compare
