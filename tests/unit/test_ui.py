"""Interface functions that work without a page (src/ui.py)."""

from base64 import b64decode
from io import BytesIO

import pytest
from PIL import Image

from config import CONFIG
from src import ui
from src.i18n import TEXTS


@pytest.fixture
def st(mocker):
    return mocker.patch.object(ui, "st")


class TestGetRestorer:
    @pytest.fixture(autouse=True)
    def clear_cache(self):
        ui.get_restorer.clear()
        yield
        ui.get_restorer.clear()

    def test_shares_one_restorer(self, ml):
        restorer = ui.get_restorer()

        assert isinstance(restorer, ml.PhotoRestorer)
        assert ui.get_restorer() is restorer


class TestReadUpload:
    def test_opens_a_valid_photo(self, make_photo, to_bytes):
        assert ui.read_upload(BytesIO(to_bytes(make_photo()))).size == (40, 30)

    def test_rejects_a_file_that_is_not_an_image(self):
        assert ui.read_upload(BytesIO(b"no es una imagen")) is None

    @pytest.mark.parametrize("error", [OSError, SyntaxError, ValueError, Image.DecompressionBombError])
    def test_rejects_damaged_photos(self, mocker, error):
        mocker.patch.object(ui, "load_image", side_effect=error)
        warning = mocker.patch.object(ui.logger, "warning")

        assert ui.read_upload(BytesIO()) is None
        assert warning.call_args.kwargs["exc_info"] is True

    def test_does_not_hide_programming_errors(self, mocker):
        mocker.patch.object(ui, "load_image", side_effect=TypeError)

        with pytest.raises(TypeError):
            ui.read_upload(BytesIO())


@pytest.mark.parametrize("remove_scratches", [True, False])
def test_restore_photo_prepares_the_result(mocker, make_photo, remove_scratches):
    photo = make_photo()
    restored = make_photo(size=(CONFIG["preview_max_side"] * 2, 20))
    restorer = mocker.patch.object(ui, "get_restorer").return_value
    restorer.restore.return_value = (restored, 2)

    result = ui.restore_photo(photo, remove_scratches)

    restorer.restore.assert_called_once_with(photo, remove_scratches)
    assert result["size"] == restored.size
    assert result["face_count"] == 2
    assert Image.open(BytesIO(result["png"])).size == restored.size
    preview = Image.open(BytesIO(b64decode(result["preview"].split(",")[1])))
    assert preview.size == (CONFIG["preview_max_side"], 10)


def test_render_styles_translates_the_uploader(st):
    ui.render_styles(TEXTS["es"])

    stylesheet, variables = (call.args[0] for call in st.html.call_args_list)
    assert stylesheet == ui.ASSETS / "app.css"
    assert variables == (
        '<style>.st-key-photo { --drop-photo: "Arrastra aquí tu foto";'
        '--choose-photo: "Elegir foto";--formats: "JPG o PNG"; }</style>'
    )


class TestRenderNotes:
    TEXTS = TEXTS["es"]

    @pytest.mark.parametrize(
        ("remove_scratches", "limit"),
        [(True, CONFIG["scratch_max_side"]), (False, CONFIG["max_side"])],
    )
    def test_warns_only_above_the_size_limit(self, st, make_photo, remove_scratches, limit):
        ui.render_notes(self.TEXTS, make_photo(size=(limit, 10)), None, remove_scratches)
        st.caption.assert_not_called()

        ui.render_notes(self.TEXTS, make_photo(size=(10, limit + 1)), None, remove_scratches)
        st.caption.assert_called_once_with(
            self.TEXTS["large_photo"].format(max_side=limit), text_alignment="center"
        )

    @pytest.mark.parametrize(("face_count", "warnings"), [(0, 1), (1, 0), (2, 0)])
    def test_describes_the_result(self, st, make_photo, face_count, warnings):
        result = {"size": (80, 60), "face_count": face_count}

        ui.render_notes(self.TEXTS, make_photo(size=(5000, 10)), result, True)

        assert st.warning.call_count == warnings
        st.caption.assert_called_once_with(
            "Arrastra la barra para comparar. Resultado: 80 × 60 px.", text_alignment="center"
        )
