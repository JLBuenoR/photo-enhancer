"""Page and restoration settings."""

PAGE_CONFIG = {
    "page_title": "Mejorador de Fotos con IA",
    "page_icon": "✨",
    "layout": "centered"
}


CONFIG = {
    # GFPGAN model
    "model_url": "https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.3.pth",
    "upscale": 2,
    "arch": "clean",
    "channel_multiplier": 2,
    # No effect with arch "clean": GFPGAN ignores it
    "enhancement_weight": 0.5,

    # Maximum longest side (px) before processing: without and with scratch removal
    "max_side": 2048,
    "scratch_max_side": 1024,

    # Maximum longest side (px) of the previews; the download is not affected
    "preview_max_side": 1600,

    # Accepted file extensions
    "allowed_formats": ['jpg', 'jpeg', 'png']
}