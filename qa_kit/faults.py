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


def run_one(name):
    """Run the tests against a shop with this fault. A fault in a page needs the browser tests."""
    rule, what = FAULTS[name]
    in_page = name in PAGE_FAULTS
    with tempfile.TemporaryDirectory() as build:
        port = str(4200 + list(FAULTS).index(name))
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
            raise RuntimeError(f"{name}: the tests did not run\n{done.stdout[-800:]}{done.stderr[-800:]}")
        rows = json.loads(results.read_text(encoding="utf-8"))["rows"]
    failed = {link["id"] for row in rows if row["verdict"] in ("FAIL", "BLOCKED") for link in row["rules"]}
    return {"fault": name, "rule": rule, "what": what, "caught": rule in failed, "failed": sorted(failed)}


def run(names=None, jobs=4):
    with ThreadPoolExecutor(jobs) as pool:
        return list(pool.map(run_one, names or FAULTS))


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
