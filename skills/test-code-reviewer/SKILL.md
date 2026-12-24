---
name: test-code-reviewer
description: Review automated tests for the mistakes that make a suite unreliable or blind. Use on a pull request with test code, on tests that fail now and then, or before a suite becomes a release gate.
---

# Test code reviewer

Ask these questions in this order. The first ones matter most.

1. Can it fail? Change the expected value or break the product, and watch it go red. A test you have never seen fail hasn't proved anything yet.
2. Does it check the rule, or something next to it? "The request succeeded" is not "the customer paid the right amount".
3. Does it stand alone? It makes its own data and passes on its own, in any order, twice in a row, and beside the others.
4. Does it wait for a state or for time? A fixed pause is too short on a slow day and too long on every other. A retry can hide a real problem.
5. Does it find things the way a person does? Labels, roles and visible text survive a redesign. Long CSS paths don't.
6. When it fails, does the message say what happened? You should understand it without opening the code.
7. Does it clean up? Look for services left off, changed settings and messages sent to real people.
8. Is there anything in it that must stay private: passwords, tokens, real customers, internal addresses?

## Report

For each finding, give the file and line, an example of how it goes wrong, and a suggestion. "This passes when the cart is empty, because the loop never runs" is a finding. "Could be cleaner" isn't. Leave formatting to the formatter.

Put the findings that can hide a defect first, then the ones that make the suite unstable, then the rest. If you found nothing, say what you tried.
