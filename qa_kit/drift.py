"""Compares two runs of the same tests. The same product should get the same verdicts.

A verdict that changes with no change in the product means that the test, the data or the judge
can't be trusted yet.
"""

from . import results


def load(folder):
    """The rows of a saved run. A folder without results is a mistake, not an empty run."""
    rows = results.rows(folder)
    if not rows:
        raise SystemExit(f"There are no results in {folder}, so there is nothing to compare.")
    return rows


def compare(first, second):
    """Verdicts that are the same, and the list of the ones that are not."""
    before = {row["id"]: row["verdict"] for row in first}
    after = {row["id"]: row["verdict"] for row in second}
    changed = [
        (test, before.get(test, "did not run"), after.get(test, "did not run"))
        for test in sorted(before.keys() | after.keys())
        if before.get(test) != after.get(test)
    ]
    return len(before.keys() | after.keys()) - len(changed), changed
