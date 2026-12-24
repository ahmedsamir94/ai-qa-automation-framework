"""The pytest side of the kit: the `rule` mark, the `check` fixture and the result rows."""

import pytest

from . import config, evidence, results


def rule(rule_id, quote):
    """Link a test to the rule it proves. The quote must be the rule's exact words."""
    return pytest.mark.rule(rule_id, quote)


class Check:
    """Compares two values, records both, and fails the test when they differ.

    Because the values are recorded on a pass too, the report can show what was really seen.
    """

    def __init__(self):
        self.checks, self.data, self.steps, self.seen = [], {}, [], []

    def __call__(self, what, actual, expected):
        # 1 and True are equal in Python, but not the same answer in a report.
        ok = actual == expected and _text(actual) == _text(expected)
        self.checks.append({"what": what, "expected": _text(expected), "actual": _text(actual), "ok": ok})
        assert ok, f"{what}: expected {expected!r}, got {actual!r}"

    def used(self, **data):
        """Note the test data, so anyone can repeat the test."""
        self.data.update({key: str(value) for key, value in data.items()})

    def keep(self, step, **content):
        """Note a step and what came back, for the list of steps and the evidence file."""
        self.steps.append(step)
        self.seen.append({"step": step} | content)


def _text(value):
    return str(_in_order(value))


def _in_order(value):
    if isinstance(value, dict):
        return {key: _in_order(value[key]) for key in sorted(value, key=str)}
    return [_in_order(one) for one in value] if isinstance(value, list) else value


@pytest.fixture
def check(request):
    request.node.qa_check = Check()
    return request.node.qa_check


def pytest_configure(config):
    config.addinivalue_line("markers", "rule(id, quote): the rule this test proves, in its exact words")
    config.qa_rows = []


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    phases = item.__dict__.setdefault("qa_phases", {})
    phases[report.when] = report
    if report.when == "teardown" and any(item.iter_markers("rule")):
        item.config.qa_rows.append(_row(item, phases))
    return report


def _row(item, phases):
    check = getattr(item, "qa_check", None) or Check()
    broken = next((phase for phase in phases.values() if phase.failed), None)
    if broken:
        verdict = "FAIL" if broken.when == "call" else "BLOCKED"
        problem = getattr(broken.longrepr, "reprcrash", None)
        problem = problem.message.splitlines()[0] if problem else str(broken.longrepr)[:300]
        problem = problem.removeprefix("AssertionError: ")
    elif skipped := next((phase for phase in phases.values() if phase.skipped), None):
        verdict, problem = "SKIPPED", _reason(skipped)
    else:
        verdict, problem = "PASS", ""
    kept = []
    if check.seen:
        kept.append(evidence.keep(config.BUILD, f"{item.nodeid}.json", check.seen))
    name = item.originalname.removeprefix("test_").replace("_", " ")
    case = f" ({item.callspec.id})" if hasattr(item, "callspec") else ""
    return {
        "id": item.nodeid,
        "title": name[:1].upper() + name[1:] + case,
        "rules": [{"id": mark.args[0], "quote": mark.args[1]} for mark in item.iter_markers("rule")],
        "verdict": verdict,
        "checks": check.checks,
        "data": check.data,
        "steps": check.steps,
        "evidence": kept,
        "problem": problem,
        "seconds": round(sum(phase.duration for phase in phases.values()), 3),
    }


def _reason(skipped):
    if hasattr(skipped, "wasxfail"):
        return f"expected to fail: {skipped.wasxfail or 'no reason given'}"
    return str(skipped.longrepr[-1])


def pytest_sessionfinish(session):
    if session.config.qa_rows:
        results.save("python", session.config.qa_rows)
