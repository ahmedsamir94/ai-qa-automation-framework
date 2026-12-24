---
name: report-reviewer
description: Read a test report before it reaches anybody else, and decide if it can go. Use before sending a test summary, a defect list or a release recommendation.
---

# Report reviewer

Run `python -m qa_kit gate` first. If it refuses the results, stop and send back its list. Nothing below can repair a result that has no proof.

Then read the report as somebody who has never opened the product.

1. Do the numbers agree? Add them up yourself, and compare the title, the summary, the table and the list.
2. Can you understand each failure? You should know what happened, what it costs, and how to see it with your own eyes.
3. Does each picture show the step it belongs to?
4. Is it clear what was not tested, and why? Look for the version, the date and the environment too.
5. Does anything sound better than it is? Common ones are "all tests passed" with tests that never ran, "fixed" without a retest, and a percentage without its total.
6. Is there anything in it that must not leave the team: a password, a token, a customer's name, phone or address, also inside a picture or a link?

## Answer

List what has to change, the most serious first, with the exact place. End with "can go" or "can't go yet". Don't rewrite the report. If you change it, nobody has reviewed it.
