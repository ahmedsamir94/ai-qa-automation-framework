"""Asks the test runners which tests they will really run.

Reading the code alone isn't enough: a runner may find a test in a place the reader doesn't look,
or skip one that is commented out. The plan gate compares both lists.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from . import config


def every_case():
    """The id of every test case, with its parameters or browser, as it appears in the results."""
    return sorted(_pytest_cases() + _browser_cases())


def base(case):
    """The test a case belongs to, without its parameters or browser."""
    if ".spec.js::" in case:
        return re.sub(r" \[[^\]]*\]$", "", case)  # a browser title may have brackets of its own
    return case.partition("[")[0]


def problems(plan, cases):
    """Tests that run but aren't linked, and tests in the code that never run."""
    linked = {link.test for link in plan.links}
    running = {base(case) for case in cases}
    found = [f"{test} runs but names no rule" for test in sorted(running - linked - set(plan.unlinked))]
    return found + [f"{test} is in the code but does not run" for test in sorted(linked - running)]


def _pytest_cases():
    command = [sys.executable, "-m", "pytest", "suites", "--collect-only", "-q", "-p", "no:cacheprovider"]
    done = subprocess.run(command, cwd=config.ROOT, capture_output=True, text=True, check=False)
    if done.returncode:
        raise SystemExit(f"pytest can't list its tests:\n{done.stdout[-1500:]}")
    return [line for line in done.stdout.splitlines() if "::" in line]


def _browser_cases():
    with tempfile.TemporaryDirectory() as folder:
        listed = Path(folder) / "cases.json"
        done = subprocess.run(
            ["npx", "playwright", "test", "--list"],
            cwd=config.SUITES / "web",
            env=os.environ | {"QA_LIST": str(listed)},
            capture_output=True,
            text=True,
            check=False,
        )
        if not listed.exists():
            raise SystemExit(
                f"Playwright can't list its tests. Did you run npm ci in suites/web?\n{done.stderr[-800:]}"
            )
        return json.loads(listed.read_text(encoding="utf-8"))
