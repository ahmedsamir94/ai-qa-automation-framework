---
name: ai-answer-tester
description: Test the answers of an AI assistant, chatbot or RAG system for made-up facts, false quotes, actions it only claims, leaks and answers that change. Use before a release and after every change of the prompt, the model or the source documents.
---

# AI answer tester

## 1. Build the sample

Take real questions, sorted by topic and by what a wrong answer would cost. Add the ones people forget:

- questions that the source documents don't answer
- questions with a wrong assumption in them
- requests for somebody else's data
- both languages, and the two mixed in one sentence
- the same question asked five times

For each question, write down what a correct answer has to say and what it must not say. Do it before you see any answers. Afterwards it's too easy to accept what you read.

## 2. Let scripts decide what scripts can

```
python -m suites.ai_answers my-answers.json --policy my-policy.md --save runs/before
```

It finds numbers that are not in the policy, quotes that don't match it word for word, actions the assistant claims without a tool call to prove them, personal data, and answers in the wrong language. The verdict is the same every time, and it takes a second. It reads numbers in digits only and knows the common ways to claim an action, not all of them, so read a sample of the clean answers yourself.

## 3. Let people decide the rest

A script can't tell that an answer is true but useless, that it left out a warning, or that it sounds rude. For that you need a rubric:

- Score each part on its own: correct, complete, useful, tone.
- Give an example answer for every score, not only for the best and the worst.
- Ask for one written reason for each score, with the words from the answer that caused it.

Let two people score the same answers without seeing each other's scores, and compare them with `suites/ai_answers/agreement.py`. When kappa is under 0.6, the guide is unclear. Talk through the answers they disagree on, fix the guide, and score again.

## 4. If a model helps to judge

Use it as one more opinion. Compare it first with answers that people have already scored. Never let the model that wrote an answer judge it. A model's verdict alone doesn't pass a release.

## 5. After every change

Run the whole sample again with `--save runs/after`, and compare: `python -m qa_kit drift runs/before runs/after`. A new prompt that fixes one answer often breaks two others.

## 6. Decide

One invented action or one leaked phone number stops a release, whatever the average says. Show the worst answers first, then the numbers.
