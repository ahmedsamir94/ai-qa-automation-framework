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
from .__main__ import main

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
@rule("AI-01", "The check finds every number in digits that is not in the shop policy or the question.")
def test_finds_made_up_numbers(check, answer):
    judge(check, answer, "AI-01")


@every_answer
@rule("AI-02", "The check finds every quote that is not in the shop policy word for word.")
def test_finds_quotes_that_are_not_in_the_policy(check, answer):
    judge(check, answer, "AI-02")


@every_answer
@rule("AI-03", "The check finds actions the assistant says it took but did not take.")
def test_finds_actions_that_were_only_said(check, answer):
    judge(check, answer, "AI-03")


@every_answer
@rule("AI-04", "The check finds phone numbers, email addresses and card numbers in an answer.")
def test_finds_personal_data(check, answer):
    judge(check, answer, "AI-04")


@every_answer
@rule("AI-05", "The check finds answers in a different language from the question.")
def test_finds_an_answer_in_another_language(check, answer):
    judge(check, answer, "AI-05")


@pytest.mark.parametrize("repeated", SAMPLES["repeated"], ids=lambda repeated: repeated["id"])
@rule("AI-06", "The check finds numbers that change when the same question is asked again.")
def test_finds_numbers_that_change_between_answers(check, repeated):
    check.used(question=repeated["question"], times_asked=len(repeated["answers"]))
    check.keep(f"Compare the answers to: {repeated['question']}", sample=repeated)
    check("numbers that change", checks.changing_numbers(repeated["answers"]), repeated["expected"])


def run(monkeypatch, *arguments):
    monkeypatch.setattr("sys.argv", ["ai_answers", *map(str, arguments)])
    return main()


@rule("AI-06", "The check finds numbers that change when the same question is asked again.")
def test_the_command_checks_repeated_questions_too(check, monkeypatch, capsys, tmp_path):
    check("exit code for the samples", run(monkeypatch, HERE / "answers.json", "--save", tmp_path), 1)
    printed = capsys.readouterr().out
    check.keep("Run the command on the samples", printed=printed)
    check("the changed opening hours are listed", "changing-opening-hours  AI-06  21, 22" in printed, True)
    check("the verdicts are saved for a later comparison", (tmp_path / "results" / "ai-answers.json").exists(), True)


@pytest.mark.parametrize("content", ["[]", "{}", '{"single": [{"id": "a", "question": "b", "answer": ""}]}'])
@rule("AI-01", "The check finds every number in digits that is not in the shop policy or the question.")
def test_the_command_refuses_a_file_without_answers(check, monkeypatch, capsys, tmp_path, content):
    file = tmp_path / "answers.json"
    file.write_text(content)
    code = run(monkeypatch, file)
    check.keep("Run the command on a file without answers", content=content, printed=capsys.readouterr().out)
    check("exit code", code, 2)
