"""IA simulada para los tests de navegador."""

import time

from PIL import Image

PHOTO_COLOR = (200, 40, 40)
SLOW_PHOTO_COLOR = (40, 40, 200)
RESTORED_COLOR = (40, 160, 40)


class FakeRestorer:
    """Devuelve una foto verde del doble de tamaño. Con la foto lenta da tiempo a ver el proceso."""

    def restore(self, image, remove_scratches=True):
        if image.getpixel((0, 0)) == SLOW_PHOTO_COLOR:
            time.sleep(2)

        width, height = image.size
        return Image.new("RGB", (width * 2, height * 2), RESTORED_COLOR), 1
