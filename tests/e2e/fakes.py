"""Fake AI for the browser tests."""

import time

from PIL import Image

PHOTO_COLOR = (200, 40, 40)
SLOW_PHOTO_COLOR = (40, 40, 200)
RESTORED_COLOR = (40, 160, 40)


class FakeRestorer:
    """Returns a green photo of twice the size. The slow photo leaves time to see the progress."""

    def restore(self, image, remove_scratches=True):
        if image.getpixel((0, 0)) == SLOW_PHOTO_COLOR:
            time.sleep(2)

        width, height = image.size
        return Image.new("RGB", (width * 2, height * 2), RESTORED_COLOR), 1
