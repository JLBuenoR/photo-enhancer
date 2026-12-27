import hashlib
import json
import logging
from pathlib import Path

import streamlit as st
from PIL import Image

from config import CONFIG
from src.components import ASSETS, flag_label, photo_stage, theme_picker
from src.i18n import LANGUAGES, TEXTS, default_language
from src.utils import load_image, pil_to_data_url, pil_to_png_bytes

logger = logging.getLogger(__name__)


@st.cache_resource(show_spinner=False)
def get_restorer():
    # Importar aquí evita que la página espere a que cargue torch
    from src.models import PhotoRestorer

    return PhotoRestorer()


def read_upload(uploaded_file):
    """Devuelve la imagen subida, o None si el archivo no es una imagen válida."""
    try:
        return load_image(uploaded_file)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        logger.warning("No se pudo abrir la imagen subida", exc_info=True)
        return None


def restore_photo(image, remove_scratches):
    """Restaura la imagen y prepara los datos que muestra la interfaz."""
    restored, face_count = get_restorer().restore(image, remove_scratches)

    return {
        "png": pil_to_png_bytes(restored),
        "preview": pil_to_data_url(restored, CONFIG["preview_max_side"]),
        "size": restored.size,
        "face_count": face_count,
    }


def request_restore(photo_key):
    st.session_state["requested"] = photo_key


def save_language():
    # Queda en la URL (?lang=en), así se conserva al recargar o compartir
    st.query_params["lang"] = st.session_state["lang"]


def render_preferences():
    """Muestra los selectores de idioma y tema, y devuelve el idioma elegido."""
    if "lang" not in st.session_state:
        requested = st.query_params.get("lang")
        st.session_state["lang"] = requested if requested in LANGUAGES else default_language(st.context.locale)

    with st.container(
        horizontal=True, horizontal_alignment="right", vertical_alignment="center", key="preferences"
    ):
        language = st.segmented_control(
            "Idioma / Language",
            options=list(LANGUAGES),
            required=True,
            format_func=lambda code: flag_label(code, LANGUAGES[code]),
            key="lang",
            on_change=save_language,
            label_visibility="collapsed",
        )
        theme_picker(TEXTS[language], language, key="theme")

    return language


def render_styles(texts):
    st.html(ASSETS / "app.css")
    # Textos del cargador, que Streamlit no permite traducir
    variables = {
        "--drop-photo": texts["drop_photo"],
        "--choose-photo": texts["choose_photo"],
        "--formats": texts["formats"],
    }
    rules = "".join(f"{name}: {json.dumps(text, ensure_ascii=False)};" for name, text in variables.items())
    st.html(f"<style>.st-key-photo {{ {rules} }}</style>")


def render_controls(texts, photo_key, result, file_name, busy):
    """Muestra la opción de arañazos y una única acción: mejorar o descargar."""
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        st.toggle(
            texts["remove_scratches"],
            key="remove_scratches",
            disabled=busy,
            help=texts["remove_scratches_help"],
        )

        if result:
            st.download_button(
                texts["download"],
                data=result["png"],
                file_name=f"{Path(file_name).stem}_{texts['file_suffix']}.png",
                mime="image/png",
                key="download",
                type="primary",
                icon=":material/download:",
                on_click="ignore",
            )
        else:
            st.button(
                texts["enhancing"] if busy else texts["enhance"],
                key="restore",
                type="primary",
                icon=":material/auto_fix_high:",
                disabled=busy,
                on_click=request_restore,
                args=(photo_key,),
            )


def render_notes(texts, image, result, remove_scratches):
    if result:
        width, height = result["size"]
        if result["face_count"] == 0:
            st.warning(texts["no_faces"])
        st.caption(texts["result"].format(width=width, height=height), text_alignment="center")
        return

    max_side = CONFIG["scratch_max_side"] if remove_scratches else CONFIG["max_side"]
    if max(image.size) > max_side:
        st.caption(texts["large_photo"].format(max_side=max_side), text_alignment="center")


def render_app():
    language = render_preferences()
    texts = TEXTS[language]
    st.set_page_config(page_title=texts["page_title"])
    render_styles(texts)

    st.title(texts["title"], anchor=False)
    st.write(texts["subtitle"])

    st.session_state.setdefault("remove_scratches", True)

    uploaded_file = st.file_uploader(
        texts["photo"], type=CONFIG["allowed_formats"], key="photo", label_visibility="collapsed"
    )
    if uploaded_file is None:
        st.session_state.pop("result", None)
        st.session_state.pop("requested", None)
        return

    image = read_upload(uploaded_file)
    if image is None:
        st.error(texts["invalid_file"])
        return

    # Identifica foto y opciones, para no mostrar un resultado que ya no corresponde
    remove_scratches = st.session_state["remove_scratches"]
    photo_key = (hashlib.sha256(uploaded_file.getvalue()).hexdigest(), remove_scratches)
    saved_key, saved_result = st.session_state.get("result", (None, None))
    result = saved_result if saved_key == photo_key else None

    # La petición se mantiene hasta terminar: cambiar de idioma o tema a mitad no la cancela
    busy = result is None and st.session_state.get("requested") == photo_key

    render_controls(texts, photo_key, result, uploaded_file.name, busy)

    if st.session_state.pop("restore_failed", False):
        st.error(texts["restore_error"])

    photo_stage(
        texts,
        before=pil_to_data_url(image, CONFIG["preview_max_side"]),
        after=result["preview"] if result else None,
        size=image.size,
        status=texts["enhancing_status"] if busy else None,
        key="stage",
    )
    render_notes(texts, image, result, remove_scratches)

    if busy:
        try:
            st.session_state["result"] = (photo_key, restore_photo(image, remove_scratches))
        except Exception:
            logger.exception("Error al restaurar la foto")
            st.session_state["restore_failed"] = True
        st.session_state.pop("requested", None)
        st.rerun()
