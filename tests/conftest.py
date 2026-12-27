"""Fixtures shared by every test."""

import importlib
import sys
from io import BytesIO
from unittest.mock import MagicMock

import pytest
from PIL import Image


@pytest.fixture
def make_photo():
    """Create plain photos in memory. The default color tells RGB from BGR."""

    def _make_photo(size=(40, 30), color=(200, 100, 50)):
        return Image.new("RGB", size, color)

    return _make_photo


@pytest.fixture
def to_bytes():
    """Encode an image as if it were an uploaded file."""

    def _to_bytes(image, image_format="PNG", **options):
        buffer = BytesIO()
        image.save(buffer, format=image_format, **options)
        return buffer.getvalue()

    return _to_bytes


@pytest.fixture
def ml(monkeypatch):
    """Import src.models with fake GFPGAN and zeroscratches.

    This way the tests neither load torch nor download models. Returns the module; the
    fake classes are models.GFPGANer and models.EraseScratches.
    """
    monkeypatch.setitem(sys.modules, "gfpgan", MagicMock(name="gfpgan"))
    monkeypatch.setitem(sys.modules, "zeroscratches", MagicMock(name="zeroscratches"))
    original = sys.modules.pop("src.models", None)

    yield importlib.import_module("src.models")

    sys.modules.pop("src.models", None)
    if original is not None:
        sys.modules["src.models"] = original
