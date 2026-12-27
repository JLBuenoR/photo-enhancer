"""Line coverage of the interface's JavaScript files, measured by Chromium itself."""

import json
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "src" / "assets"


def read_scripts():
    """Return the source of each JavaScript file in src/assets/, by name."""
    return {path.name: path.read_text(encoding="utf-8") for path in sorted(ASSETS.glob("*.js"))}


def uncovered_offsets(functions):
    """Return the source positions that never ran, from V8's coverage format."""
    missing = set()
    # Inner ranges come later and refine what the outer one says
    for function in functions:
        for block in function["ranges"]:
            offsets = range(block["startOffset"], block["endOffset"])
            if block["count"]:
                missing.difference_update(offsets)
            else:
                missing.update(offsets)

    return missing


def line_report(source, missing):
    """Return the percentage of executed lines and the numbers of the missing ones."""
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
    """Merge the reports of several processes: only what none of them ran is missing."""
    missing = {name: set(range(len(source))) for name, source in scripts.items()}
    for path in Path(folder).glob("*.json"):
        for name, offsets in json.loads(path.read_text(encoding="utf-8")).items():
            missing[name] &= set(offsets)

    return {name: line_report(source, missing[name]) for name, source in scripts.items()}
