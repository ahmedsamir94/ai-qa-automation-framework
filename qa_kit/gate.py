"""The result gate: may this report be handed over?

A report reaches a person only when every line in it can be proved. The gate never asks an agent,
or the person who ran the tests, whether the work is good enough. It checks.

It is there for mistakes, shortcuts and forgotten runs. It can't stop somebody who sets out to
forge a whole build folder.
"""

from collections import Counter

from . import config, evidence, plan, results, rules


def problems(current, build=config.BUILD):
    """Everything that stops the hand-over. `current` is the plan as it is in the code now."""
    suites = results.load(build)
    rows = [row for suite in suites for row in suite["rows"]]
    if not rows:
        return ["there are no results"]
    lock = plan.locked(build)
    found = plan.lock_problems(current, lock)
    if lock:
        found += _missing_or_extra(rows, lock["cases"])
        found += [f"{s['suite']}: ran before the plan was locked" for s in suites if s["finished"] < lock["locked_at"]]
    versions = {suite["version"] for suite in suites}
    if len(versions) > 1:
        found.append(f"the suites tested different versions: {', '.join(sorted(versions))}")
    for suite in suites:
        if suite["counts"] != dict(Counter(row["verdict"] for row in suite["rows"])):
            found.append(f"{suite['suite']}: the counts don't match the rows")
    for row in rows:
        found += [f"{row['id']}: {problem}" for problem in _row_problems(row, current.rules, build)]
    return found


def _missing_or_extra(rows, cases):
    ran = Counter(row["id"] for row in rows)
    found = [f"{case} was planned but never ran" for case in sorted(set(cases) - set(ran))]
    found += [f"{case} is not in the locked plan" for case in sorted(set(ran) - set(cases))]
    return found + [f"{case} has {count} results" for case, count in sorted(ran.items()) if count > 1]


def _row_problems(row, known, build):
    if row["verdict"] not in results.VERDICTS:
        yield f"unknown verdict {row['verdict']}"
    if not row["rules"]:
        yield "names no rule"
    for link in row["rules"]:
        if link["id"] not in known or not rules.same_words(link["quote"], known[link["id"]].text):
            yield f"its quote of {link['id']} is not in the rules file"
    if row["verdict"] == "PASS" and not row["checks"]:
        yield "passed without checking anything"
    if row["verdict"] == "PASS" and not all(check["ok"] for check in row["checks"]):
        yield "passed with a failed check"
    for check in row["checks"]:
        if check["ok"] and check["expected"] != check["actual"]:
            yield f"{check['what']}: marked as right, but {check['actual']} is not {check['expected']}"
    if row["verdict"] in ("BLOCKED", "SKIPPED") or (row["verdict"] == "FAIL" and not row["problem"]):
        yield f"{row['verdict'].lower()}: {row['problem'] or 'no reason given'}"
    if row["verdict"] == "FAIL" and not row["steps"]:
        yield "failed without the steps to repeat it"
    if row["verdict"] in ("PASS", "FAIL") and not row["evidence"]:
        yield "has no evidence"
    for entry in row["evidence"]:
        if problem := evidence.problem(build, entry):
            yield problem
