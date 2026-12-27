import importlib
import sys
from io import BytesIO
from unittest.mock import MagicMock

import pytest
from PIL import Image


@pytest.fixture
def make_photo():
    """Crea fotos lisas en memoria. El color por defecto distingue RGB de BGR."""

    def _make_photo(size=(40, 30), color=(200, 100, 50)):
        return Image.new("RGB", size, color)

    return _make_photo


@pytest.fixture
def to_bytes():
    """Codifica una imagen como si fuera un archivo subido."""

    def _to_bytes(image, image_format="PNG", **options):
        buffer = BytesIO()
        image.save(buffer, format=image_format, **options)
        return buffer.getvalue()

    return _to_bytes


@pytest.fixture
def ml(monkeypatch):
    """Importa src.models con GFPGAN y zeroscratches simulados.

    Así los tests no cargan torch ni descargan modelos. Devuelve el módulo; las
    clases simuladas están en models.GFPGANer y models.EraseScratches.
    """
    monkeypatch.setitem(sys.modules, "gfpgan", MagicMock(name="gfpgan"))
    monkeypatch.setitem(sys.modules, "zeroscratches", MagicMock(name="zeroscratches"))
    original = sys.modules.pop("src.models", None)

    yield importlib.import_module("src.models")

    sys.modules.pop("src.models", None)
    if original is not None:
        sys.modules["src.models"] = original
