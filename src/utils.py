from base64 import b64encode
from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps


def pil_to_bgr(image):

    img_array = np.array(image)
    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
    return img_bgr

def bgr_to_pil(image_bgr):

    img_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

    pil_image = Image.fromarray(img_rgb)
    return pil_image

def load_image(path_file):
    # Las fotos de móvil guardan el giro en EXIF, hay que aplicarlo antes de convertir
    image = ImageOps.exif_transpose(Image.open(path_file)).convert('RGB')
    return image

def limit_size(image, max_side):
    """Reduce la imagen para que su lado mayor no supere max_side. Nunca la amplía."""
    if max(image.size) <= max_side:
        return image

    return ImageOps.contain(image, (max_side, max_side), Image.Resampling.LANCZOS)

def pil_to_png_bytes(image):
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()

def pil_to_data_url(image, max_side):
    """Vista previa JPEG ligera para mostrar la imagen en el navegador."""
    buffer = BytesIO()
    limit_size(image, max_side).save(buffer, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + b64encode(buffer.getvalue()).decode("ascii")
