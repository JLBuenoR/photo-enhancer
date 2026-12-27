"""Cobertura de los archivos JavaScript de la interfaz, medida por el propio Chromium."""

import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "src" / "assets"


def read_scripts():
    return {path.name: path.read_text(encoding="utf-8") for path in sorted(ASSETS.glob("*.js"))}


def uncovered_offsets(functions):
    """Posiciones del código que no se han ejecutado, según el formato de V8."""
    missing = set()
    # Los rangos interiores van después y concretan lo que dice el exterior
    for function in functions:
        for block in function["ranges"]:
            offsets = range(block["startOffset"], block["endOffset"])
            if block["count"]:
                missing.difference_update(offsets)
            else:
                missing.update(offsets)

    return missing


def line_report(source, missing):
    """Devuelve el porcentaje de líneas ejecutadas y los números de las que faltan."""
    total, missing_lines, offset = 0, [], 0
    for number, line in enumerate(source.splitlines(keepends=True), start=1):
        code = line.strip()
        if code.strip("{}();,") and not code.startswith("//"):
            total += 1
            if any(offset + i in missing for i, char in enumerate(line) if not char.isspace()):
                missing_lines.append(number)
        offset += len(line)

    percent = 100 * (total - len(missing_lines)) / total if total else 100.0
    return {"percent_covered": percent, "missing_lines": missing_lines}


def merge_reports(folder, scripts):
    """Une los informes de varios procesos: solo falta lo que no ha ejecutado ninguno."""
    missing = {name: set(range(len(source))) for name, source in scripts.items()}
    for path in Path(folder).glob("*.json"):
        for name, offsets in json.loads(path.read_text(encoding="utf-8")).items():
            missing[name] &= set(offsets)

    return {name: line_report(source, missing[name]) for name, source in scripts.items()}
