"""La aplicación real, app.py, con la IA simulada. La arranca conftest.py."""

import runpy
from pathlib import Path

from fakes import FakeRestorer

from src import ui

ui.get_restorer = FakeRestorer

runpy.run_path(str(Path(__file__).parents[2] / "app.py"))
