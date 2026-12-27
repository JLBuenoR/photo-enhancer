"""Restoration steps, with fake AI models (src/models.py)."""

from io import BytesIO

import numpy as np
import pytest
from PIL import Image, ImageFile

from config import CONFIG
from src.utils import load_image


@pytest.fixture
def image_bgr():
    return np.zeros((3, 4, 3), dtype=np.uint8)


def test_truncated_photos_are_still_rejected_after_importing_the_models(monkeypatch, request, make_photo, to_bytes):
    monkeypatch.setattr(ImageFile, "LOAD_TRUNCATED_IMAGES", True)  # As zeroscratches does
    request.getfixturevalue("ml")
    data = to_bytes(make_photo(size=(400, 300)), "JPEG")

    with pytest.raises(OSError, match="truncated"):
        load_image(BytesIO(data[: len(data) // 2]))


class TestImageEnhancer:
    def test_returns_the_restored_image_and_the_face_count(self, ml, image_bgr):
        restored = object()
        ml.GFPGANer.return_value.enhance.return_value = ([], ["rostro 1", "rostro 2"], restored)

        assert ml.ImageEnhancer().enhance(image_bgr) == (restored, 2)

        ml.GFPGANer.return_value.enhance.assert_called_once_with(
            image_bgr,
            has_aligned=False,
            only_center_face=False,
            paste_back=True,
            weight=CONFIG["enhancement_weight"],
        )

    def test_loads_the_model_once_and_only_when_needed(self, ml, image_bgr):
        ml.GFPGANer.return_value.enhance.return_value = ([], [], image_bgr)
        enhancer = ml.ImageEnhancer()
        ml.GFPGANer.assert_not_called()

        enhancer.enhance(image_bgr)
        enhancer.enhance(image_bgr)

        ml.GFPGANer.assert_called_once_with(
            model_path=CONFIG["model_url"],
            upscale=CONFIG["upscale"],
            arch=CONFIG["arch"],
            channel_multiplier=CONFIG["channel_multiplier"],
            bg_upsampler=None,
        )

    def test_does_not_run_two_inferences_at_once(self, ml, image_bgr):
        enhancer = ml.ImageEnhancer()

        def enhance(*args, **kwargs):
            assert enhancer._lock.locked()
            return [], [], image_bgr

        ml.GFPGANer.return_value.enhance.side_effect = enhance

        enhancer.enhance(image_bgr)

        assert not enhancer._lock.locked()


class TestScratchRemover:
    def test_loads_the_model_once_and_only_when_needed(self, ml, make_photo):
        ml.EraseScratches.return_value.erase.side_effect = np.array
        remover = ml.ScratchRemover()
        ml.EraseScratches.assert_not_called()

        remover.remove(make_photo())
        remover.remove(make_photo())

        ml.EraseScratches.assert_called_once_with()

    def test_returns_the_model_output_untouched_when_the_size_matches(self, ml, make_photo, mocker):
        ml.EraseScratches.return_value.erase.return_value = np.array(make_photo(color=(1, 2, 3)))
        resize = mocker.spy(Image.Image, "resize")

        restored = ml.ScratchRemover().remove(make_photo())

        assert restored.getpixel((0, 0)) == (1, 2, 3)
        resize.assert_not_called()

    @pytest.mark.parametrize("model_size", [(32, 16), (48, 32)])
    def test_recovers_the_original_size(self, ml, make_photo, model_size):
        ml.EraseScratches.return_value.erase.return_value = np.array(make_photo(size=model_size))

        assert ml.ScratchRemover().remove(make_photo(size=(40, 30))).size == (40, 30)

    @pytest.mark.parametrize(
        ("size", "model_size"),
        [((1, 1), (24, 24)), ((300, 20), (300, 24)), ((20, 300), (24, 300)), ((24, 24), (24, 24)), ((25, 40), (25, 40))],
    )
    def test_extends_photos_too_small_for_the_model(self, ml, make_photo, size, model_size):
        erase = ml.EraseScratches.return_value.erase
        erase.side_effect = np.array

        restored = ml.ScratchRemover().remove(make_photo(size=size))

        extended = erase.call_args.args[0]
        assert extended.size == model_size
        # The added edges repeat the photo: another color could confuse the model
        assert extended.getcolors() == [(model_size[0] * model_size[1], (200, 100, 50))]
        assert restored.size == size

    def test_keeps_the_position_of_small_photos(self, ml, make_photo):
        photo = make_photo(size=(10, 10))
        photo.putpixel((0, 0), (1, 2, 3))
        ml.EraseScratches.return_value.erase.side_effect = np.array

        assert ml.ScratchRemover().remove(photo).tobytes() == photo.tobytes()

    def test_does_not_run_two_inferences_at_once(self, ml, make_photo):
        remover = ml.ScratchRemover()

        def erase(image):
            assert remover._lock.locked()
            return np.array(image)

        ml.EraseScratches.return_value.erase.side_effect = erase

        remover.remove(make_photo())

        assert not remover._lock.locked()


class TestPhotoRestorer:
    @pytest.fixture
    def restorer(self, ml, mocker):
        restorer = ml.PhotoRestorer()
        mocker.patch.object(restorer.scratch_remover, "remove", side_effect=lambda image: image)
        mocker.patch.object(restorer.enhancer, "enhance", side_effect=lambda image: (image, 3))
        return restorer

    def test_removes_scratches_by_default(self, restorer, make_photo):
        restored, face_count = restorer.restore(make_photo(size=(2100, 21)))

        restorer.scratch_remover.remove.assert_called_once()
        assert restored.size[0] == CONFIG["scratch_max_side"]
        assert face_count == 3

    def test_keeps_more_detail_without_scratch_removal(self, restorer, make_photo):
        restored, _ = restorer.restore(make_photo(size=(2100, 21)), remove_scratches=False)

        restorer.scratch_remover.remove.assert_not_called()
        assert restored.size[0] == CONFIG["max_side"]

    def test_enhances_the_photo_without_scratches(self, restorer, make_photo):
        restorer.scratch_remover.remove.side_effect = lambda image: make_photo(color=(1, 2, 3))

        restored, _ = restorer.restore(make_photo())

        assert restorer.enhancer.enhance.call_args.args[0][0, 0].tolist() == [3, 2, 1]
        assert restored.getpixel((0, 0)) == (1, 2, 3)
