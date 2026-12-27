"""Custom Streamlit components: the before/after slider and the theme picker.

Their HTML, CSS and JavaScript live in src/assets/ and are read when this module is imported,
so Streamlit must be restarted after changing them.
"""

from base64 import b64encode
from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).parent / "assets"


def read_asset(name):
    """Return the content of a text file from src/assets/."""
    return (ASSETS / name).read_text(encoding="utf-8")


def flag_label(language, name):
    """Return a Markdown label with a flag. It is an image because Windows has no flag emojis."""
    svg = b64encode(read_asset(f"flag-{language}.svg").encode("utf-8")).decode("ascii")
    return f"![{name}](data:image/svg+xml;base64,{svg}) {language.upper()}"


_photo_stage = st.components.v2.component(
    "photo_stage",
    html=read_asset("compare.html"),
    css=read_asset("compare.css"),
    js=read_asset("compare.js"),
)

_theme_picker = st.components.v2.component(
    "theme_picker",
    html=read_asset("theme.html"),
    css=read_asset("theme.css"),
    js=read_asset("theme.js"),
)


def photo_stage(texts, before, size, after=None, status=None, key=None):
    """Show a photo, or compare it with another one using a slider.

    before and after are data URLs, and size is the (width, height) of the original photo.
    status is the text shown over the photo while it is being processed.
    """
    width, height = size
    labels = {name: texts[name] for name in ("before", "after", "before_alt", "after_alt", "compare", "compare_value")}
    _photo_stage(
        data={"before": before, "after": after, "ratio": width / height, "status": status, "labels": labels},
        key=key,
    )


def theme_picker(texts, language, key=None):
    """Show the buttons that choose the system, light or dark theme."""
    _theme_picker(
        data={
            "language": language,
            "label": texts["theme"],
            "options": {
                "System": texts["theme_system"],
                "Light": texts["theme_light"],
                "Dark": texts["theme_dark"],
            },
        },
        key=key,
        width="content",
    )
