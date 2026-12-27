"""Restoration steps, with fake AI models (src/models.py)."""

import numpy as np
import pytest
from PIL import Image

from config import CONFIG


@pytest.fixture
def image_bgr():
    return np.zeros((3, 4, 3), dtype=np.uint8)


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
