"""AI models: scratch removal with zeroscratches and face enhancement with GFPGAN.

Importing this module loads torch, which is slow. Each model is loaded on first use, and
its weights are downloaded if they are missing.
"""

from threading import Lock

import numpy as np
from gfpgan import GFPGANer
from PIL import Image, ImageFile
from zeroscratches import EraseScratches

from config import CONFIG
from src.utils import bgr_to_pil, limit_size, pil_to_bgr

# zeroscratches turns this on for the whole process when imported, and truncated photos
# would no longer be rejected
ImageFile.LOAD_TRUNCATED_IMAGES = False

# Shortest side (px) of the images given to zeroscratches, which fails below 24
MIN_SCRATCH_SIDE = 24


def pad_to_min_side(image, min_side):
    """Extend the right and bottom edges so that no side is shorter than min_side."""
    right, bottom = (max(0, min_side - side) for side in image.size)
    return Image.fromarray(np.pad(np.asarray(image), ((0, bottom), (0, right), (0, 0)), mode="edge"))


class ImageEnhancer:
    """Enhances the faces of an image with GFPGAN."""

    def __init__(self):
        self.model = None
        # GFPGANer keeps state for each image, so it cannot run two inferences at once
        self._lock = Lock()

    def load_model_simple(self):
        """Create the GFPGAN model. Without bg_upsampler, the background is only resized."""
        model = GFPGANer(
            model_path = CONFIG["model_url"],
            upscale= CONFIG["upscale"],
            arch= CONFIG["arch"],
            channel_multiplier= CONFIG["channel_multiplier"],
            bg_upsampler= None
        )

        return model

    def enhance(self, image_bgr):
        """Return the enhanced BGR image and the number of detected faces.

        Without faces GFPGAN only resizes the image and gives no warning, hence the count.
        """
        with self._lock:
            if not self.model:
                self.model = self.load_model_simple()

            _, restored_faces, restored_image = self.model.enhance(
                image_bgr,
                has_aligned=False,
                only_center_face=False,
                paste_back=True,
                weight=CONFIG["enhancement_weight"]
            )

            return restored_image, len(restored_faces)


class ScratchRemover:
    """Removes the scratches of a photo with zeroscratches."""

    def __init__(self):
        self.model = None
        self._lock = Lock()

    def remove(self, image):
        """Take a PIL RGB image and return another one of the same size."""
        padded = pad_to_min_side(image, MIN_SCRATCH_SIDE)

        with self._lock:
            if not self.model:
                self.model = EraseScratches()

            restored = Image.fromarray(self.model.erase(padded))

        # The model rounds the dimensions to multiples of 16
        if restored.size != padded.size:
            restored = restored.resize(padded.size, Image.Resampling.LANCZOS)

        return restored.crop((0, 0, *image.size))


class PhotoRestorer:
    """Restores a photo: first removes the scratches, then enhances the faces."""

    def __init__(self):
        self.scratch_remover = ScratchRemover()
        self.enhancer = ImageEnhancer()

    def restore(self, image, remove_scratches=True):
        """Take a PIL RGB image and return the restored one and the number of faces.

        Large photos are reduced first, further when removing scratches. The result is
        CONFIG["upscale"] times the size of the processed image.
        """
        if remove_scratches:
            image = limit_size(image, CONFIG["scratch_max_side"])
            image = self.scratch_remover.remove(image)
        else:
            image = limit_size(image, CONFIG["max_side"])

        restored_bgr, face_count = self.enhancer.enhance(pil_to_bgr(image))

        return bgr_to_pil(restored_bgr), face_count
