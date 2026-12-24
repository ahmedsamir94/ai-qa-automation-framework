"""The plan gate: may this test cycle start?

It reads the rules and the test code, and answers four questions before anything runs:
which rules have no test, which tests have no rule, which tests quote old words, and whether a
person has reviewed exactly this plan. Nothing here is an opinion, so the answer is always the same.
"""

import ast
import hashlib
import json
import re
from dataclasses import astuple, dataclass, field
from datetime import UTC, datetime

from . import config, rules

KIT = [config.ROOT / name for name in ("qa_kit", "conftest.py", "pyproject.toml")]
KINDS = {".py", ".js", ".json", ".md", ".toml"}
SKIP = {"node_modules", "test-results", "playwright-report"}
TEXT = r"""(['"`])(.*?)\{}"""
JS_TEST = re.compile(
    rf"^\s*test\(\s*{TEXT.format(1)}\s*,"
    rf"(?:\s*rule\(\s*'(?P<rule>[A-Z]+-\d+)'\s*,\s*(?:{TEXT.format(4)}|(?P<name>\w+))\s*,?\s*\))?",
    re.MULTILINE | re.DOTALL,
)
JS_COMMENT = re.compile(r"^\s*/\*.*?\*/", re.MULTILINE | re.DOTALL)
JS_CONSTANT = re.compile(rf"^const (\w+) =\s*{TEXT.format(2)};", re.MULTILINE | re.DOTALL)


@dataclass(frozen=True)
class Link:
    test: str
    rule: str
    quote: str


@dataclass
class Plan:
    rules: dict
    links: list
    unlinked: list  # tests that name no rule
    source: str = ""  # fingerprint of the test code
    problems: list = field(default_factory=list)

    @property
    def tested(self):
        return {link.rule for link in self.links} & set(self.rules)

    @property
    def coverage(self):
        return 100 * len(self.tested) / len(self.rules) if self.rules else 0.0

    @property
    def fingerprint(self):
        """Changes when a rule, a quote or any line of the test code changes."""
        content = [
            self.source,
            [astuple(rule) for rule in self.rules.values()],
            sorted(astuple(link) for link in self.links),
        ]
        return hashlib.sha256(json.dumps(content, ensure_ascii=False).encode()).hexdigest()


def _python_tests(path, name):
    code = ast.parse(path.read_text(encoding="utf-8")).body
    # A long quote may be kept in a constant at the top of the file.
    constants = {
        node.targets[0].id: node.value.value
        for node in code
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and hasattr(node.targets[0], "id")
    }
    for node in code:
        if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
            continue
        marks = [m for m in node.decorator_list if isinstance(m, ast.Call) and getattr(m.func, "id", "") == "rule"]
        words = [[constants.get(getattr(a, "id", None), getattr(a, "value", None)) for a in m.args] for m in marks]
        test = f"{name}::{node.name}"
        yield test, [Link(test, *pair) for pair in words]


def _browser_tests(path, name):
    code = JS_COMMENT.sub("", path.read_text(encoding="utf-8"))
    constants = {match[1]: match[3] for match in JS_CONSTANT.finditer(code)}
    for match in JS_TEST.finditer(code):
        test = f"{name}::{match[2]}"
        quote = constants.get(match["name"], "") if match["name"] else match[5]
        yield test, [Link(test, match["rule"], quote)] if match["rule"] else []


def read(rules_file=config.RULES, suites=config.SUITES, target=config.TARGET):
    links, unlinked = [], []
    for path in sorted([*suites.rglob("test_*.py"), *suites.rglob("*.spec.js")]):
        if "node_modules" in path.parts:
            continue
        reader = _python_tests if path.suffix == ".py" else _browser_tests
        for test, found in reader(path, path.relative_to(suites.parent).as_posix()):
            links.extend(found)
            if not found:
                unlinked.append(test)
    plan = Plan(rules.read(rules_file), links, unlinked, _source(suites, *KIT))
    plan.problems = _problems(plan, target)
    return plan


def _source(*places):
    """One fingerprint for every file that decides what the tests do and how they are judged."""
    content = hashlib.sha256()
    files = [(path, place.parent) for place in places for path in ([place] if place.is_file() else place.rglob("*"))]
    for path, top in sorted(files):
        inside = path.relative_to(top)
        if path.suffix in KINDS and not SKIP & set(inside.parts):
            content.update(inside.as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return content.hexdigest()


def _problems(plan, target):
    found = []
    missing = [rule for rule in plan.rules.values() if rule.id not in plan.tested]
    if plan.coverage < target:
        found.append(f"{plan.coverage:.1f}% of the rules have a test, the target is {target:g}%")
    # Under the target every gap is a problem. Over it, a P1 rule still has to have its test.
    found += [f"{r.id} has no test: {r.text}" for r in missing if plan.coverage < target or r.priority == "P1"]
    found += [f"{test} names no rule" for test in plan.unlinked]
    for link in plan.links:
        if link.rule not in plan.rules:
            found.append(f"{link.test} names {link.rule}, which is not in the rules file")
        elif not rules.same_words(link.quote, plan.rules[link.rule].text):
            found.append(f"{link.test} quotes old words of {link.rule}, read the rule and the test again")
    return found


def lock(plan, reviewer, cases, build=config.BUILD):
    """Freeze the plan, the test code and the list of cases under the name of the person who reviewed them."""
    if plan.problems:
        raise ValueError("a plan with open problems can't be locked")
    if not reviewer.strip():
        raise ValueError("a plan is locked by a person, so give the reviewer's name")
    kept = {
        "reviewer": reviewer.strip(),
        "locked_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "rules": len(plan.rules),
        "tests": len({link.test for link in plan.links}),
        "fingerprint": plan.fingerprint,
        "cases": cases,
    }
    build.mkdir(parents=True, exist_ok=True)
    (build / "plan.json").write_text(json.dumps(kept, indent=2), encoding="utf-8")
    return kept


def locked(build=config.BUILD):
    path = build / "plan.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def lock_problems(current, lock):
    """Why this plan is not the one a person reviewed."""
    if lock is None:
        return ["the plan was never locked by a reviewer"]
    if lock["fingerprint"] != current.fingerprint:
        return [f"the rules or the tests changed after {lock['reviewer']} locked the plan"]
    return []


def traceability(plan):
    """The rules and their tests as a Markdown table."""
    lines = [
        "# Rules and their tests",
        "",
        "Written by `python -m qa_kit plan --write`. The pipeline fails when this file is out of date.",
        "",
        "| Rule | Priority | What must be true | Tests |",
        "| --- | --- | --- | --- |",
    ]
    for rule in plan.rules.values():
        tests = sorted({link.test for link in plan.links if link.rule == rule.id})
        shown = "<br>".join(f"`{test.removeprefix('suites/')}`" for test in tests) or "none"
        lines.append(f"| {rule.id} | {rule.priority} | {rule.text} | {shown} |")
    return "\n".join(lines) + "\n"
