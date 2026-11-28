"""Trip planner service for the Pakistan Trip Planner.

TripPlanner is the main entry point for trip planning: it lists and
finds destinations, creates draft plans with a cost breakdown, a
feasibility verdict and a day-wise itinerary, previews and confirms
changes, and saves confirmed plans through the DataManager.
"""

from models.destination import Destination
from models.trip import TripPlan
from utils.validators import (
    validate_choice,
    validate_days,
    validate_nights,
    validate_non_empty_text,
    validate_positive_number,
    validate_travellers,
)

# Change keys preview_changes() accepts; every other key is ignored.
_ALLOWED_CHANGES = (
    "budget",
    "travellers",
    "destination_name",
    "days",
    "nights",
    "travel_category",
    "transport_preference",
    "accommodation_preference",
    "departure_city",
)

# Category-specific activities for the middle days of an itinerary.
_CATEGORY_ACTIVITIES = {
    "Mountains": (
        "Visit scenic viewpoints and enjoy the mountain views",
        "Go for a guided hike on nearby trails",
        "Explore the local bazaar and shop for handicrafts",
    ),
    "Historical Places": (
        "Visit historic forts and monuments",
        "Explore museums and heritage sites",
        "Take a walk through the old city",
    ),
    "Lakes & Nature": (
        "Visit the lake and enjoy the natural scenery",
        "Go boating on the lake",
        "Take a relaxing nature walk",
    ),
}


class TripPlanner:
    """Create, preview, confirm and store trip plans."""

    def __init__(self, data_manager, calculator, feasibility_checker,
                 optimizer):
        self.data_manager = data_manager
        self.calculator = calculator
        self.feasibility_checker = feasibility_checker
        self.optimizer = optimizer

    # -- destinations -------------------------------------------------------
    def list_destinations(self, category=None):
        """All destinations, optionally filtered by exact category.

        The category match is case-insensitive; an unknown category
        returns an empty list.
        """
        destinations = self.data_manager.load_destinations()
        if category is None:
            return destinations
        wanted = str(category).strip().lower()
        return [d for d in destinations
                if str(d.category).strip().lower() == wanted]

    def find_destination(self, name):
        """The destination with this exact name, or None when not found.

        The name match is case-insensitive.
        """
        if name is None:
            return None
        wanted = str(name).strip().lower()
        if not wanted:
            return None
        for destination in self.data_manager.load_destinations():
            if str(destination.name).strip().lower() == wanted:
                return destination
        return None

    # -- plan creation and recalculation ------------------------------------
    def create_plan(self, destination, departure_city, travellers, days,
                    nights, budget, travel_category="Standard",
                    transport_preference="Standard",
                    accommodation_preference="Standard"):
        """Build a draft TripPlan with breakdown, feasibility, itinerary.

        Raises ValueError for a non-Destination destination, an empty
        departure city, or any invalid numeric / preference value.
        """
        if not isinstance(destination, Destination):
            raise ValueError("destination must be a Destination instance.")
        departure_city = validate_non_empty_text(
            departure_city, "departure_city")
        travellers = validate_travellers(travellers)
        days = validate_days(days)
        nights = validate_nights(nights, days)
        budget = validate_positive_number(budget, "budget")
        travel_category = validate_choice(
            travel_category, Destination.TRANSPORT_CATEGORIES)
        plan = TripPlan(
            destination_name=destination.name,
            departure_city=departure_city,
            travellers=travellers,
            days=days,
            nights=nights,
            budget=budget,
            travel_category=travel_category,
            transport_preference=transport_preference,
            accommodation_preference=accommodation_preference,
            status=TripPlan.STATUS_DRAFT,
        )
        self._refresh(plan, destination)
        return plan

    def recalculate(self, plan):
        """Recompute breakdown, feasibility and itinerary in place.

        Looks the plan's destination up by name; raises ValueError
        when it is unknown. Returns the same plan object.
        """
        destination = self.find_destination(plan.destination_name)
        if destination is None:
            raise ValueError(
                f"Unknown destination: {plan.destination_name!r}.")
        self._refresh(plan, destination)
        return plan

    def _refresh(self, plan, destination):
        """Recompute a plan's breakdown, feasibility and itinerary."""
        plan.cost_breakdown = self.calculator.calculate(
            destination, plan.travellers, plan.days, plan.nights,
            plan.travel_category, plan.transport_preference,
            plan.accommodation_preference)
        plan.feasibility = self.feasibility_checker.check(
            plan.cost_breakdown["total"], plan.budget)
        self.generate_itinerary(plan)

    # -- preview / confirm / cancel changes ---------------------------------
    def preview_changes(self, plan, **changes):
        """Build a NEW plan with the given changes applied and recalculated.

        Only the allowed change keys are applied; any other key is
        ignored. The original plan object is left completely unchanged.
        Raises ValueError when a new value is invalid or the new
        destination is unknown.
        """
        fields = plan.to_dict()
        for key in _ALLOWED_CHANGES:
            if key in changes:
                fields[key] = changes[key]
        fields["travellers"] = validate_travellers(fields["travellers"])
        fields["days"] = validate_days(fields["days"])
        fields["nights"] = validate_nights(fields["nights"], fields["days"])
        fields["budget"] = validate_positive_number(
            fields["budget"], "budget")
        fields["departure_city"] = validate_non_empty_text(
            fields["departure_city"], "departure_city")
        fields["destination_name"] = validate_non_empty_text(
            fields["destination_name"], "destination_name")
        fields["travel_category"] = validate_choice(
            fields["travel_category"], Destination.TRANSPORT_CATEGORIES)
        preview = TripPlan(
            destination_name=fields["destination_name"],
            departure_city=fields["departure_city"],
            travellers=fields["travellers"],
            days=fields["days"],
            nights=fields["nights"],
            budget=fields["budget"],
            travel_category=fields["travel_category"],
            transport_preference=fields["transport_preference"],
            accommodation_preference=fields["accommodation_preference"],
            status=fields["status"],
            cost_breakdown=dict(fields["cost_breakdown"]),
            feasibility=fields["feasibility"],
            itinerary=list(fields["itinerary"]),
            report_id=fields["report_id"],
            created_at=fields["created_at"],
        )
        return self.recalculate(preview)

    def confirm_changes(self, plan, preview):
        """Copy every field from a preview into the plan and recalculate.

        The plan's own status is kept; everything else (choices,
        breakdown, feasibility, itinerary) comes from the preview.
        Returns the updated plan.
        """
        own_status = plan.status
        for key, value in preview.to_dict().items():
            if key == "status":
                continue
            if key == "cost_breakdown":
                setattr(plan, key, dict(value))
            elif key == "itinerary":
                setattr(plan, key, list(value))
            else:
                setattr(plan, key, value)
        plan.status = own_status
        return self.recalculate(plan)

    def cancel_changes(self, preview):
        """Discard a preview; the confirmed plan is untouched."""
        return None

    # -- confirmation and stored plans --------------------------------------
    def confirm_plan(self, plan):
        """Mark a plan confirmed, save it with the stored trips, return it."""
        plan.status = TripPlan.STATUS_CONFIRMED
        trips = self.data_manager.load_trips()
        trips.append(plan)
        self.data_manager.save_trips(trips)
        return plan

    def get_confirmed_plans(self):
        """All stored trip plans whose status is confirmed."""
        return [trip for trip in self.data_manager.load_trips()
                if trip.status == TripPlan.STATUS_CONFIRMED]

    # -- itinerary ------------------------------------------------------------
    def generate_itinerary(self, plan):
        """Build the day-wise itinerary for a plan and store it on it.

        Returns a list of {"day", "title", "details"} dicts, one per
        day, with activities suited to the destination's category.
        """
        destination = self.find_destination(plan.destination_name)
        region = destination.region if destination else ""
        category = destination.category if destination else ""
        name = plan.destination_name
        city = plan.departure_city

        def place():
            if region:
                return f"{name} ({region})"
            return name

        itinerary = []
        if plan.days == 1:
            details = [
                f"Depart from {city} in the morning and travel to "
                f"{place()}",
                f"Arrive in {name} and enjoy sightseeing",
            ]
            details.extend(
                self._category_lines(category, name, region))
            details.append(
                f"Return journey to {city} in the evening")
            if plan.nights == 0:
                details.append(
                    "Day trip - return to "
                    f"{city} the same evening")
            itinerary.append({
                "day": 1,
                "title": f"Day trip to {name}",
                "details": details,
            })
            plan.itinerary = itinerary
            return itinerary

        # Day 1: departure, travel, arrival.
        day1 = [
            f"Depart from {city} in the morning",
            f"Travel to {place()}",
            f"Arrive in {name} and settle in",
        ]
        if plan.nights > 0:
            day1.append("Check in to the hotel")
            day1.append("Evening leisure - explore the nearby area")
        else:
            day1.append(
                f"Day trip - return to {city} the same evening")
        itinerary.append({
            "day": 1,
            "title": f"Departure from {city} - arrival in {name}",
            "details": day1,
        })

        # Middle days: sightseeing suited to the destination category.
        for day in range(2, plan.days):
            itinerary.append({
                "day": day,
                "title": f"Explore {name} - Day {day}",
                "details": self._category_lines(category, name, region),
            })

        # Last day: check-out, last sightseeing, return journey.
        last = []
        if plan.nights > 0:
            last.append("Check out from the hotel")
        last.append(f"Last sightseeing around {name}")
        last.append(f"Return journey to {city}")
        itinerary.append({
            "day": plan.days,
            "title": f"Return to {city}",
            "details": last,
        })

        plan.itinerary = itinerary
        return itinerary

    def _category_lines(self, category, name, region):
        """Sightseeing detail lines for one middle day of a trip."""
        activities = _CATEGORY_ACTIVITIES.get(category)
        if activities is None:
            return [
                f"Enjoy sightseeing and local activities in {name}",
                "Explore the area at a relaxed pace",
            ]
        lines = list(activities)
        if region:
            lines.append(
                f"Experience the culture and food of {region}")
        return lines
