"""Languages and texts (src/i18n.py)."""

from string import Formatter

import pytest

from src.components import ASSETS
from src.i18n import LANGUAGES, TEXTS, default_language


def placeholders(text):
    return {name for _, name, _, _ in Formatter().parse(text) if name}


def test_every_language_has_texts():
    assert set(TEXTS) == set(LANGUAGES)


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_has_the_same_texts_and_placeholders(language):
    reference = {key: placeholders(text) for key, text in TEXTS["es"].items()}

    assert {key: placeholders(text) for key, text in TEXTS[language].items()} == reference


@pytest.mark.parametrize("language", LANGUAGES)
def test_no_text_is_empty(language):
    assert all(text.strip() for text in TEXTS[language].values())


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_has_a_flag(language):
    assert (ASSETS / f"flag-{language}.svg").is_file()


@pytest.mark.parametrize(
    ("locale", "expected"),
    [
        ("es", "es"),
        ("es-MX", "es"),
        ("ES-es", "es"),
        ("en-US", "en"),
        ("fr", "en"),
        (None, "es"),
        ("", "es"),
    ],
)
def test_default_language(locale, expected):
    assert default_language(locale) == expected
