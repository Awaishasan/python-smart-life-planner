"""Trip optimiser for the Pakistan Trip Planner.

When a trip does not fit the budget, TripOptimizer suggests cheaper
alternatives: a bigger budget, fewer travellers, a shorter trip, a
different destination, or cheaper transport / accommodation choices.
Every alternative dict carries the same common keys so the caller can
display or compare them uniformly.
"""

from services.trip_calculator import (
    ACCOMMODATION_MULTIPLIERS,
    TRANSPORT_MULTIPLIERS,
)
from utils.calculations import format_pkr

# (transport, accommodation) preference pairs to try, cheapest first.
_CHEAPER_COMBOS = (
    ("Budget", "Budget"),
    ("Budget", "Standard"),
    ("Standard", "Budget"),
)


class TripOptimizer:
    """Suggest budget-fitting alternatives for an over-budget trip."""

    def __init__(self, calculator, feasibility_checker):
        self.calculator = calculator
        self.feasibility_checker = feasibility_checker

    # -- shared helpers -----------------------------------------------------
    def _total(self, destination, travellers, days, nights,
               travel_category, transport_preference,
               accommodation_preference):
        """Recalculated total cost for one combination of choices."""
        breakdown = self.calculator.calculate(
            destination, travellers, days, nights, travel_category,
            transport_preference, accommodation_preference)
        return float(breakdown["total"])

    def _alternative(self, type_, description, destination_name, travellers,
                     days, nights, travel_category, transport_preference,
                     accommodation_preference, total_cost, budget, **extra):
        """Build an alternative dict with the common keys plus extras."""
        alternative = {
            "type": type_,
            "description": description,
            "destination": destination_name,
            "travellers": travellers,
            "days": days,
            "nights": nights,
            "travel_category": travel_category,
            "transport_preference": transport_preference,
            "accommodation_preference": accommodation_preference,
            "total_cost": float(total_cost),
            "remaining_budget": float(budget) - float(total_cost),
        }
        alternative.update(extra)
        return alternative

    # -- combined suggestions ----------------------------------------------
    def suggest_alternatives(self, destination, travellers, days, nights,
                             budget, travel_category, transport_preference,
                             accommodation_preference, all_destinations):
        """All fitting alternatives, best (closest to the original) first.

        Alternatives are collected in this order: budget increase, fewer
        travellers, shorter trip, other destinations, cheaper
        preferences. They are then ranked deterministically: the same
        destination first, then more travellers, then more days, then
        lower total cost.
        """
        alternatives = []
        alternatives.extend(self.suggest_budget_increase(
            destination, travellers, days, nights, budget, travel_category,
            transport_preference, accommodation_preference))
        alternatives.extend(self.suggest_fewer_travellers(
            destination, travellers, days, nights, budget, travel_category,
            transport_preference, accommodation_preference))
        alternatives.extend(self.suggest_shorter_trip(
            destination, travellers, days, nights, budget, travel_category,
            transport_preference, accommodation_preference))
        alternatives.extend(self.suggest_other_destinations(
            destination, travellers, days, nights, budget, travel_category,
            transport_preference, accommodation_preference,
            all_destinations))
        alternatives.extend(self.suggest_cheaper_preferences(
            destination, travellers, days, nights, budget, travel_category,
            transport_preference, accommodation_preference))
        return sorted(alternatives, key=lambda alt: (
            0 if alt["destination"] == destination.name else 1,
            -alt["travellers"],
            -alt["days"],
            alt["total_cost"],
        ))

    # -- budget increase ------------------------------------------------------
    def suggest_budget_increase(self, destination, travellers, days, nights,
                                budget, travel_category,
                                transport_preference,
                                accommodation_preference):
        """One alternative stating the budget the trip actually needs.

        Returns [] when the trip already fits the budget.
        """
        total = self._total(
            destination, travellers, days, nights, travel_category,
            transport_preference, accommodation_preference)
        shortage = self.feasibility_checker.shortage(total, budget)
        if shortage == 0:
            return []
        return [self._alternative(
            "increase_budget",
            f"Increase budget to {format_pkr(total)} "
            f"(add {format_pkr(shortage)})",
            destination.name, travellers, days, nights, travel_category,
            transport_preference, accommodation_preference,
            total, budget,
            required_budget=float(total),
            additional_budget=float(shortage),
            remaining_budget=0.0,
        )]

    # -- fewer travellers -----------------------------------------------------
    def suggest_fewer_travellers(self, destination, travellers, days, nights,
                                 budget, travel_category,
                                 transport_preference,
                                 accommodation_preference):
        """The largest smaller group size whose trip fits the budget.

        Tries travellers-1 down to 1 and returns the first fit as a
        single alternative; [] when even one traveller does not fit.
        """
        for count in range(travellers - 1, 0, -1):
            total = self._total(
                destination, count, days, nights, travel_category,
                transport_preference, accommodation_preference)
            if total <= budget:
                return [self._alternative(
                    "reduce_travellers",
                    f"Travel with {count} travellers instead of "
                    f"{travellers}",
                    destination.name, count, days, nights, travel_category,
                    transport_preference, accommodation_preference,
                    total, budget)]
        return []

    # -- shorter trip ---------------------------------------------------------
    def suggest_shorter_trip(self, destination, travellers, days, nights,
                             budget, travel_category, transport_preference,
                             accommodation_preference):
        """The longest shortened trip whose cost fits the budget.

        Tries every shorter (days, nights) combination, most days first
        and then most nights, so a 1-day / 0-night trip is found when
        nothing longer fits. Returns [] when nothing fits.
        """
        for new_days in range(days - 1, 0, -1):
            for new_nights in range(min(nights, new_days), -1, -1):
                total = self._total(
                    destination, travellers, new_days, new_nights,
                    travel_category, transport_preference,
                    accommodation_preference)
                if total <= budget:
                    return [self._alternative(
                        "reduce_duration",
                        f"Shorten the trip to {new_days} days and "
                        f"{new_nights} nights instead of {days} days and "
                        f"{nights} nights",
                        destination.name, travellers, new_days, new_nights,
                        travel_category, transport_preference,
                        accommodation_preference, total, budget)]
        return []

    # -- other destinations ---------------------------------------------------
    def suggest_other_destinations(self, destination, travellers, days,
                                   nights, budget, travel_category,
                                   transport_preference,
                                   accommodation_preference,
                                   all_destinations):
        """Every other destination whose trip fits the budget."""
        alternatives = []
        for other in all_destinations:
            if other.name.lower() == destination.name.lower():
                continue
            total = self._total(
                other, travellers, days, nights, travel_category,
                transport_preference, accommodation_preference)
            if total <= budget:
                alternatives.append(self._alternative(
                    "change_destination",
                    f"Visit {other.name} instead of {destination.name} "
                    f"- total {format_pkr(total)}",
                    other.name, travellers, days, nights, travel_category,
                    transport_preference, accommodation_preference,
                    total, budget))
        return alternatives

    # -- cheaper preferences --------------------------------------------------
    def suggest_cheaper_preferences(self, destination, travellers, days,
                                    nights, budget, travel_category,
                                    transport_preference,
                                    accommodation_preference):
        """Cheaper transport / accommodation combos that fit the budget.

        Combos are tried cheapest first; any combo that is not cheaper
        than the current one (by multiplier product) is skipped.
        """
        current_product = (
            TRANSPORT_MULTIPLIERS[transport_preference]
            * ACCOMMODATION_MULTIPLIERS[accommodation_preference])
        alternatives = []
        for transport, accommodation in _CHEAPER_COMBOS:
            combo_product = (
                TRANSPORT_MULTIPLIERS[transport]
                * ACCOMMODATION_MULTIPLIERS[accommodation])
            if combo_product >= current_product:
                continue
            total = self._total(
                destination, travellers, days, nights, travel_category,
                transport, accommodation)
            if total <= budget:
                new_category = (
                    "Budget" if transport == "Budget"
                    and accommodation == "Budget" else travel_category)
                alternatives.append(self._alternative(
                    "adjust_preferences",
                    f"Switch to {transport} transport and {accommodation} "
                    f"accommodation",
                    destination.name, travellers, days, nights,
                    new_category, transport, accommodation, total, budget))
        return alternatives
