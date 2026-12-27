from gfpgan import GFPGANer
from config import CONFIG


class ImageEnhancer:

    def __init__(self):
        self.model = None



    def load_model_simple(self):
        model = GFPGANer(
            model_path = CONFIG["model_url"],
            upscale= CONFIG["upscale"],
            arch= CONFIG["arch"],
            channel_multiplier= CONFIG["channel_multiplier"],
            bg_upsampler= None
        )

        return model

    def enhance(self, image_rgb):
        if not self.model:
            self.model = self.load_model_simple()

        _, _, restored_image = self.model.enhance(
            image_rgb,
            has_aligned=False,
            only_center_face=False,
            paste_back=True,
            weight=CONFIG["enhancement_weight"]
        )

        return restored_image