"""Tests for utils/validators.py."""

import pytest

from utils.validators import (
    MAX_DAYS,
    MAX_TRAVELLERS,
    parse_float_input,
    parse_int_input,
    validate_amount,
    validate_choice,
    validate_days,
    validate_email,
    validate_month,
    validate_nights,
    validate_non_empty_text,
    validate_positive_number,
    validate_travellers,
)


def test_max_constants():
    assert MAX_TRAVELLERS == 20
    assert MAX_DAYS == 30


# -- travellers -------------------------------------------------------------

@pytest.mark.parametrize("valid", [1, 5, 20, "1", "7", "20", 20.0])
def test_validate_travellers_valid(valid):
    assert validate_travellers(valid) == int(valid)


@pytest.mark.parametrize(
    "invalid", [0, -1, 21, 100, "abc", "", "2.5", 2.5, None])
def test_validate_travellers_invalid(invalid):
    with pytest.raises(ValueError):
        validate_travellers(invalid)


# -- days --------------------------------------------------------------------

@pytest.mark.parametrize("valid", [1, 15, 30, "1", "30"])
def test_validate_days_valid(valid):
    assert validate_days(valid) == int(valid)


@pytest.mark.parametrize("invalid", [0, -1, 31, 100, "x", "", 1.5])
def test_validate_days_invalid(invalid):
    with pytest.raises(ValueError):
        validate_days(invalid)


# -- nights ------------------------------------------------------------------

@pytest.mark.parametrize("nights,days", [(0, 1), (0, 3), (2, 3), (3, 3),
                                         (1, 30), (30, 30), ("0", 3)])
def test_validate_nights_valid(nights, days):
    assert validate_nights(nights, days) == int(nights)


@pytest.mark.parametrize("nights,days", [(-1, 3), (4, 3), (31, 30),
                                         (2, 1), ("x", 3), ("", 3)])
def test_validate_nights_invalid(nights, days):
    with pytest.raises(ValueError):
        validate_nights(nights, days)


# -- positive number / amount --------------------------------------------------

@pytest.mark.parametrize("valid", [0.01, 1, 100, 100000, "50", "2.5"])
def test_validate_positive_number_valid(valid):
    assert validate_positive_number(valid) == float(valid)


@pytest.mark.parametrize("invalid", [0, -1, -0.01, "0"])
def test_validate_positive_number_invalid(invalid):
    with pytest.raises(ValueError):
        validate_positive_number(invalid)


@pytest.mark.parametrize("valid", [0, 0.0, 1, 2500.5, "100"])
def test_validate_amount_valid(valid):
    # Zero is allowed for an amount; only negatives are rejected.
    assert validate_amount(valid) == float(valid)


@pytest.mark.parametrize("invalid", [-1, -0.01, -100])
def test_validate_amount_invalid(invalid):
    with pytest.raises(ValueError):
        validate_amount(invalid)


# -- month ---------------------------------------------------------------------

@pytest.mark.parametrize("valid", ["2026-11", "2026-01", "2026-12", "2030-06"])
def test_validate_month_valid(valid):
    assert validate_month(valid) == valid


@pytest.mark.parametrize(
    "invalid",
    ["2026-13", "2026-00", "11-2026", "", "2026-1", "2026/11",
     "abcd", "26-11", "2026-11-01", "  ", "2026- 11"])
def test_validate_month_invalid(invalid):
    with pytest.raises(ValueError):
        validate_month(invalid)


def test_validate_month_strips_surrounding_space():
    assert validate_month("  2026-11  ") == "2026-11"


# -- email ---------------------------------------------------------------------

@pytest.mark.parametrize("valid", [
    "a@b.com", "muhammadawaishassan1@gmail.com", "first.last@example.co.uk",
    "user+tag@domain.org",
])
def test_validate_email_valid(valid):
    assert validate_email(valid) is True


@pytest.mark.parametrize("invalid", [
    "not-an-email", "a@b", "a.b.com", "@b.com", "a@.com", "", "a b@c.com",
    "a@b@c.com",
])
def test_validate_email_invalid(invalid):
    assert validate_email(invalid) is False


# -- choice ----------------------------------------------------------------------

def test_validate_choice_exact_match():
    assert validate_choice("Standard", ["Budget", "Standard", "Premium"]) \
        == "Standard"


@pytest.mark.parametrize("given,expected", [
    ("standard", "Standard"), ("STANDARD", "Standard"),
    ("budget", "Budget"), (" premium ", "Premium"),
])
def test_validate_choice_case_insensitive(given, expected):
    assert validate_choice(given, ["Budget", "Standard", "Premium"]) \
        == expected


@pytest.mark.parametrize("invalid", ["Luxury", "", "Standar", "Budget " + "x"])
def test_validate_choice_invalid(invalid):
    with pytest.raises(ValueError):
        validate_choice(invalid, ["Budget", "Standard", "Premium"])


def test_validate_choice_returns_canonical_option():
    assert validate_choice("mountains", ["Mountains", "Lakes & Nature"]) \
        == "Mountains"


# -- non-empty text --------------------------------------------------------------

def test_validate_non_empty_text_valid():
    assert validate_non_empty_text("Lahore", "city") == "Lahore"
    assert validate_non_empty_text("  Murree  ", "name") == "Murree"


@pytest.mark.parametrize("invalid", ["", "   ", "\t\n"])
def test_validate_non_empty_text_invalid(invalid):
    with pytest.raises(ValueError):
        validate_non_empty_text(invalid, "text")


# -- parse helpers -----------------------------------------------------------------

@pytest.mark.parametrize("raw,expected", [
    ("100", 100.0), ("2.5", 2.5), ("1,000", 1000.0),
    ("1,000,000.50", 1000000.5), ("  42  ", 42.0), (5, 5.0), (3.25, 3.25),
])
def test_parse_float_input_valid(raw, expected):
    assert parse_float_input(raw, "value") == expected


@pytest.mark.parametrize("raw", ["", "   ", "abc", None, "12a", "--5"])
def test_parse_float_input_invalid(raw):
    with pytest.raises(ValueError):
        parse_float_input(raw, "value")


@pytest.mark.parametrize("raw,expected", [
    ("5", 5), ("1,000", 1000), ("  20  ", 20), (7, 7), (7.0, 7),
])
def test_parse_int_input_valid(raw, expected):
    assert parse_int_input(raw, "value") == expected


@pytest.mark.parametrize("raw", ["5.5", "abc", "", None, "1.5", "2,500.5"])
def test_parse_int_input_invalid(raw):
    with pytest.raises(ValueError):
        parse_int_input(raw, "value")
