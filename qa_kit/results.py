"""One result format for every suite, whatever tool ran it.

A results file holds the suite name, the version that was tested, the counts and one row per test:

    id         the test
    title      what it proves, in plain words
    rules      the rules it is linked to, each with the words the test quotes
    verdict    PASS, FAIL, BLOCKED (it could not run) or SKIPPED
    checks     what was compared: expected, actual, ok
    data       the test data it used
    steps      what was done, enough to repeat it
    evidence   files with their fingerprints
    problem    for anything but a PASS: what went wrong
    seconds    how long it took

pytest writes it through qa_kit/testing.py, Playwright through suites/web/support/reporter.js.
"""

import json
import subprocess
from collections import Counter
from datetime import UTC, datetime

from . import config

VERDICTS = ("PASS", "FAIL", "BLOCKED", "SKIPPED")


def version():
    """The commit under test, with a mark when there are uncommitted changes."""
    command = ["git", "describe", "--always", "--dirty"]
    done = subprocess.run(command, cwd=config.ROOT, capture_output=True, text=True, check=False)
    return done.stdout.strip() or "not under version control"


def save(suite, rows, build=config.BUILD):
    folder = build / "results"
    folder.mkdir(parents=True, exist_ok=True)
    content = {
        "suite": suite,
        "version": version(),
        "finished": datetime.now(UTC).isoformat(timespec="seconds"),
        "counts": dict(Counter(row["verdict"] for row in rows)),
        "rows": rows,
    }
    path = folder / f"{suite}.json"
    path.write_text(json.dumps(content, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def load(build=config.BUILD):
    """Every results file of one run."""
    return [json.loads(path.read_text(encoding="utf-8")) for path in sorted((build / "results").glob("*.json"))]


def rows(build=config.BUILD):
    return [row for suite in load(build) for row in suite["rows"]]
