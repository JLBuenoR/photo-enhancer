"""Selector de tema (theme.js). Depende del menú interno de Streamlit."""

import pytest
from playwright.sync_api import expect

pytestmark = pytest.mark.e2e

# Fondos definidos en .streamlit/config.toml
LIGHT = "rgb(246, 248, 247)"
DARK = "rgb(18, 24, 22)"


def expect_theme(page, name, background):
    expect(page.locator(".stApp")).to_have_css("background-color", background)
    expect(page.locator('.themes button[aria-pressed="true"]')).to_have_count(1)
    expect(page.get_by_role("button", name=name)).to_have_attribute("aria-pressed", "true")


def test_follows_the_system_by_default(app):
    expect_theme(app, "Tema del sistema", LIGHT)

    app.emulate_media(color_scheme="dark")
    app.reload()

    expect_theme(app, "Tema del sistema", DARK)


def test_changes_the_theme_and_remembers_it(app):
    app.get_by_role("button", name="Tema oscuro").click()
    expect_theme(app, "Tema oscuro", DARK)
    expect(app.get_by_role("button", name="Tema oscuro")).to_be_focused()

    app.reload()
    expect_theme(app, "Tema oscuro", DARK)

    app.get_by_role("button", name="Tema claro").click()
    expect_theme(app, "Tema claro", LIGHT)

    app.get_by_role("button", name="Tema del sistema").click()
    expect_theme(app, "Tema del sistema", LIGHT)


def test_keeps_the_streamlit_menu_hidden_and_closed(app):
    expect(app.get_by_test_id("stMainMenu")).to_be_hidden()

    app.get_by_role("button", name="Tema oscuro").click()

    expect_theme(app, "Tema oscuro", DARK)
    expect(app.get_by_test_id("stMainMenuList")).to_have_count(0)


def test_translates_the_options_and_the_page_language(app):
    expect(app.locator("html")).to_have_attribute("lang", "es")

    app.get_by_text("EN", exact=True).click()

    expect(app.get_by_role("group", name="Theme")).to_be_visible()
    expect(app.get_by_role("button", name="Dark theme")).to_have_attribute("title", "Dark theme")
    expect(app.locator("html")).to_have_attribute("lang", "en")
