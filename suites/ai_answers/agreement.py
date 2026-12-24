"""How far two reviewers agree when they judge the same answers.

Two reviewers who both say "good" most of the time agree often by luck. Cohen's kappa takes the
luck out: 1 is full agreement, 0 is no better than chance. Below about 0.6 the written guide is
usually the problem, so fix the guide before trusting the verdicts.
"""

from collections import Counter


def kappa(first, second):
    if len(first) != len(second) or not first:
        raise ValueError("both reviewers have to judge the same answers")
    total = len(first)
    seen = sum(a == b for a, b in zip(first, second, strict=True)) / total
    one, two = Counter(first), Counter(second)
    by_chance = sum(one[verdict] * two[verdict] for verdict in one) / total**2
    return 1.0 if by_chance == 1 else (seen - by_chance) / (1 - by_chance)


def disagreements(first, second):
    """Where the two verdicts differ, so the reviewers can talk about those answers only."""
    return [number for number, pair in enumerate(zip(first, second, strict=True)) if pair[0] != pair[1]]
