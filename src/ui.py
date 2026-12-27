import hashlib
import logging
from pathlib import Path

import streamlit as st
from PIL import Image

from config import CONFIG
from src.utils import load_image, pil_to_png_bytes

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
        "size": restored.size,
        "face_count": face_count,
    }


def render_result(image, result, file_name):
    if result["face_count"] == 0:
        st.warning("No se ha detectado ningún rostro, así que no se ha podido mejorar la cara.")

    before, after = st.columns(2)
    before.image(image, caption=f"Original ({image.width} × {image.height})", width="stretch")
    width, height = result["size"]
    after.image(result["png"], caption=f"Restaurada ({width} × {height})", width="stretch")

    st.download_button(
        "Descargar foto restaurada",
        data=result["png"],
        file_name=f"{Path(file_name).stem}_restaurada.png",
        mime="image/png",
        icon=":material/download:",
        on_click="ignore",
        width="stretch",
    )


def render_app():
    st.title("Mejorador de fotos con IA")
    st.write("Sube una foto para mejorar los rostros y eliminar los arañazos.")

    uploaded_file = st.file_uploader("Foto", type=CONFIG["allowed_formats"])
    if uploaded_file is None:
        st.session_state.pop("result", None)
        return

    image = read_upload(uploaded_file)
    if image is None:
        st.error("No se ha podido abrir el archivo. Comprueba que sea una imagen JPG o PNG válida.")
        return

    remove_scratches = st.checkbox(
        "Eliminar arañazos",
        value=True,
        help="Desmárcala si la foto no tiene arañazos: conservarás más detalle.",
    )

    max_side = CONFIG["scratch_max_side"] if remove_scratches else CONFIG["max_side"]
    if max(image.size) > max_side:
        st.info(f"La foto se reducirá a {max_side} px de lado mayor antes de procesarla.")

    # Identifica foto y opciones, para no mostrar un resultado que ya no corresponde
    result_key = (hashlib.sha256(uploaded_file.getvalue()).hexdigest(), remove_scratches)

    if st.button("Mejorar foto", type="primary", width="stretch"):
        st.session_state.pop("result", None)
        try:
            with st.spinner("Mejorando la foto. La primera vez se descargan los modelos y puede tardar varios minutos."):
                st.session_state["result"] = (result_key, restore_photo(image, remove_scratches))
        except Exception:
            logger.exception("Error al restaurar la foto")
            st.error("No se ha podido mejorar la foto. Comprueba la conexión a internet y vuelve a intentarlo.")

    saved_key, result = st.session_state.get("result", (None, None))
    if saved_key == result_key:
        render_result(image, result, uploaded_file.name)
    else:
        st.image(image, caption=f"Original ({image.width} × {image.height})", width="stretch")
