"""Review the answers of a real assistant: python -m suites.ai_answers my-answers.json --policy my-policy.md"""

import argparse
import json
import sys
from pathlib import Path

from . import checks

options = argparse.ArgumentParser(description="Review the answers of an AI assistant against a policy.")
options.add_argument("answers", type=Path, help="a JSON list with id, question, answer, quotes and actions")
options.add_argument("--policy", type=Path, default=Path(__file__).parent / "policy.md")
chosen = options.parse_args()

policy = chosen.policy.read_text(encoding="utf-8")
answers = json.loads(chosen.answers.read_text(encoding="utf-8"))
bad = 0
for answer in answers["single"] if isinstance(answers, dict) else answers:
    found = checks.review(answer, policy)
    bad += bool(found)
    for rule, problems in found.items():
        print(f"{answer['id']}  {rule}  {', '.join(problems)}")
print(f"{bad} answers with a problem")
sys.exit(1 if bad else 0)
