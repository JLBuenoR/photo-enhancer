from threading import Lock

from gfpgan import GFPGANer

from config import CONFIG


class ImageEnhancer:
    """Mejora los rostros de una imagen con GFPGAN."""

    def __init__(self):
        self.model = None
        # GFPGANer guarda estado de cada imagen, no admite inferencias simultáneas
        self._lock = Lock()

    def load_model_simple(self):
        model = GFPGANer(
            model_path = CONFIG["model_url"],
            upscale= CONFIG["upscale"],
            arch= CONFIG["arch"],
            channel_multiplier= CONFIG["channel_multiplier"],
            bg_upsampler= None
        )

        return model

    def enhance(self, image_bgr):
        """Devuelve la imagen BGR mejorada y el número de rostros detectados."""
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
