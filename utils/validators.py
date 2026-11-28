"""Input validation for Smart Life Planner.

Every public function either returns a clean, typed value or raises
ValueError with a clear, user-facing message. The menu layer catches
ValueError and shows the message instead of crashing.
"""

import re

MAX_TRAVELLERS = 20
MAX_DAYS = 30
MIN_DAYS = 1
MAX_NIGHTS = 30

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_MONTH_RE = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def parse_float_input(raw, field="value"):
    """Parse a number from raw user input (raises ValueError when invalid)."""
    if raw is None or str(raw).strip() == "":
        raise ValueError(f"{field} is empty. Please enter a number.")
    try:
        return float(str(raw).strip().replace(",", ""))
    except ValueError:
        raise ValueError(f"{field} must be a number, got {raw!r}.") from None


def parse_int_input(raw, field="value"):
    """Parse a whole number from raw user input (raises ValueError when invalid)."""
    value = parse_float_input(raw, field)
    if value != int(value):
        raise ValueError(f"{field} must be a whole number, got {raw!r}.")
    return int(value)


def validate_positive_number(value, field="budget"):
    """A number that must be greater than zero (budgets, totals)."""
    value = float(value)
    if value <= 0:
        raise ValueError(f"{field} must be greater than zero, got {value}.")
    return value


def validate_amount(value, field="amount"):
    """A money amount that must not be negative (planned/actual expenses)."""
    value = float(value)
    if value < 0:
        raise ValueError(f"{field} cannot be negative, got {value}.")
    return value


def validate_travellers(value):
    """Travellers: a whole number from 1 to MAX_TRAVELLERS."""
    travellers = parse_int_input(value, "travellers")
    if travellers < 1:
        raise ValueError("Travellers must be at least 1.")
    if travellers > MAX_TRAVELLERS:
        raise ValueError(
            f"Travellers cannot be more than {MAX_TRAVELLERS}.")
    return travellers


def validate_days(value):
    """Trip days: a whole number from MIN_DAYS to MAX_DAYS."""
    days = parse_int_input(value, "days")
    if days < MIN_DAYS:
        raise ValueError(f"Days must be at least {MIN_DAYS}.")
    if days > MAX_DAYS:
        raise ValueError(f"Days cannot be more than {MAX_DAYS}.")
    return days


def validate_nights(value, days):
    """Nights: a whole number from 0 up to the number of days."""
    nights = parse_int_input(value, "nights")
    if nights < 0:
        raise ValueError("Nights cannot be negative.")
    if nights > days:
        raise ValueError(
            f"Nights ({nights}) cannot be more than days ({days}).")
    if nights > MAX_NIGHTS:
        raise ValueError(f"Nights cannot be more than {MAX_NIGHTS}.")
    return nights


def validate_month(value):
    """A budget month in YYYY-MM form with a real month (01-12)."""
    month = str(value).strip()
    if not _MONTH_RE.match(month):
        raise ValueError(
            f"Month must be in YYYY-MM form (for example 2026-11), got {value!r}.")
    return month


def validate_email(value):
    """True when the value looks like an email address."""
    return bool(_EMAIL_RE.match(str(value).strip()))


def validate_choice(value, options):
    """A menu choice that must be one of the given options.

    Matching is case-insensitive for text options; the canonical option
    (as listed) is returned.
    """
    text = str(value).strip()
    for option in options:
        if text.lower() == str(option).lower():
            return option
    raise ValueError(
        f"Invalid choice {value!r}. Please choose one of: "
        + ", ".join(str(o) for o in options) + ".")


def validate_non_empty_text(value, field="text"):
    """A text value that must not be blank (names, categories, cities)."""
    text = str(value).strip()
    if not text:
        raise ValueError(f"{field} cannot be empty.")
    return text
