"""JavaScript coverage calculation (scripts/js_coverage.py)."""

import json

from scripts.js_coverage import line_report, merge_reports, uncovered_offsets

SOURCE = "a();\n// nota\nif (b) {\n  c();\n}\n"
C = SOURCE.index("c();")


def block(start, end, count):
    return {"startOffset": start, "endOffset": end, "count": count}


def test_inner_ranges_override_the_outer_ones():
    functions = [{"ranges": [block(0, 10, 1), block(2, 8, 0), block(4, 6, 3)]}]

    assert uncovered_offsets(functions) == {2, 3, 6, 7}


def test_line_report_ignores_comments_and_braces():
    report = line_report(SOURCE, set(range(C, C + 4)))

    assert report["missing_lines"] == [4]
    assert round(report["percent_covered"]) == 67


def test_merge_reports_joins_what_each_process_executed(tmp_path):
    everything = set(range(len(SOURCE)))
    (tmp_path / "1.json").write_text(json.dumps({"a.js": sorted(everything - {0, 1, 2, 3})}))
    (tmp_path / "2.json").write_text(json.dumps({"a.js": [0, C, C + 1, C + 2, C + 3]}))

    assert merge_reports(tmp_path, {"a.js": SOURCE})["a.js"]["missing_lines"] == [4]


def test_a_script_that_never_ran_has_no_coverage(tmp_path):
    assert merge_reports(tmp_path, {"a.js": SOURCE})["a.js"]["percent_covered"] == 0
