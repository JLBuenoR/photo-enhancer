"""Data sent to the custom components (src/components.py)."""

from base64 import b64encode

import pytest

from src import components
from src.i18n import TEXTS


def test_flag_label_embeds_the_svg_flag():
    svg = b64encode((components.ASSETS / "flag-es.svg").read_text(encoding="utf-8").encode()).decode()

    assert components.flag_label("es", "Español") == f"![Español](data:image/svg+xml;base64,{svg}) ES"


@pytest.mark.parametrize("optional", [{}, {"after": "data:after", "status": "Procesando"}])
def test_photo_stage_sends_the_photos_and_labels(mocker, optional):
    component = mocker.patch.object(components, "_photo_stage")

    components.photo_stage(TEXTS["es"], before="data:before", size=(300, 200), key="stage", **optional)

    component.assert_called_once_with(
        data={
            "before": "data:before",
            "after": optional.get("after"),
            "ratio": 1.5,
            "status": optional.get("status"),
            "labels": {
                "before": "Antes",
                "after": "Después",
                "before_alt": "Foto original",
                "after_alt": "Foto restaurada",
                "compare": "Comparar la foto original con la restaurada",
                "compare_value": "{percent} % de la foto original",
            },
        },
        key="stage",
    )


def test_theme_picker_sends_the_translated_options(mocker):
    component = mocker.patch.object(components, "_theme_picker")

    components.theme_picker(TEXTS["en"], "en", key="theme")

    component.assert_called_once_with(
        data={
            "language": "en",
            "label": "Theme",
            "options": {"System": "System theme", "Light": "Light theme", "Dark": "Dark theme"},
        },
        key="theme",
        width="content",
    )
