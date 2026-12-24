"""Plants mistakes in good results and checks that the result gate refuses each one."""

import json
from types import SimpleNamespace

import pytest

from qa_kit import evidence, gate, results
from qa_kit.rules import Rule

RULE = Rule("CRT-01", "The total is right.", "Cart", "P1")
LOCKED = "2026-01-01T00:00:00+00:00"
PLAN = SimpleNamespace(rules={"CRT-01": RULE}, tested={"CRT-01"}, fingerprint="the plan")


@pytest.fixture
def run(tmp_path):
    """Saves one good result, after a change that plants a mistake, and returns what the gate says."""

    def judge(change=lambda row: None, fingerprint="the plan", after=lambda build: None, cases=("test_total",)):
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
            lock = {"fingerprint": fingerprint, "reviewer": "Mona", "locked_at": LOCKED, "cases": list(cases)}
            (tmp_path / "plan.json").write_text(json.dumps(lock))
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
    assert run(fingerprint="an older plan") == ["the rules or the tests changed after Mona locked the plan"]


def test_a_planned_case_that_never_ran_is_refused(run):
    assert run(cases=["test_total", "test_total[phone]"]) == ["test_total[phone] was planned but never ran"]


def test_a_case_outside_the_plan_is_refused(run):
    assert "test_total is not in the locked plan" in run(cases=[])


def test_a_value_changed_behind_a_green_mark_is_refused(run):
    def change_it(row):
        row["checks"][0]["actual"] = "999"

    assert run(change_it) == ["test_total: total: marked as right, but 999 is not 5"]


def test_results_from_before_the_lock_are_refused(run):
    def change_it(build):
        path = build / "results" / "python.json"
        saved = json.loads(path.read_text()) | {"finished": "2020-01-01T00:00:00+00:00"}
        path.write_text(json.dumps(saved))

    assert run(after=change_it) == ["python: ran before the plan was locked"]


def test_suites_of_different_versions_are_refused(run):
    def change_it(build):
        saved = json.loads((build / "results" / "python.json").read_text())
        saved |= {"suite": "web", "version": "old", "rows": [], "counts": {}}
        (build / "results" / "web.json").write_text(json.dumps(saved))

    [problem] = run(after=change_it)
    assert problem.startswith("the suites tested different versions")


def test_no_results_at_all_is_refused(tmp_path):
    assert gate.problems(PLAN, tmp_path) == ["there are no results"]
