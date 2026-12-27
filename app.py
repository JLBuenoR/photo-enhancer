from src.models import ImageEnhancer
from src.utils import pil_to_bgr, bgr_to_pil, load_image


def main():

    with open("C:\\Users\\choss\\Documents\\GitHub\\photo-enhancer\\imagen1.jpeg", "rb") as f:
        image_pil = load_image(f)

        image_bgr = pil_to_bgr(image_pil)

        enhancer = ImageEnhancer()

        restored_bgr = enhancer.enhance(image_bgr)

        restored_pil = bgr_to_pil(restored_bgr)

        restored_pil.save("C:\\Users\\choss\\Documents\\GitHub\\photo-enhancer\\imagen1_restored.jpeg")

if __name__ == "__main__":
    main()