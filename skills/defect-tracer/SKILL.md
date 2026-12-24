---
name: defect-tracer
description: Trace a failure across systems to the one that caused it, and write a defect a developer can repeat. Use when a test fails, when two systems disagree about the same order, or when a fix has to be retested.
---

# Defect tracer

## 1. Make sure it's a defect

Read the rule again before you open anything else. Then repeat the failure with new data on a version you can name. If you can't repeat it, keep what you have and say so.

## 2. Follow one value

Pick one value that is wrong, such as the status of an order. Write down what every system says about it, starting at the source and moving toward the screen:

| System | Received | Stored | Sent on |
| --- | --- | --- | --- |
| Order management | paid | placed | placed |
| Warehouse | placed | picked | nothing |
| Customer's screen | placed | placed | |

The system that received the right thing and passed on the wrong one owns the defect. Here the warehouse picked the order and told nobody. The customer's screen only repeats what it was given, and changing it would hide the problem.

Read databases with an account that can't write.

## 3. Look for relatives

Ask where else the same cause would show: another status, a cancelled order, another role, another language. Five tickets with one cause are one defect.

## 4. Write it

- a title that says what goes wrong for the customer or the business
- the rule, in its own words
- the version, the environment and the test data
- the steps, complete enough to copy
- expected and actual, side by side
- the evidence, and the table from step 2
- the severity, with the reason

Write "cause" only for what you have proved. Everything else is "suspected".

Leave the broken order or account as it is until the developer has seen it.

## 5. Close it

Only a passing retest closes a defect, on a version you name, with new data. Test the neighbours of the fix as well. For automated tests `python -m qa_kit defects` keeps the history: it opens a defect on a failure, closes it on a passing retest, and opens it again if it comes back.
