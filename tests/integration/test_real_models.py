"""Test with the real models. Run separately: pytest -m models"""

from io import BytesIO

import pytest

pytestmark = pytest.mark.models


@pytest.mark.parametrize("remove_scratches", [True, False])
def test_restores_a_photo_with_the_real_models(make_photo, remove_scratches):
    from src.models import PhotoRestorer

    restored, face_count = PhotoRestorer().restore(make_photo(size=(100, 70)), remove_scratches)

    assert restored.mode == "RGB"
    assert restored.size == (200, 140)
    assert face_count == 0


@pytest.mark.parametrize("size", [(1, 1), (20, 20), (20, 300), (5000, 1), (5000, 100)])
def test_removes_scratches_from_tiny_and_elongated_photos(make_photo, size):
    from src.models import PhotoRestorer

    restored, _ = PhotoRestorer().restore(make_photo(size=size))

    assert restored.size == tuple(2 * max(1, round(side * min(1, 1024 / max(size)))) for side in size)


def test_truncated_photos_are_rejected_with_the_models_loaded(make_photo, to_bytes):
    import src.models  # noqa: F401
    from src.utils import load_image

    data = to_bytes(make_photo(size=(400, 300)), "JPEG")

    with pytest.raises(OSError, match="truncated"):
        load_image(BytesIO(data[: len(data) // 2]))
