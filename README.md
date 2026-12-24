# QA automation framework with AI skills

[![Tests](https://github.com/ahmedsamir94/ai-qa-automation-framework/actions/workflows/tests.yml/badge.svg)](https://github.com/ahmedsamir94/ai-qa-automation-framework/actions/workflows/tests.yml)

This repository shows how I test. The rules come first, every test is linked to a rule, every result has evidence, and the tests themselves are tested with planted faults. It covers API, browser, end-to-end, outage, analytics, load and AI-answer testing, and it includes the tester and reviewer skills I use with Claude Code.

Everything runs against a small online shop that is part of the repository, so you can try all of it on your own computer. The shop is invented. It has a customer app in English and Arabic, a seller page, a warehouse page and four separate databases that have to agree with each other.

![The demo shop in Arabic, with two products and a coupon in the cart](docs/images/shop-arabic.png)

This is the report after I planted a fault in the shop. The coupon discount is rounded the wrong way, and customers pay 0.01 SAR too much:

![Test report with 3 of 339 tests failed, and the first failure open](docs/images/report.png)

## What a run shows

| | |
| --- | --- |
| 40 rules | each one has at least one test that quotes it word for word |
| 339 tests | 261 in Python and 78 in Chrome, Firefox, Safari and a phone screen. 158 test the shop, and 181 test the AI answer checks against sample answers with known mistakes |
| 34 planted faults | each one is caught by a test of the rule it breaks |
| 2 gates | one before the run, for the plan, and one before the report, for the results |

## Run it

You need Python 3.11 or newer and Node.js 22 or newer.

```bash
git clone https://github.com/ahmedsamir94/ai-qa-automation-framework.git
cd ai-qa-automation-framework
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
(cd suites/web && npm ci && npx playwright install)
python -m qa_kit lock --reviewer "Your name"
python -m qa_kit cycle
```

Then open `build/report.html`. The other commands:

| Command | What it does |
| --- | --- |
| `python -m demo_shop` | starts the shop at http://127.0.0.1:8080, with `/seller` and `/warehouse` |
| `python -m demo_shop --fault oversell` | starts the shop with a fault in it. All 34 are listed in `demo_shop/faults.py` |
| `python -m qa_kit plan` | checks that every rule has a test and every test has a rule |
| `python -m qa_kit lock --reviewer NAME` | freezes the rules, the tests and the list of cases after a person has read them |
| `python -m qa_kit faults` | plants every fault, one at a time, and checks that the tests notice |
| `python -m qa_kit drift RUN_1 RUN_2` | compares the verdicts of two runs |
| `python -m suites.support.data` | makes new test data in a running shop and checks that it's usable |
| `python -m suites.load.levels` | loads a running shop at five levels and looks for the breaking point |
| `python -m suites.ai_answers FILE` | checks saved answers of an AI assistant against a policy |

## The tests

| Suite | What it checks | Tools |
| --- | --- | --- |
| [`suites/api`](suites/api) | catalogue, cart, coupons, checkout, stock and access, with two customers racing for the last item | pytest, requests |
| [`suites/end_to_end`](suites/end_to_end) | one order from the customer to delivery, compared in every database at every step | pytest, SQL |
| [`suites/outages`](suites/outages) | what the customer is left with when payment, coupons or events are down | pytest |
| [`suites/events`](suites/events) | purchase events are complete, sent once and free of personal data | pytest |
| [`suites/web`](suites/web) | buying, staff pages, Arabic from right to left, accessibility, keyboard only | Playwright, axe |
| [`suites/ai_answers`](suites/ai_answers) | made-up numbers, false quotes, claimed actions, leaks, wrong language, answers that change | pytest |
| [`suites/load`](suites/load) | five levels of users, response times and the breaking point | Python, k6 |

## The skills

The skills are written instructions that Claude Code follows. Testers make and run things, reviewers check them, and nobody reviews their own work.

| Testers | Reviewers |
| --- | --- |
| [test-planner](skills/test-planner/SKILL.md) turns requirements into rules and tests | [plan-reviewer](skills/plan-reviewer/SKILL.md) looks for what the plan is missing |
| [test-runner](skills/test-runner/SKILL.md) takes a locked plan to a report | [result-judge](skills/result-judge/SKILL.md) sets each verdict again from the evidence |
| [manual-tester](skills/manual-tester/SKILL.md) uses the product like a new customer | [report-reviewer](skills/report-reviewer/SKILL.md) decides if a report can be sent |
| [defect-tracer](skills/defect-tracer/SKILL.md) finds the system that owns a defect | [test-code-reviewer](skills/test-code-reviewer/SKILL.md) finds tests that can't fail or fail at random |
| [fault-planter](skills/fault-planter/SKILL.md) tests the tests | |
| [ai-answer-tester](skills/ai-answer-tester/SKILL.md) tests chatbots and RAG systems | |
| [load-tester](skills/load-tester/SKILL.md) finds what gives first | |

There are also four [agents](agents): a planner, a driver, a checker and a judge that can only read. To use them all in Claude Code:

```
/plugin marketplace add ahmedsamir94/ai-qa-automation-framework
/plugin install qa-skills@ai-qa-automation-framework
```

## Documents

| Document | What it answers |
| --- | --- |
| [How a test cycle works](docs/how-it-works.md) | What happens in which order, and what do the two gates refuse? |
| [The rules](rules/shop-rules.md) | What must be true in the shop? |
| [Rules and their tests](docs/traceability.md) | Which tests prove which rule? |
| [Planted faults](docs/planted-faults.md) | Which faults were planted, and which tests noticed? |
| [The AI Quality Workspace](docs/ai-quality-workspace.md) | How does my multi-agent test system work, and what did I measure? |
| [Where each part comes from](docs/background.md) | Which work is behind it? |

## Project layout

| Path | What is in it |
| --- | --- |
| `rules/` | the business rules, the only place where they are written |
| `demo_shop/` | the shop and its planted faults, in Python without any packages |
| `qa_kit/` | the shared kit: plan gate, result format, evidence, result gate, report, defects |
| `suites/` | the tests, with their page objects, test data and database checks |
| `skills/`, `agents/` | the instructions for Claude Code |

## What is not here

- Code or data from my jobs. The code was written for this repository, and [the background page](docs/background.md) says which work each part comes from.
- Mobile app tests. The shop has no app, only a page that also runs on a phone screen.
- Calls to a language model. The AI checks read saved answers, so you don't need a key to run them. They are plain rules with [known limits](suites/ai_answers/checks.py), not a replacement for a person who reads the answers.

## About me

I'm Ahmed Samir Moharam, a QA lead with more than nine years in software testing, most recently in e-commerce, payments and food delivery in Riyadh. You can reach me on [LinkedIn](https://www.linkedin.com/in/ahmedmoharam94).

You're welcome to read this, run it and learn from it. Please ask me before you use it in a product.
