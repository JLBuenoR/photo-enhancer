"""Image helpers (src/utils.py)."""

from base64 import b64decode
from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from src.utils import bgr_to_pil, limit_size, load_image, pil_to_bgr, pil_to_data_url, pil_to_png_bytes


def test_pil_to_bgr_swaps_red_and_blue(make_photo):
    array = pil_to_bgr(make_photo(size=(4, 3), color=(200, 100, 50)))

    assert array.shape == (3, 4, 3)
    assert array[0, 0].tolist() == [50, 100, 200]


def test_bgr_to_pil_swaps_blue_and_red():
    array = np.full((3, 4, 3), (50, 100, 200), dtype=np.uint8)

    image = bgr_to_pil(array)

    assert image.size == (4, 3)
    assert image.mode == "RGB"
    assert image.getpixel((0, 0)) == (200, 100, 50)


def test_load_image_converts_to_rgb(to_bytes):
    transparent = Image.new("RGBA", (4, 3), (200, 100, 50, 128))

    image = load_image(BytesIO(to_bytes(transparent)))

    assert image.mode == "RGB"
    assert image.size == (4, 3)


def test_load_image_applies_exif_rotation(make_photo, to_bytes):
    exif = Image.Exif()
    exif[0x0112] = 6  # Orientation: girar 90 grados
    data = to_bytes(make_photo(size=(40, 30)), "JPEG", exif=exif)

    assert load_image(BytesIO(data)).size == (30, 40)


def test_load_image_keeps_the_tones_of_16_bit_scans(to_bytes):
    # 65280 tells the right divisor, 257, from 256, which would give 255
    tones = np.array([[0, 257, 128 * 257, 65280, 65535]], dtype=np.uint16)

    image = load_image(BytesIO(to_bytes(Image.fromarray(tones))))

    assert image.mode == "RGB"
    assert [image.getpixel((x, 0)) for x in range(5)] == [(tone,) * 3 for tone in (0, 1, 128, 254, 255)]


@pytest.mark.parametrize("size", [(99, 50), (100, 50), (50, 100), (100, 100)])
def test_limit_size_keeps_images_within_the_limit(make_photo, size):
    image = make_photo(size=size)

    assert limit_size(image, 100) is image


@pytest.mark.parametrize(
    ("size", "expected"),
    [((101, 101), (100, 100)), ((200, 100), (100, 50)), ((100, 400), (25, 100))],
)
def test_limit_size_reduces_the_longest_side_and_keeps_the_ratio(make_photo, size, expected):
    assert limit_size(make_photo(size=size), 100).size == expected


@pytest.mark.parametrize(("size", "expected"), [((5000, 1), (100, 1)), ((1, 5000), (1, 100))])
def test_limit_size_never_leaves_a_side_at_zero(make_photo, size, expected):
    assert limit_size(make_photo(size=size), 100).size == expected


def test_pil_to_png_bytes_is_lossless(make_photo):
    image = make_photo()

    decoded = Image.open(BytesIO(pil_to_png_bytes(image)))

    assert decoded.format == "PNG"
    assert decoded.tobytes() == image.tobytes()


def test_pil_to_data_url_is_a_reduced_jpeg(make_photo):
    header, content = pil_to_data_url(make_photo(size=(200, 100)), 100).split(",")

    preview = Image.open(BytesIO(b64decode(content)))

    assert header == "data:image/jpeg;base64"
    assert preview.format == "JPEG"
    assert preview.size == (100, 50)


def test_pil_to_data_url_uses_quality_90(make_photo, mocker):
    save = mocker.spy(Image.Image, "save")

    pil_to_data_url(make_photo(), 100)

    assert save.call_args.kwargs["quality"] == 90
