"""Trip cost calculator for the Pakistan Trip Planner.

TripCalculator turns a destination and the user's choices (travellers,
days, nights and the transport / accommodation preferences) into a full
cost breakdown in PKR. All money values are floats.
"""

from models.destination import Destination
from utils.calculations import emergency_allowance, rooms_needed
from utils.validators import (
    validate_days,
    validate_nights,
    validate_travellers,
)

TRANSPORT_MULTIPLIERS = {"Budget": 1.0, "Standard": 1.5, "Premium": 2.5}
ACCOMMODATION_MULTIPLIERS = {"Budget": 1.0, "Standard": 1.6, "Premium": 2.8}
EMERGENCY_ALLOWANCE_PCT = 5.0


class TripCalculator:
    """Calculate the full estimated cost of a trip to a destination."""

    def calculate(self, destination, travellers, days, nights,
                  travel_category="Standard",
                  transport_preference="Standard",
                  accommodation_preference="Standard"):
        """Return the cost breakdown dict for one trip.

        The breakdown has exactly these keys: transport, accommodation,
        food, activities, misc, subtotal, emergency_allowance,
        emergency_allowance_pct, total, cost_per_person and rooms.
        Raises ValueError for invalid travellers, days, nights or
        transport / accommodation preferences.
        """
        travellers = validate_travellers(travellers)
        days = validate_days(days)
        nights = validate_nights(nights, days)
        if transport_preference not in Destination.TRANSPORT_CATEGORIES:
            raise ValueError(
                f"Unknown transport preference {transport_preference!r}. "
                "Choose one of: "
                + ", ".join(Destination.TRANSPORT_CATEGORIES) + ".")
        if accommodation_preference not in Destination.ACCOMMODATION_CATEGORIES:
            raise ValueError(
                f"Unknown accommodation preference "
                f"{accommodation_preference!r}. Choose one of: "
                + ", ".join(Destination.ACCOMMODATION_CATEGORIES) + ".")

        transport = float(
            destination.transport_cost_per_person
            * TRANSPORT_MULTIPLIERS[transport_preference]
            * travellers)
        rooms = rooms_needed(travellers, destination.room_capacity)
        if nights == 0:
            accommodation = 0.0
        else:
            accommodation = float(
                destination.accommodation_cost_per_room_per_night
                * ACCOMMODATION_MULTIPLIERS[accommodation_preference]
                * rooms
                * nights)
        food = float(
            destination.food_cost_per_person_per_day * travellers * days)
        activities = float(
            destination.activities_cost_per_person * travellers)
        misc = float(destination.misc_cost_per_person * travellers)

        subtotal = float(
            transport + accommodation + food + activities + misc)
        allowance = float(
            emergency_allowance(subtotal, EMERGENCY_ALLOWANCE_PCT))
        total = float(subtotal + allowance)
        cost_per_person = float(total / travellers)

        return {
            "transport": transport,
            "accommodation": accommodation,
            "food": food,
            "activities": activities,
            "misc": misc,
            "subtotal": subtotal,
            "emergency_allowance": allowance,
            "emergency_allowance_pct": float(EMERGENCY_ALLOWANCE_PCT),
            "total": total,
            "cost_per_person": cost_per_person,
            "rooms": rooms,
        }
