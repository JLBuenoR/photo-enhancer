"""Comparador con barra deslizante (compare.js)."""

from io import BytesIO

import pytest
from fakes import PHOTO_COLOR, RESTORED_COLOR, SLOW_PHOTO_COLOR
from PIL import Image
from playwright.sync_api import expect

pytestmark = pytest.mark.e2e


def slider(page):
    return page.locator(".handle")


def expect_position(page, percent):
    expect(slider(page)).to_have_attribute("aria-valuenow", str(percent))


def drag_from_center(page, fraction):
    """Arrastra la barra hasta una fracción del ancho de la foto, sin soltarla."""
    page.locator(".stage").scroll_into_view_if_needed()
    box = page.locator(".stage").bounding_box()
    y = box["y"] + box["height"] / 2
    page.mouse.move(box["x"] + box["width"] / 2, y)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] * fraction, y, steps=4)


def test_shows_only_the_original_before_restoring(upload):
    page = upload()

    expect(page.get_by_alt_text("Foto original")).to_be_visible()
    expect(page.get_by_alt_text("Foto restaurada")).to_be_hidden()
    expect(slider(page)).to_be_hidden()
    expect(page.locator(".status")).to_be_hidden()
    box = page.locator(".stage").bounding_box()
    assert box["width"] / box["height"] == pytest.approx(4 / 3, rel=0.01)


def test_does_not_drag_before_restoring(upload):
    page = upload()

    drag_from_center(page, 0.25)

    expect(page.locator(".stage")).not_to_have_class("stage dragging")
    expect_position(page, 50)


def test_shows_the_progress_while_restoring(upload):
    page = upload(color=SLOW_PHOTO_COLOR)

    page.get_by_role("button", name="Mejorar foto").click()

    expect(page.locator(".status")).to_be_visible()
    expect(page.locator(".status")).to_contain_text("Mejorando la foto")
    expect(page.locator(".scan")).to_be_visible()
    expect(page.get_by_role("button", name="Mejorando…")).to_be_disabled()
    page.locator(".stage.comparing").wait_for()
    expect(page.locator(".status")).to_be_hidden()


def test_compares_both_photos_side_by_side(compare):
    page = compare()

    expect_position(page, 50)
    expect(page.get_by_alt_text("Foto restaurada")).to_be_visible()
    expect(slider(page)).to_have_attribute("aria-label", "Comparar la foto original con la restaurada")
    expect(slider(page)).to_have_attribute("aria-valuetext", "50 % de la foto original")

    picture = Image.open(BytesIO(page.locator(".stage").screenshot())).convert("RGB")
    y = picture.height * 3 // 4
    assert picture.getpixel((picture.width // 4, y)) == pytest.approx(PHOTO_COLOR, abs=6)
    assert picture.getpixel((picture.width * 3 // 4, y)) == pytest.approx(RESTORED_COLOR, abs=6)


@pytest.mark.parametrize(("fraction", "expected"), [(0.25, 25), (0.8, 80), (-0.2, 0), (1.2, 100)])
def test_dragging_moves_the_slider_within_the_photo(compare, fraction, expected):
    page = compare()

    drag_from_center(page, fraction)

    expect_position(page, expected)
    expect(page.locator(".stage.dragging")).to_have_count(1)
    expect(slider(page)).to_be_focused()


def test_releasing_the_mouse_stops_dragging(compare):
    page = compare()
    drag_from_center(page, 0.25)

    page.mouse.up()
    page.mouse.move(0, 0)

    expect(page.locator(".stage.dragging")).to_have_count(0)
    expect_position(page, 25)


def test_the_right_button_does_not_drag(compare):
    page = compare()

    page.locator(".stage").click(button="right", position={"x": 20, "y": 20})

    expect_position(page, 50)


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("ArrowLeft", 48),
        ("ArrowDown", 48),
        ("ArrowRight", 52),
        ("ArrowUp", 52),
        ("Shift+ArrowLeft", 40),
        ("Shift+ArrowRight", 60),
        ("Home", 0),
        ("End", 100),
        ("a", 50),
    ],
)
def test_keyboard_moves_the_slider(compare, key, expected):
    page = compare()

    slider(page).press(key)

    expect_position(page, expected)
    expect(slider(page)).to_have_attribute("aria-valuetext", f"{expected} % de la foto original")


@pytest.mark.parametrize(("key", "covered", "visible"), [("Home", "before", "after"), ("End", "after", "before")])
def test_hides_the_label_of_a_covered_photo(compare, key, covered, visible):
    page = compare()

    slider(page).press(key)

    expect(page.locator(f".tag-{covered}")).to_have_css("opacity", "0")
    expect(page.locator(f".tag-{visible}")).to_have_css("opacity", "1")


@pytest.mark.browser_context_args(reduced_motion="no-preference")
def test_reveals_the_result_with_an_animation(compare):
    page = compare()

    assert float(slider(page).get_attribute("aria-valuenow")) > 50
    expect_position(page, 50)


@pytest.mark.browser_context_args(reduced_motion="no-preference")
def test_using_the_slider_stops_the_animation(compare):
    page = compare()

    slider(page).press("Home")
    page.wait_for_timeout(1300)  # más que la animación, que dura 1100 ms

    expect_position(page, 0)


def test_changing_the_language_translates_and_keeps_the_position(compare):
    page = compare()
    slider(page).press("Home")

    page.get_by_text("EN", exact=True).click()

    expect(slider(page)).to_have_attribute("aria-valuetext", "0% of the original photo")
    expect(page.locator(".tag-after")).to_have_text("After")
    expect(page.get_by_alt_text("Original photo")).to_be_attached()


def test_changing_the_options_returns_to_the_original(compare):
    page = compare()

    page.get_by_text("Eliminar arañazos").click()

    expect(page.locator(".stage.comparing")).to_have_count(0)
    expect(page.get_by_alt_text("Foto restaurada")).to_be_hidden()
    expect(page.get_by_role("button", name="Mejorar foto")).to_be_enabled()
