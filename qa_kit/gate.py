"""The result gate: may this report be handed over?

A report reaches a person only when every line in it can be proved. The gate never asks an agent,
or the person who ran the tests, whether the work is good enough. It checks.
"""

from collections import Counter

from . import config, evidence, plan, results, rules


def problems(current, build=config.BUILD):
    """Everything that stops the hand-over. `current` is the plan as it is in the code now."""
    suites = results.load(build)
    rows = [row for suite in suites for row in suite["rows"]]
    if not rows:
        return ["there are no results"]
    found = _plan_problems(current, build)
    for suite in suites:
        if suite["counts"] != dict(Counter(row["verdict"] for row in suite["rows"])):
            found.append(f"{suite['suite']}: the counts don't match the rows")
    for row in rows:
        found += [f"{row['id']}: {problem}" for problem in _row_problems(row, current.rules, build)]
    proved = {link["id"] for row in rows if row["verdict"] in ("PASS", "FAIL") for link in row["rules"]}
    found += [f"{rule_id} was planned but never ran" for rule_id in sorted(current.tested - proved)]
    return found


def _plan_problems(current, build):
    lock = plan.locked(build)
    if lock is None:
        return ["the plan was never locked by a reviewer"]
    if lock["fingerprint"] != current.fingerprint:
        return [f"the plan changed after {lock['reviewer']} locked it"]
    return []


def _row_problems(row, known, build):
    if row["verdict"] not in results.VERDICTS:
        yield f"unknown verdict {row['verdict']}"
    for link in row["rules"]:
        if link["id"] not in known or not rules.same_words(link["quote"], known[link["id"]].text):
            yield f"its quote of {link['id']} is not in the rules file"
    if row["verdict"] == "PASS" and not row["checks"]:
        yield "passed without checking anything"
    if row["verdict"] == "PASS" and not all(check["ok"] for check in row["checks"]):
        yield "passed with a failed check"
    if row["verdict"] in ("BLOCKED", "SKIPPED") or (row["verdict"] == "FAIL" and not row["problem"]):
        yield f"{row['verdict'].lower()}: {row['problem'] or 'no reason given'}"
    if row["verdict"] == "FAIL" and not row["steps"]:
        yield "failed without the steps to repeat it"
    if row["verdict"] in ("PASS", "FAIL") and not row["evidence"]:
        yield "has no evidence"
    for entry in row["evidence"]:
        if problem := evidence.problem(build, entry):
            yield problem
