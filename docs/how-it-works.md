# How a test cycle works

```mermaid
flowchart TD
    A[Requirements] --> B[Rules, each true or false]
    B --> C[Tests that quote their rule]
    C --> D{Plan gate}
    D -- gap found --> C
    D -- complete --> E[A person locks the plan]
    E --> F[Run: API, browser, end to end, outages, AI answers]
    F --> G[Compare with the databases]
    G --> H[Judge sets the verdict from the evidence]
    H --> I{Result gate}
    I -- no proof --> F
    I -- proved --> J[Report and defects]
    J -- fixed --> F
```

## The steps

| Step | Command | What it leaves behind |
| --- | --- | --- |
| Write the rules | none | `rules/shop-rules.md` |
| Check the plan | `python -m qa_kit plan` | a list of rules without a test and tests without a rule |
| Lock the plan | `python -m qa_kit lock --reviewer NAME` | `build/plan.json` with the reviewer, every test case and a fingerprint of the tests and the kit |
| Run the tests | `python -m pytest suites`, then `npx playwright test` in `suites/web` | one results file for each suite, in the same format |
| Check the results | `python -m qa_kit gate` | a list of results that can't be proved |
| Report | `python -m qa_kit report` | `build/report.html` and a short summary |
| Follow the defects | `python -m qa_kit defects` | `build/defects.json` with the history of each defect |

Once the plan is locked, `python -m qa_kit cycle` does the rest in that order. It never locks a plan itself. The judge in the diagram is the [result-judge](../skills/result-judge/SKILL.md) skill, used by a person or an agent between the run and the report. No script does that step.

## What the plan gate refuses

- fewer than 99% of the rules have a test, or any P1 rule has none
- a test that names no rule, or a rule that doesn't exist
- a test that quotes old words of a rule
- a test that runs without a link, or is in the code and never runs. The gate asks pytest and Playwright for their own lists

The old words matter when a requirement changes. Someone edits one sentence in the rules file, and the gate lists every test that still checks the old one.

## What the result gate refuses

- nobody locked the plan, or a rule, a test or the kit itself changed after that
- a planned case has no result, down to the browser and the parameter
- the suites tested different versions, or ran before the plan was locked
- a test passed without comparing anything, or its two values differ
- a result has no evidence, or the evidence was changed after the test
- a failure doesn't say how to repeat it
- a test was skipped or blocked

The gate is there for mistakes, shortcuts and forgotten runs. It can't stop somebody who sets out to forge a whole build folder.

While I built this repository, the gate refused a run in which every test had passed. Two search tests, one for "saffron" and one for "SAFFRON", had saved their evidence under names that differ only in upper and lower case. A Mac treats those as one file, so the second had overwritten the first. There is now a test for that.

## A test that fails only sometimes

There are no retries. A test that passes the second time is a finding, and one of them led to a real defect in the demo shop. The test for the limit of ten failed in one run and passed in the others. The product list was still refreshing while the quantity was typed, and it put the box back to 1. A customer with a slow connection would have paid for one cup and not three. That is now rule CRT-04, with a test that holds the search back on purpose, so it hits the problem every time.

The first fix copied the quantity into the new list, and a later run still failed once in Safari's engine: the number had gone into a box that was just being removed. The list now keeps its boxes and changes only what is different, and the test checks that it is still the same box.

## Testing the tests

`python -m qa_kit faults` starts the shop 34 times, each time with one fault in it, and runs the tests. The tests first have to pass on the healthy shop. After that, a fault counts as caught only when a test of the broken rule fails. A test that couldn't start doesn't count. [planted-faults.md](planted-faults.md) has the result.

The gates have their own tests in `qa_kit/tests`. They take good results, break one thing at a time, and check that the gate notices.

To compare two runs, copy `build` before the second one, because a new cycle replaces the results: `python -m qa_kit drift build-before build`.

## Where AI helps, and what it doesn't decide

The skills and agents write plans, run tests, trace defects and review each other's work. Three things stay out of their hands:

- Scripts count the coverage, compare the quotes and check the evidence.
- A person locks the plan and signs the report.
- Whoever ran a test doesn't judge it. The judge agent can read files and nothing else.
