"""Image loading, conversion and resizing."""

from base64 import b64encode
from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps


def pil_to_bgr(image):
    """Convert a PIL RGB image to a BGR array, the format used by OpenCV and GFPGAN."""
    img_array = np.array(image)
    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
    return img_bgr

def bgr_to_pil(image_bgr):
    """Convert a BGR array to a PIL RGB image."""
    img_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

    pil_image = Image.fromarray(img_rgb)
    return pil_image

def load_image(path_file):
    """Open an image from a path or file object and return it as PIL RGB, upright."""
    # Phone photos store their rotation in EXIF, and it must be applied before converting
    image = ImageOps.exif_transpose(Image.open(path_file))

    # Pillow clips 16-bit grayscale instead of scaling it, leaving it almost white.
    # Its mode is I;16, or I in older versions
    if image.mode.startswith("I"):
        image = Image.fromarray((np.asarray(image) // 257).astype(np.uint8))

    return image.convert('RGB')

def limit_size(image, max_side):
    """Reduce the image so its longest side does not exceed max_side. Never enlarges it."""
    if max(image.size) <= max_side:
        return image

    # ImageOps.contain would leave the short side of very elongated photos at 0 px
    scale = max_side / max(image.size)
    width, height = (max(1, round(side * scale)) for side in image.size)
    return image.resize((width, height), Image.Resampling.LANCZOS)

def pil_to_png_bytes(image):
    """Encode the image as PNG, without quality loss, for the download."""
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()

def pil_to_data_url(image, max_side):
    """Return a lightweight JPEG preview, as a data URL, to show the image in the browser."""
    buffer = BytesIO()
    limit_size(image, max_side).save(buffer, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + b64encode(buffer.getvalue()).decode("ascii")
