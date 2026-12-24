---
name: test-planner
description: Turn requirements into rules and linked tests until the plan gate passes. Use for a test plan, test cases, coverage or traceability of a feature, and again when a requirement changes.
---

# Test planner

You leave behind a rules file, tests that quote it, and a plan gate that passes. You don't decide that the plan is good enough. The gate checks that it is complete, `plan-reviewer` looks for what is missing, and a person locks it.

## 1. Collect the sources

List every source before you read any of them: requirement documents, tickets, designs, the screens a customer sees, the API description, the events the business reports on. As you work, note next to each source how many rules came from it. A source without rules is a gap, and it needs a reason. 99% coverage of half the requirements is still half.

If a document was converted from PDF, Word or a wiki, compare it with the original first. Count the pages, headings and tables on both sides. Tables are what a conversion loses most easily, and they often hold the rules.

## 2. Write the rules

A rule is one sentence that is either true or false for the product. Split every "and" that can fail on its own. Give the rule an ID that never changes and a priority: P1 for money, stock, access, personal data and anything that stops a customer from buying, P2 for the rest.

When a requirement can be read in two ways, ask the person who owns it and write down the answer with its date. Don't pick the reading that is easier to test.

## 3. Choose the tests

Go through this table for each rule. Write a test for every question that applies. For a P1 rule, write down why the others don't.

| Question | Think of |
| --- | --- |
| Does it work in normal use? | the way most customers do it |
| What happens at the limits? | the first and last allowed value, one step past each, empty, zero, text in a number box |
| What must never happen? | shipping before picking, cancelling after shipping |
| Who may do it? | every role, another customer, somebody who is not signed in |
| What if it happens twice, or at the same moment? | a repeated request, two customers and one item |
| What if something it needs is down? | payment, coupons, the event feed |
| Do all systems agree afterwards? | status, stock and order lines in every database |
| What does the customer see? | the message, the button and the total, in every language |
| Can everyone use it? | keyboard, screen reader, contrast, a small phone |
| What is stored or sent? | events, logs, personal data |
| Is it fast enough on a busy day? | the levels in `load-tester` |

A rule that is only tested in normal use is half covered. A check on the API doesn't prove what the customer sees, so a screen that shows the result needs a test of its own.

## 4. Link each test to its rule

Quote the rule word for word:

```python
@rule("STK-03", "Cancelling an order puts its stock back.")
def test_cancelled_order_gives_its_stock_back(data, ledger, check):
```

```js
test('a customer buys in Arabic', rule('UI-01', 'The shop works in English and Arabic ...'), ...)
```

The gate compares every quote with the rules file. When a rule changes, it lists the tests that still quote the old words, so nobody keeps testing last month's requirement.

Take the expected value from the rule, or work it out by hand. Never copy it from what the product does today, because then the test can only agree with the product.

## 5. Finish

Run `python -m qa_kit plan` and fix what it lists. Then ask `plan-reviewer`, who has not seen your work, to look for gaps. Report the number of rules, the number of tests, and every open question. A person locks the plan with `python -m qa_kit lock --reviewer "NAME"`. Never lock it yourself.
