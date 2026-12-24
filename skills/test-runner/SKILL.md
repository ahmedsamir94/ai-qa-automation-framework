---
name: test-runner
description: Run a test cycle from a locked plan to a report that can be handed over, without somebody watching. Use when asked to run the tests, a regression, a retest or a full cycle for a feature or a release.
---

# Test runner

The person gives you the scope once and gets a report. In between, come back to them only for something that can't be undone.

## Before you start

1. The plan is locked under a person's name. If it isn't, stop and say so.
2. You know which version is under test. Write it down now, because "it works" means nothing without it.
3. The environment answers, and you are allowed to change data in it.
4. The test data is new: `python -m suites.support.data --url URL`. A sold-out product or a used coupon makes a good product look broken.

## Run

Start with the API and database checks. They take seconds and tell you whether the browser run is worth starting.

```
python -m pytest suites
cd suites/web && npx playwright test
```

Or run the whole cycle in one go with `python -m qa_kit cycle`. It stops when the plan isn't locked, or when a rule or a test changed since. Don't lock it yourself to get past that.

For anything a script can't judge, follow `manual-tester`. Leave the environment as you found it: services back on, settings restored.

## When a test can't run

"Blocked" is a result you have to earn. Before you use it:

1. Try another way in: a different account, a new order, the API in place of the screen.
2. Read the rule again. The product may be right and the test wrong.
3. Name the cause so somebody can act on it. "It timed out" is a symptom. "The test account has no access to the warehouse system, checked with two accounts" is a cause.

A feature that isn't built yet is not blocked and not a defect. Take it out of the scope and say so in the report.

## When a test fails

Run it once more with new data. If it fails again, hand it to `defect-tracer`. If it passes, keep both results and find out what was different. Don't add a retry: a test that passes the second time is telling you something about the test or the product.

## Finish

1. `result-judge` sets each verdict again from the evidence, without reading yours first.
2. `python -m qa_kit gate` has to pass.
3. `python -m qa_kit report` and `python -m qa_kit defects` write the hand-over.
4. `report-reviewer` reads it before anybody else does.

Then tell the person in a few sentences what was tested and on which version, what failed and what it means for customers, and what was not tested.
