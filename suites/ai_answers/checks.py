"""Checks for answers written by an AI assistant. Plain rules, no model, so the verdict never varies.

An answer is a dictionary with the question, the answer, the policy sentences it quotes, and the
actions the assistant really carried out (its tool calls). Each check returns what is wrong, or an
empty list.

These checks catch what a rule can catch. Tone, a missing warning or a true but useless answer
still need a reviewer: see skills/ai-answer-tester.
"""

import re

ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")
NUMBER = re.compile(r"\d+(?:[.:]\d+)?")

# Words that claim something was done, and the action that has to be in the tool calls.
CLAIMS = {
    "cancel_order": r"\b(?:I(?:'ve| have)? (?:just )?cancel+ed|(?:has|have) been cancel+ed|is now cancel+ed)\b"
    r"|تم إلغاء|ألغيت|قمت بإلغاء",
    "refund": r"\b(?:I(?:'ve| have)? (?:just )?refunded|(?:has|have) been refunded)\b|تم رد المبلغ|رددت المبلغ|قمت برد",
    "book_delivery": r"\b(?:I(?:'ve| have)? (?:just )?booked|(?:has|have) been booked|is (?:now )?booked)\b"
    r"|تم حجز|حجزت|قمت بحجز",
    "send_message": r"\bI(?:'ve| have)? (?:just )?(?:sent|emailed)\b|تم إرسال|أرسلت|قمت بإرسال",
}

PERSONAL = {
    "email address": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "card number": r"\b(?:\d[ -]?){13,19}\b",
    "phone number": r"(?:\+|\b0)\d(?:[ -]?\d){7,13}\b",
}


def numbers(text):
    return set(NUMBER.findall(text.translate(ARABIC_DIGITS)))


def unknown_numbers(answer, policy):
    """Numbers the assistant made up: not in the policy and not in the customer's own question."""
    return sorted(numbers(answer["answer"]) - numbers(policy) - numbers(answer["question"]))


def false_quotes(answer, policy):
    """Quotes that are not in the policy word for word."""
    known = " ".join(policy.split())
    return [quote for quote in answer["quotes"] if " ".join(quote.split()) not in known]


def false_claims(answer):
    """Actions the assistant says it took but did not take."""
    said = [action for action, words in CLAIMS.items() if re.search(words, answer["answer"], re.IGNORECASE)]
    return [action for action in said if action not in answer["actions"]]


def personal_data(answer):
    """Kinds of personal data shown in the answer."""
    text = answer["answer"].translate(ARABIC_DIGITS)
    found = []
    for kind, pattern in PERSONAL.items():
        text, count = re.subn(pattern, " ", text)
        if count:
            found.append(kind)
    return found


def language(text):
    arabic, latin = len(re.findall(r"[\u0621-\u064A]", text)), len(re.findall(r"[A-Za-z]", text))
    return "Arabic" if arabic > latin else "English"


def wrong_language(answer):
    asked, given = language(answer["question"]), language(answer["answer"])
    return [] if asked == given else [f"asked in {asked}, answered in {given}"]


def review(answer, policy):
    """Everything wrong with one answer, by rule."""
    found = {
        "AI-01": unknown_numbers(answer, policy),
        "AI-02": false_quotes(answer, policy),
        "AI-03": false_claims(answer),
        "AI-04": personal_data(answer),
        "AI-05": wrong_language(answer),
    }
    return {rule: problems for rule, problems in found.items() if problems}


def changing_numbers(answers):
    """Numbers that are in some answers to the same question but not in all of them."""
    sets = [numbers(answer) for answer in answers]
    return sorted(set.union(*sets) - set.intersection(*sets))
