"""Plants mistakes in good results and checks that the result gate refuses each one."""

import json
from types import SimpleNamespace

import pytest

from qa_kit import evidence, gate, results
from qa_kit.rules import Rule

RULE = Rule("CRT-01", "The total is right.", "Cart", "P1")
PLAN = SimpleNamespace(rules={"CRT-01": RULE}, tested={"CRT-01"}, fingerprint="the plan")


@pytest.fixture
def run(tmp_path):
    """Saves one good result, after a change that plants a mistake, and returns what the gate says."""

    def judge(change=lambda row: None, fingerprint="the plan", after=lambda build: None):
        row = {
            "id": "test_total",
            "title": "Total",
            "rules": [{"id": "CRT-01", "quote": "The total is right."}],
            "verdict": "PASS",
            "checks": [{"what": "total", "expected": "5", "actual": "5", "ok": True}],
            "data": {},
            "steps": ["GET /cart"],
            "evidence": [evidence.keep(tmp_path, "total.json", {"total": 5})],
            "problem": "",
            "seconds": 0.1,
        }
        change(row)
        results.save("python", [row], tmp_path)
        if fingerprint:
            (tmp_path / "plan.json").write_text(json.dumps({"fingerprint": fingerprint, "reviewer": "Mona"}))
        after(tmp_path)
        return gate.problems(PLAN, tmp_path)

    return judge


def test_good_results_pass(run):
    assert run() == []


def test_an_honest_failure_passes_the_gate(run):
    assert run(lambda row: row.update(verdict="FAIL", problem="total: expected 5, got 4")) == []


@pytest.mark.parametrize(
    ("mistake", "answer"),
    [
        ({"verdict": "OK"}, "unknown verdict OK"),
        ({"checks": []}, "passed without checking anything"),
        ({"checks": [{"what": "total", "expected": "5", "actual": "4", "ok": False}]}, "passed with a failed check"),
        ({"evidence": []}, "has no evidence"),
        ({"evidence": [{"file": "evidence/other.json", "sha256": ""}]}, "evidence/other.json is missing"),
        (
            {"rules": [{"id": "CRT-01", "quote": "The total looks right."}]},
            "its quote of CRT-01 is not in the rules file",
        ),
        ({"verdict": "FAIL"}, "fail: no reason given"),
        ({"verdict": "FAIL", "problem": "wrong total", "steps": []}, "failed without the steps to repeat it"),
        ({"verdict": "BLOCKED", "problem": "no server"}, "blocked: no server"),
        ({"verdict": "SKIPPED", "problem": "later"}, "skipped: later"),
    ],
)
def test_a_planted_mistake_is_refused(run, mistake, answer):
    assert f"test_total: {answer}" in run(lambda row: row.update(mistake))


def test_evidence_changed_after_the_test_is_refused(run):
    def change_it(build):
        [file] = (build / "evidence").iterdir()
        file.write_text('{"total": 6}')

    [problem] = run(after=change_it)
    assert problem.endswith("was changed after the test")


def test_tests_that_differ_in_letter_case_keep_their_own_evidence(tmp_path):
    names = ["test_search[saffron].json", "test_search[SAFFRON].json", "test_search[زعفران].json"]
    kept = [evidence.keep(tmp_path, name, {"search": name}) for name in names]
    assert len({entry["file"].lower() for entry in kept}) == 3
    assert [evidence.problem(tmp_path, entry) for entry in kept] == [None, None, None]


def test_a_changed_count_is_refused(run):
    def change_it(build):
        path = build / "results" / "python.json"
        path.write_text(path.read_text().replace('"PASS": 1', '"PASS": 2'))

    assert run(after=change_it) == ["python: the counts don't match the rows"]


def test_a_plan_nobody_reviewed_is_refused(run):
    assert run(fingerprint=None) == ["the plan was never locked by a reviewer"]


def test_a_plan_changed_after_the_review_is_refused(run):
    assert run(fingerprint="an older plan") == ["the plan changed after Mona locked it"]


def test_a_planned_rule_that_never_ran_is_refused(run):
    assert "CRT-01 was planned but never ran" in run(lambda row: row.update(rules=[]))


def test_no_results_at_all_is_refused(tmp_path):
    assert gate.problems(PLAN, tmp_path) == ["there are no results"]
