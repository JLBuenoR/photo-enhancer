
PAGE_CONFIG = {
    "page_title": "Mejorador de Fotos con IA",
    "page_icon": "✨",
    "layout": "centered"
}


CONFIG = {
    # Modelo GFPGAN
    "model_url": "https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.3.pth",
    "upscale": 2,
    "arch": "clean",
    "channel_multiplier": 2,
    "enhancement_weight": 0.5,

    # Tamaño máximo (px) del lado mayor antes de procesar
    "max_side": 2048,
    "scratch_max_side": 1024,

    # Tamaño máximo (px) de las vistas previas, no afecta a la descarga
    "preview_max_side": 1600,

    # Formatos permitidos
    "allowed_formats": ['jpg', 'jpeg', 'png']
}