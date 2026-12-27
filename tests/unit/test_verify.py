"""Minimums applied by scripts/verify.py."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from cosmic_ray.work_item import TestOutcome as Outcome

from scripts import verify


def region(percent):
    return {"summary": {"percent_covered": percent}}


def result(outcome, output=""):
    mutation = SimpleNamespace(module_path=Path("src/a.py"), start_pos=(1, 0), operator_name="Op")
    return mutation, SimpleNamespace(test_outcome=outcome, output=output, diff="diff")


def test_low_coverage_checks_files_and_classes():
    report = {
        "files": {
            "a.py": region(95) | {"classes": {"Bien": region(90), "Mal": region(89.9), "": region(10)}},
            "b.py": region(50) | {"classes": {}},
        }
    }

    assert verify.low_coverage(report) == [("a.py::Mal", 89.9), ("b.py", 50)]


def test_mutation_score_only_counts_executed_mutants():
    outcomes = [Outcome.KILLED] * 3 + [Outcome.SURVIVED, Outcome.INCOMPETENT, None]

    assert verify.mutation_score(outcomes) == 75


def test_mutation_score_without_mutants():
    assert verify.mutation_score([]) is None


@pytest.mark.parametrize(("start", "end", "ignored"), [(1, 1, False), (2, 2, True), (1, 3, True), (3, 3, False)])
def test_is_ignored_looks_at_every_line_of_the_mutant(start, end, ignored):
    lines = ["a = 1", "b = 2  # pragma: no mutate", "c = 3"]

    assert verify.is_ignored(SimpleNamespace(start_pos=(start, 0), end_pos=(end, 5)), lines) is ignored


@pytest.mark.parametrize(
    ("killed", "survived", "not_run", "passed"),
    [(85, 15, 0, True), (84, 16, 0, False), (100, 0, 1, False), (0, 0, 0, False)],
)
def test_report_mutation_applies_the_minimum(killed, survived, not_run, passed):
    results = [result(Outcome.KILLED)] * killed
    results += [result(Outcome.SURVIVED)] * survived
    results += [result(Outcome.INCOMPETENT)] * not_run

    assert verify.report_mutation(results) is passed
