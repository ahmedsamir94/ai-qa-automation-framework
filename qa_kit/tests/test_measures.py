"""The two calculations people make decisions on: reviewer agreement and the breaking point."""

import pytest

from suites.ai_answers.agreement import disagreements, kappa
from suites.load.levels import breaking_point, percentile


def test_kappa_of_a_known_example():
    """50 answers: both say good 20 times, both say bad 15 times, and they differ 5 and 10 times."""
    first = ["good"] * 25 + ["bad"] * 25
    second = ["good"] * 20 + ["bad"] * 5 + ["good"] * 10 + ["bad"] * 15
    assert kappa(first, second) == pytest.approx(0.4)
    assert len(disagreements(first, second)) == 15


def test_kappa_at_its_limits():
    assert kappa(["good", "bad"], ["good", "bad"]) == 1
    assert kappa(["good", "good"], ["good", "good"]) == 1
    assert kappa(["good", "bad"], ["bad", "good"]) == -1
    with pytest.raises(ValueError, match="same answers"):
        kappa(["good"], [])


def level(users, p95, errors=0.0):
    return {"users": users, "p95": p95, "errors": errors}


def test_breaking_point_is_the_first_level_over_a_limit():
    assert breaking_point([level(1, 20), level(5, 510), level(10, 900)], 500)["users"] == 5
    assert breaking_point([level(1, 20), level(5, 30, errors=1.5)], 500)["users"] == 5
    assert breaking_point([level(1, 20), level(5, 500)], 500) is None


def test_percentile_of_a_hundred_values():
    values = list(range(1, 101))
    assert (percentile(values, 0.5), percentile(values, 0.95), percentile(values, 0.99)) == (51, 96, 100)
