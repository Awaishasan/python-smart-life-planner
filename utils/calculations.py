"""Pure calculation helpers for Smart Life Planner.

These functions have no state and no I/O, so they are trivial to test.
All money is in PKR.
"""

import math


def rooms_needed(travellers, room_capacity):
    """Rooms needed for the group (at least 1, rounded up)."""
    if room_capacity <= 0:
        raise ValueError("Room capacity must be greater than zero.")
    if travellers <= 0:
        raise ValueError("Travellers must be greater than zero.")
    return max(1, math.ceil(travellers / room_capacity))


def emergency_allowance(subtotal, percentage=5.0):
    """Emergency allowance: a percentage of the subtotal."""
    if subtotal < 0:
        raise ValueError("Subtotal cannot be negative.")
    if percentage < 0:
        raise ValueError("Emergency allowance percentage cannot be negative.")
    return subtotal * (percentage / 100.0)


def format_pkr(amount):
    """Format a PKR amount with thousands separators, e.g. 'PKR 125,000'."""
    return f"PKR {amount:,.0f}"


def percentage(part, whole):
    """Part as a percentage of whole (0 when the whole is 0)."""
    if whole == 0:
        return 0.0
    return (part / whole) * 100
