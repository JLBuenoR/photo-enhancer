"""The whole app, run without a browser and with a fake AI."""

import hashlib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from config import CONFIG
from src import ui
from src.i18n import TEXTS

pytestmark = pytest.mark.integration

APP = str(Path(__file__).parents[2] / "app.py")
ES = TEXTS["es"]
EN = TEXTS["en"]


@pytest.fixture
def restorer(mocker, make_photo):
    restorer = mocker.patch.object(ui, "get_restorer").return_value
    restorer.restore.return_value = (make_photo(size=(80, 60)), 1)
    return restorer


@pytest.fixture
def stage(mocker):
    return mocker.patch.object(ui, "photo_stage")


@pytest.fixture
def app(restorer, stage):
    return AppTest.from_file(APP, default_timeout=30).run()


@pytest.fixture
def upload(app, make_photo, to_bytes):
    def _upload(content=None, name="abuela.png"):
        content = to_bytes(make_photo()) if content is None else content
        app.file_uploader(key="photo").set_value((name, content, "image/png")).run()
        assert not app.exception
        return app

    return _upload


def has(app, kind, key):
    return any(element.key == key for element in app.get(kind))


def test_starts_asking_for_a_photo(app):
    assert not app.exception
    assert app.title[0].value == ES["title"]
    assert app.file_uploader(key="photo").allowed_type == [f".{name}" for name in CONFIG["allowed_formats"]]
    assert not app.toggle
    assert not app.button


def test_shows_the_uploaded_photo_before_restoring(upload, restorer, stage):
    app = upload()

    assert app.toggle(key="remove_scratches").value is True
    assert app.button(key="restore").label == ES["enhance"]
    assert not app.button(key="restore").disabled
    assert not has(app, "download_button", "download")
    shown = stage.call_args.kwargs
    assert shown["before"].startswith("data:image/jpeg")
    assert (shown["after"], shown["size"], shown["status"]) == (None, (40, 30), None)
    restorer.restore.assert_not_called()


def test_restores_and_offers_the_download(upload, restorer, stage):
    app = upload()
    stage.reset_mock()

    app.button(key="restore").click().run()

    assert not app.exception
    restorer.restore.assert_called_once()
    assert restorer.restore.call_args.args[1] is True
    # The progress is drawn first, then the result
    processing, finished = (call.kwargs for call in stage.call_args_list)
    assert (processing["after"], processing["status"]) == (None, ES["enhancing_status"])
    assert finished["after"].startswith("data:image/jpeg")
    assert finished["status"] is None
    assert app.download_button(key="download").label == ES["download"]
    assert not has(app, "button", "restore")
    assert not app.toggle(key="remove_scratches").disabled
    assert not app.warning
    assert "requested" not in app.session_state


def test_disables_the_controls_while_processing(upload, mocker):
    app = upload()
    controls = mocker.spy(ui, "render_controls")
    button = mocker.spy(ui.st, "button")
    toggle = mocker.spy(ui.st, "toggle")

    app.button(key="restore").click().run()

    assert [call.args[-1] for call in controls.call_args_list] == [True, False]
    assert button.call_args.args == (ES["enhancing"],)
    assert button.call_args.kwargs["disabled"] is True
    assert [call.kwargs["disabled"] for call in toggle.call_args_list] == [True, False]


def test_names_the_download_after_the_photo(upload, mocker):
    app = upload(name="abuela.1950.png")
    download = mocker.spy(ui.st, "download_button")

    app.button(key="restore").click().run()

    assert download.call_args.kwargs["file_name"] == "abuela.1950_restaurada.png"
    assert download.call_args.kwargs["data"].startswith(b"\x89PNG")


def test_warns_when_there_are_no_faces(upload, restorer, make_photo):
    restorer.restore.return_value = (make_photo(), 0)
    app = upload()

    app.button(key="restore").click().run()

    assert [warning.value for warning in app.warning] == [ES["no_faces"]]


def test_warns_about_large_photos(upload, make_photo, to_bytes):
    app = upload(to_bytes(make_photo(size=(CONFIG["scratch_max_side"] + 1, 10))))
    notice = ES["large_photo"].format(max_side=CONFIG["scratch_max_side"])
    assert notice in [caption.value for caption in app.caption]

    app.toggle(key="remove_scratches").set_value(False).run()

    assert not app.caption


def test_rejects_an_invalid_file(upload):
    app = upload(b"no es una imagen")

    assert [error.value for error in app.error] == [ES["invalid_file"]]
    assert not app.button


def test_can_retry_after_an_error(upload, restorer):
    result = restorer.restore.return_value
    restorer.restore.side_effect = RuntimeError("sin conexión")
    app = upload()

    app.button(key="restore").click().run()

    assert not app.exception
    assert [error.value for error in app.error] == [ES["restore_error"]]
    assert "requested" not in app.session_state

    restorer.restore.side_effect = None
    restorer.restore.return_value = result
    app.button(key="restore").click().run()

    assert not app.error
    assert has(app, "download_button", "download")


def test_changing_the_scratch_option_discards_the_result(upload, restorer):
    app = upload()
    app.button(key="restore").click().run()

    app.toggle(key="remove_scratches").set_value(False).run()

    assert not has(app, "download_button", "download")
    app.button(key="restore").click().run()
    assert restorer.restore.call_args.args[1] is False


def test_changing_the_photo_discards_the_result(upload, make_photo, to_bytes):
    app = upload()
    app.button(key="restore").click().run()

    upload(to_bytes(make_photo(color=(0, 0, 0))))

    assert has(app, "button", "restore")


@pytest.mark.parametrize("other", ["photo", "invalid file"])
def test_changing_the_photo_midway_cancels_the_request(upload, restorer, make_photo, to_bytes, other):
    first = to_bytes(make_photo())
    app = upload(first)
    # As if the photo had been changed before the restoration ended
    app.session_state["requested"] = (hashlib.sha256(first).hexdigest(), True)

    upload(to_bytes(make_photo(color=(0, 0, 0))) if other == "photo" else b"no es una imagen")
    assert "requested" not in app.session_state

    upload(first)
    assert not app.button(key="restore").disabled
    restorer.restore.assert_not_called()


def test_shows_extremely_elongated_photos(upload, make_photo, to_bytes):
    app = upload(to_bytes(make_photo(size=(5000, 1))))

    assert has(app, "button", "restore")


def test_removing_the_photo_clears_the_state(upload):
    app = upload()
    app.button(key="restore").click().run()
    app.session_state["requested"] = "pendiente"

    app.file_uploader(key="photo").clear().run()

    assert "result" not in app.session_state
    assert "requested" not in app.session_state
    assert not app.button


@pytest.mark.parametrize(("lang", "texts"), [("en", EN), ("es", ES), ("xx", ES)])
def test_reads_the_language_from_the_url(restorer, lang, texts):
    app = AppTest.from_file(APP, default_timeout=30)
    app.query_params["lang"] = lang

    assert app.run().title[0].value == texts["title"]


def test_the_language_cannot_be_deselected(restorer, mocker):
    selector = mocker.spy(ui.st, "segmented_control")

    AppTest.from_file(APP, default_timeout=30).run()

    assert selector.call_args.kwargs["required"] is True


def test_changing_the_language_keeps_the_result(upload):
    app = upload()
    app.button(key="restore").click().run()

    app.button_group(key="lang").set_value("en").run()

    assert not app.exception
    assert app.title[0].value == EN["title"]
    assert app.query_params["lang"] == "en"
    assert app.download_button(key="download").label == EN["download"]
