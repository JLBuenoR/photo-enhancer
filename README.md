# Mejorador de fotos con IA

Aplicación web que restaura fotos antiguas: elimina los arañazos con `zeroscratches` y mejora los rostros con [GFPGAN](https://github.com/TencentARC/GFPGAN).

## Instalación

Requiere Python 3.11. En Windows (PowerShell):

```powershell
py -3.11 -m venv venv311
venv311\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Uso

```powershell
streamlit run app.py
```

1. Sube una foto JPG o PNG.
2. Desmarca «Eliminar arañazos» si la foto no los tiene.
3. Pulsa «Mejorar foto», compara el resultado y descárgalo en PNG.

La primera vez se descargan los modelos (alrededor de 1 GB), así que hace falta conexión a internet.

## Límites

- Las fotos grandes se reducen antes de procesarlas: a 1024 px de lado mayor al eliminar arañazos y a 2048 px si no. Después, el resultado se amplía ×2. Los límites se ajustan en `config.py`.
- Si no se detecta ningún rostro, la aplicación avisa y solo se aplica el resto del proceso.
- La IA reconstruye las zonas dañadas y puede inventar detalles que no estaban en la foto.

## Estructura

| Archivo | Contenido |
|---|---|
| `app.py` | Punto de entrada |
| `config.py` | Configuración de la página y los modelos |
| `src/ui.py` | Interfaz Streamlit |
| `src/models.py` | `PhotoRestorer`, `ScratchRemover` e `ImageEnhancer` |
| `src/utils.py` | Carga, conversión y tamaño de imágenes |
