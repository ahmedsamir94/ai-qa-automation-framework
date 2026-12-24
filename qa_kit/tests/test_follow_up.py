"""The parts that work on finished runs: defects, run-to-run comparison and the report."""

import pytest

from qa_kit import defects, drift, evidence, faults, report, results
from qa_kit.rules import Rule

RULES = {"CRT-01": Rule("CRT-01", "The total is right.", "Cart", "P1")}


def row(verdict, test="test_total"):
    actual = "5" if verdict == "PASS" else "<4>"
    return {
        "id": test,
        "title": "Total of two lines",
        "rules": [{"id": "CRT-01", "quote": "The total is right."}],
        "verdict": verdict,
        "checks": [{"what": "total", "expected": "5", "actual": actual, "ok": verdict == "PASS"}],
        "data": {"product": "SKU-1"},
        "steps": ["GET /cart"],
        "evidence": [],
        "problem": "" if verdict == "PASS" else "total: expected 5, got <4>",
        "seconds": 0.1,
    }


def test_a_defect_opens_closes_and_reopens(tmp_path):
    seen = []
    for verdict in ["PASS", "FAIL", "FAIL", "PASS", "FAIL"]:
        results.save("python", [row(verdict)], tmp_path)
        seen.append([(defect["id"], defect["status"]) for defect in defects.update(RULES, tmp_path)])
    one_open, one_closed = [("DEF-001", "open")], [("DEF-001", "closed")]
    assert seen == [[], one_open, one_open, one_closed, one_open]


def test_a_defect_says_what_was_expected_and_how_to_repeat_it(tmp_path):
    results.save("python", [row("FAIL")], tmp_path)
    [defect] = defects.update(RULES, tmp_path)
    assert (defect["expected"], defect["actual"], defect["severity"]) == ("total: 5", "total: <4>", "high")
    assert defect["steps"] == ["GET /cart"]


def test_a_blocked_retest_does_not_close_a_defect(tmp_path):
    for verdict in ["FAIL", "BLOCKED"]:
        results.save("python", [row(verdict)], tmp_path)
        [defect] = defects.update(RULES, tmp_path)
    assert defect["status"] == "open"


def test_two_equal_runs_have_no_drift():
    assert drift.compare([row("PASS")], [row("PASS")]) == (1, [])


def test_changed_and_missing_verdicts_are_listed():
    same, changed = drift.compare([row("PASS"), row("PASS", "b")], [row("FAIL"), row("PASS", "c")])
    assert same == 0
    assert changed == [
        ("b", "PASS", "did not run"),
        ("c", "did not run", "PASS"),
        ("test_total", "PASS", "FAIL"),
    ]


def test_the_report_shows_failures_first_and_escapes_values(tmp_path):
    results.save("python", [row("PASS", "a"), row("FAIL", "b")], tmp_path)
    page = report.page(RULES, {"reviewer": "Mona"}, tmp_path)
    assert "1 of 2 tests failed" in page
    assert "Plan reviewed by Mona" in page
    assert page.index("data-verdict='FAIL'") < page.index("data-verdict='PASS'")
    assert "&lt;4&gt;" in page
    assert "<4>" not in page


def test_the_summary_names_each_failure(tmp_path):
    results.save("python", [row("FAIL")], tmp_path)
    text = report.summary(RULES, tmp_path)
    assert "| Cart | 1 | 0 | 1 | 0 |" in text
    assert "- CRT-01, Total of two lines: total: expected 5, got <4>" in text


def test_the_summary_counts_only_the_rules_that_ran(tmp_path):
    results.save("python", [row("PASS")], tmp_path)
    two = RULES | {"CRT-02": Rule("CRT-02", "The cart keeps ten lines.", "Cart", "P2")}
    assert "2 rules, 50% of them tested, 1 tests." in report.summary(two, tmp_path)


def test_a_defect_keeps_the_evidence_of_its_failure(tmp_path):
    for verdict, total in [("FAIL", 4), ("PASS", 5)]:
        kept = row(verdict) | {"evidence": [evidence.keep(tmp_path, "total.json", {"total": total})]}
        results.save("python", [kept], tmp_path)
        [defect] = defects.update(RULES, tmp_path)
    assert defect["status"] == "closed"
    assert '"total": 4' in (tmp_path / defect["evidence"][0]).read_text()


def test_a_missing_run_is_not_a_run_without_changes(tmp_path):
    with pytest.raises(SystemExit, match="nothing to compare"):
        drift.load(tmp_path / "no-such-run")


def test_only_a_failure_of_a_healthy_test_catches_a_fault():
    healthy = {"test_total"}
    assert faults.judge("CRT-01", [row("FAIL")], healthy) == (True, ["CRT-01"])
    assert faults.judge("CRT-01", [row("BLOCKED")], healthy) == (False, [])
    assert faults.judge("CRT-01", [row("FAIL", "already_red")], healthy) == (False, [])
