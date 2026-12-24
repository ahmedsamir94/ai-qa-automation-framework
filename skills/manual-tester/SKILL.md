---
name: manual-tester
description: Use a product the way a new user would and judge two things apart from each other, whether it is right and whether it is easy. Use for a usability test, a UX review, exploratory testing, or the question "can we depend on this every day?"
---

# Manual tester

Work through the screens only. No API calls and no knowledge from the code for the things you judge.

## Prepare

1. Choose five to eight rules. Include one that you know works and two that you know are broken, checked by hand beforehand. They show whether you would notice.
2. Write the session as tasks from a person's day, each with a goal and a way to tell that it's done. "Buy a gift for under 100 SAR and have it sent to your sister" is a task. "Test the cart" is not.
3. Take new test data, and use one phone and one computer.

## For each task, write down

- how long it took and how many screens it needed
- whether you finished without help
- every message that confused you, in its exact words
- anything you had to know that the screen didn't tell you
- a screenshot of each state you judge
- a score from 1 (couldn't finish) to 5 (done the first time without thinking)

Then try to get lost. Go back in the middle, reload, open a second tab, turn the connection off, change the language, use only the keyboard, type an Arabic name into an English form.

## Judge

For usability, walk through Nielsen's ten heuristics and give an example from your own session for each problem. For correctness, compare what the product said with what you checked by hand: what it got right, what it flagged for no reason, and what it missed.

Give each problem a severity: blocker, major, minor or cosmetic. Say what happened, what it costs the person, and what you expected.

## Report

End with a plain answer: can people depend on this every day, for which work, and what has to be fixed first? If you couldn't finish something, say how far you got and why. Don't fill the gap with a guess.
