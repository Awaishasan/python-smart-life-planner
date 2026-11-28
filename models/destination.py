"""Destination model for the Pakistan Trip Planner.

A Destination is a plain data object: it holds the estimated costs for one
place and knows nothing about budgets or travellers. All money is in PKR.
"""


class Destination:
    """One travel destination with its estimated per-person / per-room costs."""

    CATEGORIES = ("Mountains", "Historical Places", "Lakes & Nature")
    TRANSPORT_CATEGORIES = ("Budget", "Standard", "Premium")
    ACCOMMODATION_CATEGORIES = ("Budget", "Standard", "Premium")

    def __init__(self, name, region, category, transport_cost_per_person,
                 accommodation_cost_per_room_per_night,
                 food_cost_per_person_per_day, activities_cost_per_person,
                 misc_cost_per_person, room_capacity,
                 transport_categories=None, accommodation_categories=None):
        self.name = name
        self.region = region
        self.category = category
        self.transport_cost_per_person = float(transport_cost_per_person)
        self.accommodation_cost_per_room_per_night = float(
            accommodation_cost_per_room_per_night)
        self.food_cost_per_person_per_day = float(food_cost_per_person_per_day)
        self.activities_cost_per_person = float(activities_cost_per_person)
        self.misc_cost_per_person = float(misc_cost_per_person)
        self.room_capacity = int(room_capacity)
        self.transport_categories = list(
            transport_categories or self.TRANSPORT_CATEGORIES)
        self.accommodation_categories = list(
            accommodation_categories or self.ACCOMMODATION_CATEGORIES)

    @classmethod
    def from_dict(cls, data):
        """Build a Destination from one record of data/destinations.json."""
        return cls(
            name=data["name"],
            region=data.get("region", ""),
            category=data.get("category", ""),
            transport_cost_per_person=data["transport_cost_per_person"],
            accommodation_cost_per_room_per_night=data[
                "accommodation_cost_per_room_per_night"],
            food_cost_per_person_per_day=data["food_cost_per_person_per_day"],
            activities_cost_per_person=data["activities_cost_per_person"],
            misc_cost_per_person=data["misc_cost_per_person"],
            room_capacity=data["room_capacity"],
            transport_categories=data.get("transport_categories"),
            accommodation_categories=data.get("accommodation_categories"),
        )

    def to_dict(self):
        """Serialise back to the JSON record format."""
        return {
            "name": self.name,
            "region": self.region,
            "category": self.category,
            "transport_cost_per_person": self.transport_cost_per_person,
            "accommodation_cost_per_room_per_night":
                self.accommodation_cost_per_room_per_night,
            "food_cost_per_person_per_day": self.food_cost_per_person_per_day,
            "activities_cost_per_person": self.activities_cost_per_person,
            "misc_cost_per_person": self.misc_cost_per_person,
            "room_capacity": self.room_capacity,
            "transport_categories": list(self.transport_categories),
            "accommodation_categories": list(self.accommodation_categories),
        }

    def __repr__(self):
        return (f"Destination(name={self.name!r}, region={self.region!r}, "
                f"category={self.category!r})")
