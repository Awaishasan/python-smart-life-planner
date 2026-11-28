"""Tests for services/feasibility_checker.py."""

import pytest

from services.feasibility_checker import FeasibilityChecker


@pytest.fixture
def checker():
    return FeasibilityChecker()


def test_within_budget(checker):
    assert checker.check(50000, 100000) == "Within Budget"


def test_exactly_within_budget(checker):
    assert checker.check(100000, 100000) == "Exactly Within Budget"


def test_over_budget(checker):
    assert checker.check(150000, 100000) == "Over Budget"


@pytest.mark.parametrize(
    "total,budget,expected,expected_remaining,expected_shortage",
    [
        (50000, 100000, "Within Budget", 50000, 0),
        (99999, 100000, "Within Budget", 1, 0),
        (100000, 100000, "Exactly Within Budget", 0, 0),
        (100001, 100000, "Over Budget", -1, 1),
        (150000, 100000, "Over Budget", -50000, 50000),
        (0, 100000, "Within Budget", 100000, 0),
        (0, 0, "Exactly Within Budget", 0, 0),
        (1, 0, "Over Budget", -1, 1),
    ],
)
def test_check_remaining_shortage_boundaries(
        checker, total, budget, expected, expected_remaining, expected_shortage):
    assert checker.check(total, budget) == expected
    assert checker.remaining(total, budget) == expected_remaining
    assert checker.shortage(total, budget) == expected_shortage


def test_remaining_is_budget_minus_total(checker):
    assert checker.remaining(54180, 100000) == 45820
    assert checker.remaining(54180, 50000) == -4180


def test_shortage_is_zero_when_within_budget(checker):
    assert checker.shortage(10000, 100000) == 0
    assert checker.shortage(100000, 100000) == 0


def test_shortage_is_excess_when_over_budget(checker):
    assert checker.shortage(120000, 100000) == 20000


def test_boundary_one_rupee_under_budget_is_within(checker):
    assert checker.check(99999, 100000) == "Within Budget"
    assert checker.remaining(99999, 100000) == 1
    assert checker.shortage(99999, 100000) == 0


def test_boundary_one_rupee_over_budget_is_over(checker):
    assert checker.check(100001, 100000) == "Over Budget"
    assert checker.remaining(100001, 100000) == -1
    assert checker.shortage(100001, 100000) == 1


def test_exact_verdict_strings_are_stable(checker):
    assert checker.check(1, 2) == "Within Budget"
    assert checker.check(2, 2) == "Exactly Within Budget"
    assert checker.check(3, 2) == "Over Budget"
