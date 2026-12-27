"""Prueba con los modelos reales. Se ejecuta aparte: pytest -m models"""

import pytest

pytestmark = pytest.mark.models


@pytest.mark.parametrize("remove_scratches", [True, False])
def test_restores_a_photo_with_the_real_models(make_photo, remove_scratches):
    from src.models import PhotoRestorer

    restored, face_count = PhotoRestorer().restore(make_photo(size=(100, 70)), remove_scratches)

    assert restored.mode == "RGB"
    assert restored.size == (200, 140)
    assert face_count == 0
