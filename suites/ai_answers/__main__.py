"""Review the answers of a real assistant, in the format of answers.json.

python -m suites.ai_answers my-answers.json --policy my-policy.md --save runs/monday
"""

import argparse
import json
import sys
from pathlib import Path

from qa_kit import results, rules

from . import checks

HERE = Path(__file__).parent
SINGLE = ("AI-01", "AI-02", "AI-03", "AI-04", "AI-05")


def verdicts(sample, policy):
    """What is wrong with every answer, by answer and rule. An empty list means nothing."""
    for answer in sample.get("single", []):
        found = checks.review(answer, policy)
        yield from ((answer["id"], rule, found.get(rule, [])) for rule in SINGLE)
    for repeated in sample.get("repeated", []):
        yield repeated["id"], "AI-06", checks.changing_numbers(repeated["answers"])


def main():
    options = argparse.ArgumentParser(description="Review the answers of an AI assistant against a policy.")
    options.add_argument("answers", type=Path, help='JSON with "single" answers and "repeated" questions')
    options.add_argument("--policy", type=Path, default=HERE / "policy.md")
    options.add_argument("--save", type=Path, help="keep the verdicts in this folder, to compare two runs later")
    chosen = options.parse_args()

    sample = json.loads(chosen.answers.read_text(encoding="utf-8"))
    try:
        judged = list(verdicts(sample, chosen.policy.read_text(encoding="utf-8")))
    except (AttributeError, KeyError, ValueError) as problem:
        print(f"This file can't be checked: {problem!r}. See suites/ai_answers/answers.json for the format.")
        return 2
    if not judged:
        print("There are no answers in this file, so nothing was checked.")
        return 2
    for name, rule, problems in judged:
        if problems:
            print(f"{name}  {rule}  {', '.join(problems)}")
    if chosen.save:
        known = rules.read()
        rows = [
            {
                "id": f"{name} {rule}",
                "title": name,
                "rules": [{"id": rule, "quote": known[rule].text}],
                "verdict": "FAIL" if problems else "PASS",
                "problem": ", ".join(problems),
            }
            for name, rule, problems in judged
        ]
        results.save("ai-answers", rows, chosen.save)
    bad = {name for name, _, problems in judged if problems}
    print(f"{len(bad)} of {len({name for name, _, _ in judged})} answers have a problem")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
