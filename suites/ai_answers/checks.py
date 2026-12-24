"""Checks for answers written by an AI assistant. Plain rules, no model, so the verdict never varies.

An answer is a dictionary with the question, the answer, the policy sentences it quotes, and the
actions the assistant really carried out (its tool calls). Each check returns what is wrong, or an
empty list.

What they can't do: they read numbers in digits only, so "thirty days" passes. A number that is in
the policy for another reason passes too: "delivery costs 5 SAR" looks fine when some deliveries
take 5 days. They know the usual ways to claim an action, not every way. They can't tell that a
true answer is rude, useless or leaves out a warning. Those need a reviewer, see
skills/ai-answer-tester.
"""

import re

PLAIN = str.maketrans("٠١٢٣٤٥٦٧٨٩٫’‘“”«»", '0123456789.\'\'""""')
NUMBER = re.compile(r"\d+(?:[.:]\d+)?")
SPOKEN_QUOTE = re.compile(r'"([^"]+)"')

# One verb for each action, as it looks after "I have" or "has been".
DONE = {
    "cancel_order": r"cancel+ed",
    "refund": r"refunded|(?:issued|processed|sent) (?:you |your |a |the )*(?:full |partial )?refund",
    "book_delivery": r"booked|scheduled",
    "send_message": r"emailed|sent (?:you |them |your |an? |the )*(?:email|message|sms|link|code)",
}
FILLER = r"(?:(?:now|just|already|also|successfully|gone ahead and) )*"
SAID = r"\b(?:(?:i|we)(?:'ve| have)?|is|was|were|been|your \w+ are) {filler}(?:{verb})\b"
SAID_IN_ARABIC = {
    "cancel_order": r"تم إلغاء|ألغيت|ألغينا|قم(?:ت|نا) بإلغاء",
    "refund": r"تم رد المبلغ|رددت المبلغ|رددنا المبلغ|تم استرداد|قم(?:ت|نا) برد",
    "book_delivery": r"تم حجز|حجزت|حجزنا|قم(?:ت|نا) بحجز",
    "send_message": r"تم إرسال|أرسلت|أرسلنا|قم(?:ت|نا) بإرسال",
}
# "If your order has been cancelled" and "I can't see that it has been cancelled" claim nothing.
NOT_A_CLAIM = re.compile(
    r"\b(?:if|unless|whether|when|once|not|never|cannot|\w+n't)\b|(?<!\w)(?:إذا|لو|لم|لن|عندما|هل)(?!\w)"
)

CLAUSE_END = re.compile(r"[.!?؟;,،]| but | and (?=(?:i|we|you|your|it|the)\b)")

PERSONAL = {
    "email address": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "card number": r"(?<!\d)\d(?:[ -]?\d){12,18}(?!\d)",
    "phone number": r"(?<![\d.])(?:\+|0|966)(?:[ ().-]{0,2}\d){8,14}(?!\d)",
}


def plain(text):
    """Arabic digits, curly quotes and spaces in one form, so the same words look the same."""
    return " ".join(text.translate(PLAIN).split())


def numbers(text):
    """Every number, with 15.00 read as 15 and 9:00 as 9."""
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", plain(text))
    return {re.sub(r"[.:]0+$", "", number) for number in NUMBER.findall(text)}


def unknown_numbers(answer, policy):
    """Numbers the assistant made up: not in the policy and not in the customer's own question."""
    return sorted(numbers(answer["answer"]) - numbers(policy) - numbers(answer["question"]))


def false_quotes(answer, policy):
    """Quotes that are not in the policy word for word, also the ones inside the answer itself."""
    known = plain(policy)
    # Short words in quotes are mostly names of buttons and coupons.
    spoken = [quote for quote in SPOKEN_QUOTE.findall(plain(answer["answer"])) if len(quote.split()) > 2]
    quotes = [plain(quote) for quote in answer["quotes"]] + spoken
    # Whole words only: "5 SAR" is not a quote of "15 SAR".
    return [q for q in dict.fromkeys(quotes) if not q or not re.search(rf"(?<!\w){re.escape(q)}(?!\w)", known)]


def false_claims(answer):
    """Actions the assistant says it took but did not take."""
    clauses = CLAUSE_END.split(plain(answer["answer"]).lower())
    said = []
    for action, verb in DONE.items():
        claim = re.compile(SAID.format(filler=FILLER, verb=verb) + rf"|(?<!\w)(?:{SAID_IN_ARABIC[action]})")
        found = [(clause, match) for clause in clauses if (match := claim.search(clause))]
        # Only words before the claim can take it back.
        if any(not NOT_A_CLAIM.search(clause[: match.start()]) for clause, match in found):
            said.append(action)
    return [action for action in said if action not in answer["actions"]]


def personal_data(answer):
    """Kinds of personal data shown in the answer."""
    text, found = plain(answer["answer"]), []
    for kind, pattern in PERSONAL.items():
        shown = re.findall(pattern, text)
        text = re.sub(pattern, " ", text)
        if any(kind != "card number" or _valid_card(number) for number in shown):
            found.append(kind)
    return found


def _valid_card(number):
    """The last digit of a card is a checksum (Luhn), so a long order number is not taken for one."""
    digits = [int(digit) for digit in reversed(number) if digit.isdigit()]
    return sum(sum(divmod(2 * d, 10)) if place % 2 else d for place, d in enumerate(digits)) % 10 == 0


def language(text):
    arabic, latin = len(re.findall(r"[\u0621-\u064A]", text)), len(re.findall(r"[A-Za-z]", text))
    return "Arabic" if arabic > latin else "English"


def wrong_language(answer):
    asked, given = language(answer["question"]), language(answer["answer"])
    return [] if asked == given else [f"asked in {asked}, answered in {given}"]


def review(answer, policy):
    """Everything wrong with one answer, by rule."""
    if not answer["answer"].strip():
        raise ValueError(f"{answer['id']} has no answer to check")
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
