---
name: fault-planter
description: Test the tests by planting one fault at a time and checking that the right test fails. Use when asked whether a test suite can be trusted, after writing new tests, or when a defect got past the tests.
---

# Fault planter

A green run has two possible reasons: the product is good, or the tests don't look. Planting faults tells you which.

## Choose the faults

Plant at least one fault for each rule, and make it a mistake that could get through a code review:

- a rounding that loses the last cent
- a limit that is off by one
- a check that is missing for one role
- one system that isn't told about a change
- an error path that forgets to undo what it started
- a second identical request that is treated as new

Put each one behind a switch that is off by default, in a copy you own. Never plant a fault in an environment other people use.

## Plant them one by one

Run the tests against each fault. A fault counts as caught only when a test linked to the broken rule fails. If a different test fails, somebody will spend an hour looking in the wrong place, so write that down as missed.

In this repository the faults are in `demo_shop/faults.py`, and one command does the round: `python -m qa_kit faults`.

## When a fault is missed

Read the test before you change it. Usually it's one of these:

- it checks that a request succeeded, and never looks at the value
- its data can't reach the fault, for example a discount that has nothing to round
- it reads the expected value from the product
- it checks one system, and the fault is in the next one

Fix the test. Run it without the fault, where it has to pass, and with the fault, where it has to fail.

## Report

A table of faults, the rule each one breaks, and caught or missed. Name the rules that have no planted fault. Take every fault out again and run the suite one last time.
