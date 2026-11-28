"""TripPlan model for the Pakistan Trip Planner.

A TripPlan is one trip: the user's choices plus the calculated cost
breakdown, the feasibility verdict and the day-wise itinerary. The plan is
a draft until the user confirms it; only confirmed plans are saved and
only confirmed plans may be turned into a PDF.
"""

from datetime import datetime


class TripPlan:
    """One trip plan: choices, calculated costs, feasibility, itinerary."""

    STATUS_DRAFT = "draft"
    STATUS_CONFIRMED = "confirmed"

    def __init__(self, destination_name, departure_city, travellers, days,
                 nights, budget, travel_category="Standard",
                 transport_preference="Standard",
                 accommodation_preference="Standard", status=STATUS_DRAFT,
                 cost_breakdown=None, feasibility=None, itinerary=None,
                 report_id=None, created_at=None):
        self.destination_name = destination_name
        self.departure_city = departure_city
        self.travellers = int(travellers)
        self.days = int(days)
        self.nights = int(nights)
        self.budget = float(budget)
        self.travel_category = travel_category
        self.transport_preference = transport_preference
        self.accommodation_preference = accommodation_preference
        self.status = status
        self.cost_breakdown = dict(cost_breakdown or {})
        self.feasibility = feasibility
        self.itinerary = list(itinerary or [])
        self.report_id = report_id
        self.created_at = created_at or datetime.now().isoformat(timespec="seconds")

    @property
    def total_cost(self):
        """Total estimated cost from the breakdown (0 when not calculated)."""
        return float(self.cost_breakdown.get("total", 0.0))

    @property
    def cost_per_person(self):
        """Estimated cost per traveller (0 when not calculated)."""
        return float(self.cost_breakdown.get("cost_per_person", 0.0))

    @property
    def remaining_budget(self):
        """Budget left after the trip (negative when over budget)."""
        return self.budget - self.total_cost

    @classmethod
    def from_dict(cls, data):
        """Rebuild a TripPlan from its stored JSON record."""
        return cls(
            destination_name=data["destination_name"],
            departure_city=data["departure_city"],
            travellers=data["travellers"],
            days=data["days"],
            nights=data["nights"],
            budget=data["budget"],
            travel_category=data.get("travel_category", "Standard"),
            transport_preference=data.get("transport_preference", "Standard"),
            accommodation_preference=data.get(
                "accommodation_preference", "Standard"),
            status=data.get("status", cls.STATUS_DRAFT),
            cost_breakdown=data.get("cost_breakdown", {}),
            feasibility=data.get("feasibility"),
            itinerary=data.get("itinerary", []),
            report_id=data.get("report_id"),
            created_at=data.get("created_at"),
        )

    def to_dict(self):
        """Serialise to the JSON record format."""
        return {
            "destination_name": self.destination_name,
            "departure_city": self.departure_city,
            "travellers": self.travellers,
            "days": self.days,
            "nights": self.nights,
            "budget": self.budget,
            "travel_category": self.travel_category,
            "transport_preference": self.transport_preference,
            "accommodation_preference": self.accommodation_preference,
            "status": self.status,
            "cost_breakdown": dict(self.cost_breakdown),
            "feasibility": self.feasibility,
            "itinerary": list(self.itinerary),
            "report_id": self.report_id,
            "created_at": self.created_at,
        }

    def __repr__(self):
        return (f"TripPlan(destination={self.destination_name!r}, "
                f"travellers={self.travellers}, days={self.days}, "
                f"nights={self.nights}, budget={self.budget!r}, "
                f"status={self.status!r})")
