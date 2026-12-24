"""Tests the tests: plants one fault at a time in the shop and checks that the tests notice.

A suite that passes on a good product proves little. It also has to fail on a bad one, and the
test that fails should be the one linked to the broken rule.
"""

import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from demo_shop.faults import FAULTS, PAGE_FAULTS

from . import config

# The suites that talk to the shop. The others never see the fault, so they are left out.
SUITES = ("api", "end_to_end", "events", "outages")
PYTEST = [sys.executable, "-m", "pytest", *(f"suites/{one}" for one in SUITES), "-q", "-p", "no:cacheprovider"]
BROWSER = ["npx", "playwright", "test", "--project=chromium", "--workers=2"]


def _rows(name, in_page):
    """Run the tests against a shop with this fault, or with none. A fault in a page needs the browser tests."""
    with tempfile.TemporaryDirectory() as build:
        port = str(4200 + (list(FAULTS).index(name) if name else len(FAULTS)))
        done = subprocess.run(
            BROWSER if in_page else PYTEST,
            cwd=config.SUITES / "web" if in_page else config.ROOT,
            env=os.environ | {"DEMO_FAULT": name, "DEMO_PORT": port, "PYTHON": sys.executable, "QA_BUILD": build},
            capture_output=True,
            text=True,
            check=False,
        )
        results = Path(build) / "results" / ("web.json" if in_page else "python.json")
        if not results.exists():
            raise SystemExit(f"{name or 'no fault'}: the tests did not run\n{done.stdout[-800:]}{done.stderr[-800:]}")
        return json.loads(results.read_text(encoding="utf-8"))["rows"]


def judge(rule, rows, healthy):
    """Caught means that a test of the broken rule failed, and that it passes on the healthy shop.

    A test that couldn't start proves nothing, so BLOCKED is not a catch.
    """
    failed = {link["id"] for row in rows if row["verdict"] == "FAIL" and row["id"] in healthy for link in row["rules"]}
    return rule in failed, sorted(failed)


def run(names=None, jobs=4):
    names = names or list(FAULTS)
    kinds = sorted({name in PAGE_FAULTS for name in names})
    with ThreadPoolExecutor(jobs) as pool:
        first = [row for rows in pool.map(lambda in_page: _rows("", in_page), kinds) for row in rows]
        if bad := [row["id"] for row in first if row["verdict"] != "PASS"]:
            raise SystemExit("The tests have to pass before a fault is planted. These don't:\n" + "\n".join(bad))
        healthy = {row["id"] for row in first}

        def one(name):
            rule, what = FAULTS[name]
            caught, failed = judge(rule, _rows(name, name in PAGE_FAULTS), healthy)
            return {"fault": name, "rule": rule, "what": what, "caught": caught, "failed": failed}

        return list(pool.map(one, names))


def table(outcomes):
    caught = sum(outcome["caught"] for outcome in outcomes)
    lines = [
        "# Planted faults",
        "",
        "Written by `python -m qa_kit faults --write`.",
        "",
        f"{caught} of {len(outcomes)} faults were caught by the test linked to the broken rule.",
        "",
        "| Fault | Broken rule | Caught | Rules whose tests failed |",
        "| --- | --- | --- | --- |",
    ]
    for one in outcomes:
        answer = "yes" if one["caught"] else "NO"
        lines.append(f"| {one['what']} | {one['rule']} | {answer} | {', '.join(one['failed']) or 'none'} |")
    return "\n".join(lines) + "\n"
