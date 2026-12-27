"""Check the tests and the coverage and mutation minimums.

    python scripts/verify.py                  full check
    python scripts/verify.py --skip-mutation  tests and coverage only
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

# What the tests need in each copy of the project
PROJECT_FILES = ("src", "tests", ".streamlit", "app.py", "config.py", "pyproject.toml")

# Unit tests go first: they are the fastest at detecting a mutant
# utf8 is required on Windows: cosmic-ray cannot read accented output in another encoding
MUTATION_COMMAND = (
    f'"{Path(sys.executable).as_posix()}" -X utf8 -m pytest -x -q -p no:cacheprovider -p no:playwright '
    "tests/unit tests/integration --ignore=tests/unit/test_verify.py --ignore=tests/unit/test_js_coverage.py"
)


def low_coverage(report):
    """Return the (name, percentage) of the files and classes below the minimum."""
    measured = []
    for path, data in report["files"].items():
        measured.append((path, data["summary"]["percent_covered"]))
        # The empty name groups the code outside classes, already included in the file
        measured += [
            (f"{path}::{name}", region["summary"]["percent_covered"])
            for name, region in data["classes"].items()
            if name
        ]

    return [(name, percent) for name, percent in measured if percent < MIN_COVERAGE]


def mutation_score(outcomes):
    """Return the percentage of detected mutants, or None if there are none."""
    killed = outcomes.count(TestOutcome.KILLED)
    total = killed + outcomes.count(TestOutcome.SURVIVED)

    return 100 * killed / total if total else None


def is_ignored(mutation, lines):
    """Tell whether any line of the mutant is marked with "pragma: no mutate"."""
    return any("pragma: no mutate" in line for line in lines[mutation.start_pos[0] - 1 : mutation.end_pos[0]])


def find_mutations():
    """Return every mutation of the Python code in src/, except the ignored ones."""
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
    """Copy the files in PROJECT_FILES to another folder."""
    for name in PROJECT_FILES:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, destination / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination / name)


def enter_copy(copies):
    """Move each process to its own copy, because mutants modify the files."""
    os.chdir(copies.get())


def run_mutation(mutation, timeout):
    """Run the tests against one mutant and return it with its result."""
    return mutation, mutate_and_test([mutation], MUTATION_COMMAND, timeout)


def start_browser_tests(js_folder):
    """Start one process per test file, each with its own server and browser."""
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
    """Wait for a browser test process, print its output and tell whether it passed."""
    output, _ = process.communicate()
    print(f"\n{path.name} (navegador): {output.strip().splitlines()[-1] if process.returncode == 0 else output}")

    return process.returncode == 0


def check_coverage():
    """Run every test and tell whether they pass and reach the minimum coverage."""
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
    # Wait for all of them even if one fails, to see every error at once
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
    """Test every mutant in temporary copies and tell whether enough are detected."""
    print("\n== Mutación ==", flush=True)
    os.chdir(ROOT)
    mutations = find_mutations()

    with TemporaryDirectory(prefix="mutation-") as folder, Manager() as manager:
        copies = manager.Queue()
        for number in range(workers):
            copy = Path(folder) / str(number)
            copy_project(copy)
            copies.put(str(copy))

        # The tests must pass in the unmutated copy: otherwise every mutant would seem detected
        start = time.perf_counter()
        baseline = subprocess.run(MUTATION_COMMAND, cwd=Path(folder) / "0", capture_output=True, encoding="utf-8")
        if baseline.returncode != 0:
            print(baseline.stdout, baseline.stderr, "Los tests fallan sin mutar el código")
            return False
        # With some margin: a timeout counts as a detected mutant
        timeout = max(60, 10 * (time.perf_counter() - start))

        print(f"{len(mutations)} mutantes en {workers} procesos", flush=True)
        with ProcessPoolExecutor(workers, initializer=enter_copy, initargs=(copies,)) as pool:
            results = list(pool.map(run_mutation, mutations, [timeout] * len(mutations)))

    return report_mutation(results)


def report_mutation(results):
    """Print the undetected mutants and the score, and tell whether it is high enough."""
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
    """Run the checks and return the process exit code."""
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
