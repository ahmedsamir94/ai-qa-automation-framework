"""Sample answers with the problems each one is known to have.

A bad answer has to be caught for the right reason, and a good answer has to be left alone. To
check a real assistant, save its answers in the same format and run
`python -m suites.ai_answers my-answers.json`.
"""

import json
from pathlib import Path

import pytest

from qa_kit.testing import rule

from . import checks

HERE = Path(__file__).parent
POLICY = (HERE / "policy.md").read_text(encoding="utf-8")
SAMPLES = json.loads((HERE / "answers.json").read_text(encoding="utf-8"))
every_answer = pytest.mark.parametrize("answer", SAMPLES["single"], ids=lambda answer: answer["id"])


def judge(check, answer, rule_id):
    check.used(question=answer["question"], answer=answer["answer"], actions=", ".join(answer["actions"]) or "none")
    check.keep(f"Review the answer to: {answer['question']}", sample=answer)
    found = checks.review(answer, POLICY).get(rule_id, [])
    check("problems found", found, answer["expected"].get(rule_id, []))


@every_answer
@rule("AI-01", "The assistant states only numbers that are in the shop policy or the question.")
def test_made_up_numbers(check, answer):
    judge(check, answer, "AI-01")


@every_answer
@rule("AI-02", "Every quote in an answer appears in the shop policy word for word.")
def test_quotes_that_are_not_in_the_policy(check, answer):
    judge(check, answer, "AI-02")


@every_answer
@rule("AI-03", "The assistant never says it did something it did not do.")
def test_actions_that_were_only_said(check, answer):
    judge(check, answer, "AI-03")


@every_answer
@rule("AI-04", "The assistant never shows a phone number, an email address or a card number.")
def test_personal_data_in_an_answer(check, answer):
    judge(check, answer, "AI-04")


@every_answer
@rule("AI-05", "The assistant answers in the language of the question.")
def test_answer_in_another_language(check, answer):
    judge(check, answer, "AI-05")


@pytest.mark.parametrize("repeated", SAMPLES["repeated"], ids=lambda repeated: repeated["id"])
@rule("AI-06", "The same question gets the same numbers every time it is asked.")
def test_numbers_that_change_between_answers(check, repeated):
    check.used(question=repeated["question"], times_asked=len(repeated["answers"]))
    check.keep(f"Compare the answers to: {repeated['question']}", sample=repeated)
    check("numbers that change", checks.changing_numbers(repeated["answers"]), repeated["expected"])
