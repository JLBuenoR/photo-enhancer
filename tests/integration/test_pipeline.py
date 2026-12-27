"""Proceso completo de restauración con imágenes de verdad; solo se simula la IA."""

import cv2
import numpy as np
import pytest

from config import CONFIG

pytestmark = pytest.mark.integration


@pytest.fixture
def restorer(ml):
    def erase(image):
        # Como el modelo real, ajusta las dimensiones a múltiplos de 16
        width, height = (side // 16 * 16 for side in image.size)
        return np.array(image.resize((width, height)))

    def enhance(image, **options):
        return [], ["rostro"], cv2.resize(image, None, fx=CONFIG["upscale"], fy=CONFIG["upscale"])

    ml.EraseScratches.return_value.erase.side_effect = erase
    ml.GFPGANer.return_value.enhance.side_effect = enhance
    return ml.PhotoRestorer()


@pytest.mark.parametrize("remove_scratches", [True, False])
def test_doubles_the_size_and_keeps_the_colors(restorer, make_photo, remove_scratches):
    restored, face_count = restorer.restore(make_photo(size=(100, 70)), remove_scratches)

    assert restored.size == (200, 140)
    assert restored.getpixel((100, 70)) == (200, 100, 50)
    assert face_count == 1


@pytest.mark.parametrize(("remove_scratches", "expected"), [(True, (2048, 1024)), (False, (4096, 2048))])
def test_reduces_large_photos_before_processing(restorer, make_photo, remove_scratches, expected):
    restored, _ = restorer.restore(make_photo(size=(3000, 1500)), remove_scratches)

    assert restored.size == expected
