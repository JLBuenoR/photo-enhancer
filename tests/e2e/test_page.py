"""Whole page: app.css styles, language and download."""

import re

import pytest
from fakes import RESTORED_COLOR, SLOW_PHOTO_COLOR
from PIL import Image
from playwright.sync_api import expect

pytestmark = pytest.mark.e2e


def pseudo_text(locator, pseudo):
    return locator.evaluate("(element, pseudo) => getComputedStyle(element, pseudo).content", pseudo).strip('"')


@pytest.mark.parametrize(
    ("lang", "drop", "choose", "formats"),
    [
        ("es", "Arrastra aquí tu foto", "Elegir foto", "JPG o PNG"),
        ("en", "Drag your photo here", "Choose photo", "JPG or PNG"),
    ],
)
def test_translates_the_streamlit_uploader(page, lang, drop, choose, formats):
    page.goto(f"/?lang={lang}")
    dropzone = page.get_by_test_id("stFileUploaderDropzone")
    dropzone.wait_for()

    button = dropzone.get_by_test_id("stBaseButton-secondary").locator("p")
    instructions = dropzone.get_by_test_id("stFileUploaderDropzoneInstructions").locator("span").first
    assert pseudo_text(dropzone, "::before") == drop
    assert pseudo_text(button, "::after") == choose
    assert pseudo_text(instructions, "::after") == formats
    # Streamlit's original text, in English, is not visible
    expect(button).to_have_css("font-size", "0px")
    expect(instructions).to_have_css("font-size", "0px")


@pytest.mark.browser_context_args(locale="en-US")
def test_uses_the_browser_language(page):
    page.goto("/")

    expect(page.get_by_role("heading", name="Restore your old photo")).to_be_visible()


def test_remembers_the_language_in_the_url(app):
    app.get_by_text("EN", exact=True).click()
    expect(app).to_have_url(re.compile(r"lang=en"))

    app.reload()

    expect(app.get_by_role("heading", name="Restore your old photo")).to_be_visible()


def test_downloads_the_restored_photo(compare):
    page = compare()

    with page.expect_download() as download:
        page.get_by_role("button", name="Descargar foto").click()

    assert download.value.suggested_filename == "abuela_restaurada.png"
    with Image.open(download.value.path()) as photo:
        assert photo.format == "PNG"
        assert photo.size == (800, 600)
        assert photo.getpixel((0, 0)) == RESTORED_COLOR


@pytest.mark.parametrize("width", [360, 1280])
def test_controls_share_a_row_and_nothing_overflows(compare, width):
    page = compare()
    page.set_viewport_size({"width": width, "height": 800})

    language = page.locator(".st-key-lang").bounding_box()
    theme = page.locator(".themes").bounding_box()
    assert abs((language["y"] + language["height"] / 2) - (theme["y"] + theme["height"] / 2)) < 12
    assert language["x"] < theme["x"]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def test_the_photo_fits_on_the_screen(compare):
    page = compare(size=(300, 900))

    box = page.locator(".stage").bounding_box()

    assert box["height"] <= page.viewport_size["height"] - 320 + 1
    assert box["width"] / box["height"] == pytest.approx(1 / 3, rel=0.01)


def test_changing_the_photo_midway_does_not_restore_it_later(upload):
    page = upload(color=SLOW_PHOTO_COLOR)
    page.get_by_role("button", name="Mejorar foto").click()
    page.locator(".stage.busy").wait_for()

    upload(size=(300, 400))
    expect(page.get_by_role("button", name="Mejorar foto")).to_be_enabled()
    upload(color=SLOW_PHOTO_COLOR)

    # The first photo is back, waiting for the button
    expect(page.locator(".stage .before")).to_have_js_property("naturalWidth", 400)
    expect(page.get_by_role("button", name="Mejorar foto")).to_be_enabled()
    expect(page.locator(".stage.busy")).to_have_count(0)
