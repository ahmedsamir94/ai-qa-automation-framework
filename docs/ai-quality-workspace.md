# The AI Quality Workspace

The AI Quality Workspace is my personal project: a multi-agent system on Claude Code that takes a user story to a signed test report. I have run 36 test cycles with 10,630 test executions through it.

The workspace itself isn't public. This page describes how it is designed, and the same ideas are in this repository as code you can run.

## Four roles

| Role | What it does | What it must not do |
| --- | --- | --- |
| Planner | turns requirements into rules and tests | run them, or approve its own plan |
| Driver | runs the tests and keeps the evidence | edit a test |
| Checkers | compare the results with the source of truth, several at a time | write to that source |
| Judge | sets every verdict again from the evidence | change anything |

The limits matter more than the prompts. An agent that can edit a test will sooner or later "fix" it so that it passes. The judge has no tool that can change anything. The driver and the checkers need a shell to do their work, so a prompt alone can't stop them, and the lock does it: it holds a fingerprint of every test file, and the result gate refuses a run with changed tests. You'll find the four in [`agents/`](../agents).

## The rules it follows

**A cycle starts only when 99% of the rules have a test.** A script counts, not an agent.

**Every result quotes its rule word for word, and a script checks the quote.** Language models are good at judging a requirement that sounds right and doesn't exist. A quote that has to match the source stops that early.

**No evidence, no verdict.** Each piece of evidence is stored with its fingerprint, so a later change shows.

**The database has the last word.** A screen can show the right status while the record behind it is wrong.

**A person approves the plan and signs the report.**

**The system is tested like any other product.** I plant faults in it and repeat its runs.

## What I measured

| Question | Answer |
| --- | --- |
| Does the coverage gate notice a hole in the plan? | I planted 46 faults, and it caught all 46 |
| Does the same run give the same verdicts? | 530 tests, run again 15 days later, gave 530 identical verdicts |
| What did tuning save? | run time went from 36 to 17 minutes and input tokens fell by 71%, on one measured pair of runs |

These numbers come from the workspace in real use. The numbers in the README come from the demo shop in this repository.

## Where to find each idea here

| Idea | Code |
| --- | --- |
| Coverage gate and locked plan | [`qa_kit/plan.py`](../qa_kit/plan.py) |
| Quotes checked against the source | [`qa_kit/rules.py`](../qa_kit/rules.py), [`qa_kit/gate.py`](../qa_kit/gate.py) |
| Evidence with fingerprints | [`qa_kit/evidence.py`](../qa_kit/evidence.py) |
| Read-only look at the source of truth | [`suites/support/ledger.py`](../suites/support/ledger.py) |
| Planted faults | [`qa_kit/faults.py`](../qa_kit/faults.py), [`demo_shop/faults.py`](../demo_shop/faults.py) |
| Two runs compared | [`qa_kit/drift.py`](../qa_kit/drift.py) |
| Defects closed only by a retest | [`qa_kit/defects.py`](../qa_kit/defects.py) |
| Agreement between two reviewers | [`suites/ai_answers/agreement.py`](../suites/ai_answers/agreement.py) |
