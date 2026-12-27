"""Comprueba los tests y los mínimos de cobertura y mutación.

    python scripts/verify.py                  comprobación completa
    python scripts/verify.py --skip-mutation  solo tests y cobertura
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import Manager
from pathlib import Path
from tempfile import TemporaryDirectory

from cosmic_ray.commands.init import _all_work_items
from cosmic_ray.mutating import mutate_and_test
from cosmic_ray.work_item import TestOutcome

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.js_coverage import merge_reports, read_scripts  # noqa: E402

MIN_COVERAGE = 90
MIN_MUTATION = 85

# Lo que necesitan los tests en cada copia del proyecto
PROJECT_FILES = ("src", "tests", ".streamlit", "app.py", "config.py", "pyproject.toml")

# Los unitarios van primero: son los más rápidos en detectar un mutante
# utf8 es necesario en Windows: cosmic-ray no sabe leer la salida con tildes en otra codificación
MUTATION_COMMAND = (
    f'"{Path(sys.executable).as_posix()}" -X utf8 -m pytest -x -q -p no:cacheprovider -p no:playwright '
    "tests/unit tests/integration --ignore=tests/unit/test_verify.py --ignore=tests/unit/test_js_coverage.py"
)


def low_coverage(report):
    """Devuelve (nombre, porcentaje) de los archivos y clases que no llegan al mínimo."""
    measured = []
    for path, data in report["files"].items():
        measured.append((path, data["summary"]["percent_covered"]))
        # El nombre vacío agrupa el código fuera de clases, ya incluido en el archivo
        measured += [
            (f"{path}::{name}", region["summary"]["percent_covered"])
            for name, region in data["classes"].items()
            if name
        ]

    return [(name, percent) for name, percent in measured if percent < MIN_COVERAGE]


def mutation_score(outcomes):
    """Porcentaje de mutantes detectados, o None si no hay ninguno."""
    killed = outcomes.count(TestOutcome.KILLED)
    total = killed + outcomes.count(TestOutcome.SURVIVED)

    return 100 * killed / total if total else None


def is_ignored(mutation, lines):
    """Indica si alguna línea del mutante está marcada con «pragma: no mutate»."""
    return any("pragma: no mutate" in line for line in lines[mutation.start_pos[0] - 1 : mutation.end_pos[0]])


def find_mutations():
    mutations = []
    for path in sorted(Path("src").rglob("*.py")):
        lines = path.read_text(encoding="utf-8").splitlines()
        mutations += [
            mutation
            for item in _all_work_items([path], {})
            for mutation in item.mutations
            if not is_ignored(mutation, lines)
        ]

    return mutations


def copy_project(destination):
    for name in PROJECT_FILES:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, destination / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination / name)


def enter_copy(copies):
    """Cada proceso trabaja en su propia copia, porque los mutantes modifican los archivos."""
    os.chdir(copies.get())


def run_mutation(mutation, timeout):
    return mutation, mutate_and_test([mutation], MUTATION_COMMAND, timeout)


def start_browser_tests(js_folder):
    """Lanza un proceso por archivo de tests, cada uno con su servidor y su navegador."""
    processes = []
    for path in sorted((ROOT / "tests" / "e2e").glob("test_*.py")):
        process = subprocess.Popen(
            [sys.executable, "-X", "utf8", "-m", "pytest", "-q", "-p", "no:cacheprovider", str(path)],
            cwd=ROOT,
            env=os.environ | {"JS_COVERAGE": str(js_folder)},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        )
        processes.append((path, process))

    return processes


def finish_browser_tests(path, process):
    output, _ = process.communicate()
    print(f"\n{path.name} (navegador): {output.strip().splitlines()[-1] if process.returncode == 0 else output}")

    return process.returncode == 0


def check_coverage():
    print("== Tests y cobertura ==", flush=True)
    js_folder = ROOT / "js-coverage"
    shutil.rmtree(js_folder, ignore_errors=True)
    js_folder.mkdir()
    browser_tests = start_browser_tests(js_folder)

    report_path = ROOT / "coverage.json"
    report_path.unlink(missing_ok=True)
    tests = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-q", "tests/unit", "tests/integration",
            "--cov", "--cov-report=term", f"--cov-report=json:{report_path}",
        ],
        cwd=ROOT,
    )
    # Se espera a todos aunque alguno falle, para ver de una vez todos los errores
    browser_passed = [finish_browser_tests(*process) for process in browser_tests]
    if tests.returncode != 0 or not all(browser_passed):
        return False

    failures = low_coverage(json.loads(report_path.read_text(encoding="utf-8")))
    for name, data in merge_reports(js_folder, read_scripts()).items():
        print(f"{name}: {data['percent_covered']:.0f} %, líneas sin ejecutar: {data['missing_lines'] or 'ninguna'}")
        if data["percent_covered"] < MIN_COVERAGE:
            failures.append((name, data["percent_covered"]))

    for name, percent in failures:
        print(f"  {name}: {percent:.1f} %, por debajo del {MIN_COVERAGE} %")
    print(f"Cobertura mínima del {MIN_COVERAGE} % por archivo y clase: {'NO' if failures else 'sí'}")

    return not failures


def check_mutation(workers):
    print("\n== Mutación ==", flush=True)
    os.chdir(ROOT)
    mutations = find_mutations()

    with TemporaryDirectory(prefix="mutation-") as folder, Manager() as manager:
        copies = manager.Queue()
        for number in range(workers):
            copy = Path(folder) / str(number)
            copy_project(copy)
            copies.put(str(copy))

        # Sin mutar, los tests deben pasar en la copia: si no, todo parecería detectado
        start = time.perf_counter()
        baseline = subprocess.run(MUTATION_COMMAND, cwd=Path(folder) / "0", capture_output=True, encoding="utf-8")
        if baseline.returncode != 0:
            print(baseline.stdout, baseline.stderr, "Los tests fallan sin mutar el código")
            return False
        # Con margen: un tiempo agotado cuenta como mutante detectado
        timeout = max(60, 10 * (time.perf_counter() - start))

        print(f"{len(mutations)} mutantes en {workers} procesos", flush=True)
        with ProcessPoolExecutor(workers, initializer=enter_copy, initargs=(copies,)) as pool:
            results = list(pool.map(run_mutation, mutations, [timeout] * len(mutations)))

    return report_mutation(results)


def report_mutation(results):
    by_file = defaultdict(list)
    for mutation, result in results:
        by_file[mutation.module_path.as_posix()].append(result.test_outcome)
        if result.test_outcome != TestOutcome.KILLED:
            print(f"\n{mutation.module_path.as_posix()}:{mutation.start_pos[0]} {mutation.operator_name}")
            print(result.diff if result.test_outcome == TestOutcome.SURVIVED else result.output)

    print()
    for path, outcomes in by_file.items():
        print(f"  {path}: {outcomes.count(TestOutcome.KILLED)}/{len(outcomes)}")

    outcomes = [result.test_outcome for _, result in results]
    timeouts = sum(result.output == "timeout" for _, result in results)
    not_run = sum(outcome not in (TestOutcome.KILLED, TestOutcome.SURVIVED) for outcome in outcomes)
    score = mutation_score(outcomes)
    if score is None:
        print("No se ha probado ningún mutante")
        return False

    print(f"Detectados: {score:.1f} % (mínimo {MIN_MUTATION} %), {timeouts} por tiempo agotado")
    if not_run:
        print(f"{not_run} mutantes no se han podido ejecutar")

    return score >= MIN_MUTATION and not not_run


def main():
    parser = argparse.ArgumentParser(description="Comprueba tests, cobertura y mutación")
    parser.add_argument("--skip-mutation", action="store_true", help="solo tests y cobertura")
    parser.add_argument(
        "--workers",
        type=int,
        default=max(1, min(12, (os.cpu_count() or 2) * 3 // 4)),
        help="procesos para la mutación (por defecto, tres cuartos de los núcleos, hasta 12)",
    )
    options = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    passed = check_coverage() and (options.skip_mutation or check_mutation(options.workers))
    print("\nVerificación superada" if passed else "\nVerificación NO superada")

    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
