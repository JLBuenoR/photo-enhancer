import cv2
import numpy as np
from PIL import Image


def pil_to_bgr(image):

    img_array = np.array(image)
    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
    return img_bgr

def bgr_to_pil(image_bgr):

    img_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

    pil_image = Image.fromarray(img_rgb)
    return pil_image

def load_image(path_file):
    image = Image.open(path_file).convert('RGB')
    return image