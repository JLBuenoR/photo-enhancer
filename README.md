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
2. Desactiva «Eliminar arañazos» si la foto no los tiene.
3. Pulsa «Mejorar foto».
4. Arrastra la barra sobre la foto para comparar el antes y el después. También funciona con las flechas del teclado.
5. Descarga el resultado en PNG.

Arriba se elige el idioma (español o inglés) y el tema (sistema, claro u oscuro). Por defecto se usan los del navegador.

La primera vez se descargan los modelos (alrededor de 1 GB), así que hace falta conexión a internet.

## Tests

```powershell
pip install -r requirements-dev.txt
python scripts/verify.py
```

`verify.py` ejecuta los tests y falla si no se alcanzan los mínimos: **90 % de cobertura** (líneas y ramas) en cada archivo y clase, y **85 % de mutantes detectados**. Resultado actual: 100 % de cobertura en `src/` y 97 % de mutantes detectados.

| Comando | Qué ejecuta |
|---|---|
| `pytest` | Tests unitarios y de integración, con los modelos de IA simulados |
| `pytest -m integration` | Solo los de integración |
| `pytest -m models` | Restauración con los modelos reales; puede descargar alrededor de 1 GB |
| `python scripts/verify.py --skip-mutation` | Tests y cobertura, sin mutación |

Se usan `pytest` y `unittest.mock`, `AppTest` de Streamlit para probar la aplicación completa sin navegador, `coverage.py` para la cobertura y `cosmic-ray` para la mutación: introduce pequeños errores en copias del código y comprueba que algún test los detecta.

## Límites

- Las fotos grandes se reducen antes de procesarlas: a 1024 px de lado mayor al eliminar arañazos y a 2048 px si no. Después, el resultado se amplía ×2. Los límites se ajustan en `config.py`.
- Si no se detecta ningún rostro, la aplicación avisa y solo se aplica el resto del proceso.
- La IA reconstruye las zonas dañadas y puede inventar detalles que no estaban en la foto.

## Estructura

| Archivo | Contenido |
|---|---|
| `app.py` | Punto de entrada |
| `config.py` | Configuración de la página y los modelos |
| `.streamlit/config.toml` | Colores del tema claro y oscuro |
| `src/ui.py` | Interfaz Streamlit |
| `src/components.py` | Comparador con barra deslizante y selector de tema |
| `src/i18n.py` | Textos en español e inglés |
| `src/assets/` | HTML, CSS, JavaScript y banderas de la interfaz |
| `src/models.py` | `PhotoRestorer`, `ScratchRemover` e `ImageEnhancer` |
| `src/utils.py` | Carga, conversión y tamaño de imágenes |
| `tests/` | Tests unitarios y de integración |
| `scripts/verify.py` | Comprobación de tests, cobertura y mutación |
