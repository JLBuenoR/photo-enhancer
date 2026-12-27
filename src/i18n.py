"""Interface languages and texts.

To add a language: add it to LANGUAGES and TEXTS, with the same keys as the others, and
create src/assets/flag-<code>.svg. To detect it from the browser, update default_language.
"""

LANGUAGES = {"es": "Español", "en": "English"}

TEXTS = {
    "es": {
        "language": "Idioma",
        "page_title": "Mejorador de fotos con IA",
        "title": "Restaura tu foto antigua",
        "subtitle": "La IA quita los arañazos y mejora los rostros.",
        "photo": "Foto",
        "drop_photo": "Arrastra aquí tu foto",
        "choose_photo": "Elegir foto",
        "formats": "JPG o PNG",
        "remove_scratches": "Eliminar arañazos",
        "remove_scratches_help": "Desactívalo si la foto no tiene arañazos: conservarás más detalle.",
        "enhance": "Mejorar foto",
        "enhancing": "Mejorando…",
        "enhancing_status": "Mejorando la foto. La primera vez puede tardar varios minutos.",
        "download": "Descargar foto",
        "file_suffix": "restaurada",
        "before": "Antes",
        "after": "Después",
        "before_alt": "Foto original",
        "after_alt": "Foto restaurada",
        "compare": "Comparar la foto original con la restaurada",
        "compare_value": "{percent} % de la foto original",
        "result": "Arrastra la barra para comparar. Resultado: {width} × {height} px.",
        "large_photo": "Es una foto grande: se reducirá a {max_side} px de lado mayor antes de procesarla.",
        "no_faces": "No se ha detectado ningún rostro, así que no se ha podido mejorar la cara.",
        "invalid_file": "No se ha podido abrir el archivo. Comprueba que sea una imagen JPG o PNG válida.",
        "restore_error": "No se ha podido mejorar la foto. Comprueba la conexión a internet y vuelve a intentarlo.",
        "theme": "Tema",
        "theme_system": "Tema del sistema",
        "theme_light": "Tema claro",
        "theme_dark": "Tema oscuro",
    },
    "en": {
        "language": "Language",
        "page_title": "AI photo enhancer",
        "title": "Restore your old photo",
        "subtitle": "AI removes the scratches and enhances the faces.",
        "photo": "Photo",
        "drop_photo": "Drag your photo here",
        "choose_photo": "Choose photo",
        "formats": "JPG or PNG",
        "remove_scratches": "Remove scratches",
        "remove_scratches_help": "Turn it off if the photo has no scratches: you will keep more detail.",
        "enhance": "Enhance photo",
        "enhancing": "Enhancing…",
        "enhancing_status": "Enhancing the photo. The first time can take several minutes.",
        "download": "Download photo",
        "file_suffix": "restored",
        "before": "Before",
        "after": "After",
        "before_alt": "Original photo",
        "after_alt": "Restored photo",
        "compare": "Compare the original photo with the restored one",
        "compare_value": "{percent}% of the original photo",
        "result": "Drag the slider to compare. Result: {width} × {height} px.",
        "large_photo": "This is a large photo: its longest side will be reduced to {max_side} px before processing.",
        "no_faces": "No faces were detected, so there was nothing to enhance on the face.",
        "invalid_file": "The file could not be opened. Check that it is a valid JPG or PNG image.",
        "restore_error": "The photo could not be enhanced. Check your internet connection and try again.",
        "theme": "Theme",
        "theme_system": "System theme",
        "theme_light": "Light theme",
        "theme_dark": "Dark theme",
    },
}


def default_language(locale):
    """Return the language for a browser locale: Spanish if it is Spanish or unknown, else English."""
    return "es" if (locale or "es").lower().startswith("es") else "en"
