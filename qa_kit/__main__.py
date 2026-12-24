"""The commands of the kit. Run `python -m qa_kit --help` to see them."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

from demo_shop.faults import FAULTS

from . import config, defects, drift, faults, gate, listing, plan, report

DOCS = config.ROOT / "docs"


def show(name, problems):
    print(f"{name}: {'PASS' if not problems else 'FAIL'}")
    for problem in problems:
        print(f"  - {problem}")
    return 1 if problems else 0


def do_plan(options):
    current = plan.read()
    p1 = [rule.id for rule in current.rules.values() if rule.priority == "P1"]
    print(f"Rules with a test     {len(current.tested)} of {len(current.rules)} ({current.coverage:.1f}%)")
    print(f"P1 rules with a test  {len(current.tested & set(p1))} of {len(p1)}")
    print(f"Tests                 {len({link.test for link in current.links}) + len(current.unlinked)}")
    if options.write:
        (DOCS / "traceability.md").write_text(plan.traceability(current), encoding="utf-8")
    current.problems += listing.problems(current, listing.every_case())
    return show("Plan gate", current.problems)


def do_lock(options):
    current, cases = plan.read(), listing.every_case()
    current.problems += listing.problems(current, cases)
    if current.problems:
        return show("Plan gate", current.problems)
    kept = plan.lock(current, options.reviewer, cases)
    print(f"Plan locked by {kept['reviewer']}: {kept['rules']} rules, {kept['tests']} tests, {len(cases)} cases")
    return 0


def do_gate(options):
    return show("Result gate", gate.problems(plan.read()))


def do_report(options):
    current = plan.read()
    path = config.BUILD / "report.html"
    path.write_text(report.page(current.rules, plan.locked()), encoding="utf-8")
    text = report.summary(current.rules)
    (config.BUILD / "summary.md").write_text(text, encoding="utf-8")
    print(f"{text}\nReport: {path}")
    return 0


def do_defects(options):
    found = defects.update(plan.read().rules)
    for defect in found:
        print(f"{defect['id']}  {defect['status']:6}  {defect['severity']:6}  {defect['title']}")
        print(f"         expected {defect['expected']}\n         actual   {defect['actual']}")
        print(f"         {defect['history'][-1]}")
    print(f"{sum(defect['status'] == 'open' for defect in found)} open, {len(found)} in total")
    return 0


def do_drift(options):
    same, changed = drift.compare(drift.load(options.first), drift.load(options.second))
    print(f"{same} of {same + len(changed)} verdicts are the same")
    return show("Drift check", [f"{test}: {before}, then {after}" for test, before, after in changed])


def do_faults(options):
    if unknown := set(options.names) - set(FAULTS):
        print(f"No such fault: {', '.join(sorted(unknown))}. They are listed in demo_shop/faults.py")
        return 2
    outcomes = faults.run(options.names, options.jobs)
    config.BUILD.mkdir(parents=True, exist_ok=True)
    for folder in [config.BUILD, *([DOCS] if options.write else [])]:
        (folder / "planted-faults.md").write_text(faults.table(outcomes), encoding="utf-8")
    for one in outcomes:
        print(f"{'caught' if one['caught'] else 'MISSED'}  {one['rule']}  {one['what']}")
    missed = [f"{one['rule']}: {one['what']}" for one in outcomes if not one["caught"]]
    print(f"{len(outcomes) - len(missed)} of {len(outcomes)} planted faults caught")
    return show("Fault check", missed)


def do_cycle(options):
    """The whole cycle for a plan that a person has locked. It stops at the first gate that fails."""
    if do_plan(argparse.Namespace(write=False)):
        return 1
    if show("Plan lock", plan.lock_problems(plan.read(), plan.locked())):
        print("Review the plan, then run: python -m qa_kit lock --reviewer NAME")
        return 1
    for old in ("results", "evidence"):
        shutil.rmtree(config.BUILD / old, ignore_errors=True)
    # A failed test does not stop the cycle: the gate and the report still have to describe it.
    env = os.environ | {"PYTHON": sys.executable}
    python = subprocess.run([sys.executable, "-m", "pytest", "suites", "-q"], cwd=config.ROOT, check=False)
    web = subprocess.run(["npx", "playwright", "test"], cwd=config.SUITES / "web", env=env, check=False)
    refused = do_gate(options)
    do_report(options)
    do_defects(options)
    return 1 if refused or python.returncode or web.returncode else 0


def main():
    parser = argparse.ArgumentParser(prog="python -m qa_kit", description="Gates, results and reports for every suite.")
    commands = parser.add_subparsers(required=True, metavar="command")

    def command(name, action, text):
        added = commands.add_parser(name, help=text, description=text)
        added.set_defaults(action=action)
        return added

    command("cycle", do_cycle, "run a locked plan: all tests, result gate, report, defects")
    added = command("plan", do_plan, "check that every rule has a test and every test has a rule")
    added.add_argument("--write", action="store_true", help="also write docs/traceability.md")
    command("lock", do_lock, "freeze the plan after a person reviewed it").add_argument("--reviewer", required=True)
    command("gate", do_gate, "check that every result can be proved")
    command("report", do_report, "write the report and the summary")
    command("defects", do_defects, "open, close and reopen defects from the last run")
    added = command("drift", do_drift, "compare the verdicts of two runs")
    added.add_argument("first", type=Path, help="the build folder of the first run")
    added.add_argument("second", type=Path, help="the build folder of the second run")
    added = command("faults", do_faults, "plant faults one by one and check that the tests notice")
    added.add_argument("names", nargs="*", help="only these faults")
    added.add_argument("--jobs", type=int, default=4, help="how many to run at the same time")
    added.add_argument("--write", action="store_true", help="also write docs/planted-faults.md")
    options = parser.parse_args()
    sys.exit(options.action(options))


if __name__ == "__main__":
    main()
