"""Tests for services/trip_planner.py.

Uses a tmp_path DataManager seeded with three destinations so nothing
touches the real data/ directory.
"""

import json

import pytest

from models.destination import Destination
from models.trip import TripPlan
from services.feasibility_checker import FeasibilityChecker
from services.trip_calculator import TripCalculator
from services.trip_optimizer import TripOptimizer
from services.trip_planner import TripPlanner
from utils.data_manager import DataManager

DESTINATIONS = [
    {"name": "Murree", "region": "Punjab", "category": "Mountains",
     "transport_cost_per_person": 2000,
     "accommodation_cost_per_room_per_night": 5000,
     "food_cost_per_person_per_day": 1200,
     "activities_cost_per_person": 1500,
     "misc_cost_per_person": 800, "room_capacity": 4},
    {"name": "Nathiagali", "region": "Khyber Pakhtunkhwa",
     "category": "Mountains", "transport_cost_per_person": 2500,
     "accommodation_cost_per_room_per_night": 6000,
     "food_cost_per_person_per_day": 1300,
     "activities_cost_per_person": 1800,
     "misc_cost_per_person": 800, "room_capacity": 4},
    {"name": "Lahore", "region": "Punjab", "category": "Historical Places",
     "transport_cost_per_person": 3000,
     "accommodation_cost_per_room_per_night": 8000,
     "food_cost_per_person_per_day": 1600,
     "activities_cost_per_person": 2000,
     "misc_cost_per_person": 800, "room_capacity": 4},
]


@pytest.fixture
def data_manager(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "destinations.json").write_text(
        json.dumps({"destinations": DESTINATIONS,
                    "emergency_allowance_pct": 5.0}),
        encoding="utf-8")
    (data_dir / "trips.json").write_text("[]", encoding="utf-8")
    return DataManager(tmp_path)


@pytest.fixture
def planner(data_manager):
    calculator = TripCalculator()
    checker = FeasibilityChecker()
    optimizer = TripOptimizer(calculator, checker)
    return TripPlanner(data_manager, calculator, checker, optimizer)


@pytest.fixture
def murree(planner):
    return planner.find_destination("Murree")


def _make_plan(planner, murree, budget=100000, **overrides):
    kwargs = dict(destination=murree, departure_city="Lahore",
                  travellers=4, days=3, nights=2, budget=budget)
    kwargs.update(overrides)
    return planner.create_plan(**kwargs)


# -- listing / lookup ------------------------------------------------------

def test_list_destinations_returns_all(planner):
    destinations = planner.list_destinations()
    assert {d.name for d in destinations} == {"Murree", "Nathiagali", "Lahore"}
    assert all(isinstance(d, Destination) for d in destinations)


def test_list_destinations_category_filter(planner):
    mountains = planner.list_destinations("Mountains")
    assert {d.name for d in mountains} == {"Murree", "Nathiagali"}
    historical = planner.list_destinations("Historical Places")
    assert [d.name for d in historical] == ["Lahore"]
    assert planner.list_destinations("Lakes & Nature") == []
    assert planner.list_destinations("No Such Category") == []


def test_list_destinations_no_filter_returns_all(planner):
    assert len(planner.list_destinations(None)) == 3
    assert len(planner.list_destinations()) == 3


@pytest.mark.parametrize("name", ["murree", "MURREE", "MuRrEe", "Murree"])
def test_find_destination_case_insensitive(planner, name):
    found = planner.find_destination(name)
    assert isinstance(found, Destination)
    assert found.name == "Murree"


def test_find_destination_unknown_returns_none(planner):
    assert planner.find_destination("Nowhere Land") is None
    assert planner.find_destination("") is None


# -- create_plan -----------------------------------------------------------

def test_create_plan_computes_breakdown_feasibility_itinerary(
        planner, murree):
    plan = _make_plan(planner, murree)
    assert isinstance(plan, TripPlan)
    assert plan.status == TripPlan.STATUS_DRAFT
    assert plan.destination_name == "Murree"
    assert plan.departure_city == "Lahore"
    assert plan.cost_breakdown["total"] == 54180
    assert plan.cost_breakdown["cost_per_person"] == 13545
    assert plan.total_cost == 54180
    assert plan.cost_per_person == 13545
    assert plan.remaining_budget == 100000 - 54180
    assert plan.feasibility == "Within Budget"
    assert len(plan.itinerary) == 3


def test_create_plan_defaults_to_draft(planner, murree):
    plan = _make_plan(planner, murree)
    assert plan.status == "draft"
    assert plan.status == TripPlan.STATUS_DRAFT


def test_create_plan_over_budget_feasibility(planner, murree):
    plan = _make_plan(planner, murree, budget=10000)
    assert plan.feasibility == "Over Budget"
    assert plan.total_cost == 54180
    assert plan.remaining_budget == 10000 - 54180


def test_create_plan_invalid_travellers_raises(planner, murree):
    with pytest.raises(ValueError):
        _make_plan(planner, murree, travellers=0)
    with pytest.raises(ValueError):
        _make_plan(planner, murree, travellers=25)


def test_create_plan_invalid_days_raises(planner, murree):
    with pytest.raises(ValueError):
        _make_plan(planner, murree, days=0)


@pytest.mark.parametrize("days,nights", [(1, 0), (3, 2), (5, 4)])
def test_itinerary_length_equals_days(planner, murree, days, nights):
    plan = _make_plan(planner, murree, days=days, nights=nights)
    assert len(plan.itinerary) == days


def test_itinerary_entries_have_day_title_details(planner, murree):
    plan = _make_plan(planner, murree)
    itinerary = planner.generate_itinerary(plan)
    assert len(itinerary) == 3
    for index, entry in enumerate(itinerary, start=1):
        assert set(entry) >= {"day", "title", "details"}
        assert entry["day"] == index
        assert entry["title"]
        assert entry["details"]


def test_generate_itinerary_one_entry_per_day(planner, murree):
    plan = _make_plan(planner, murree, days=4, nights=3)
    itinerary = planner.generate_itinerary(plan)
    assert len(itinerary) == 4
    assert [entry["day"] for entry in itinerary] == [1, 2, 3, 4]


def test_itinerary_zero_nights_has_no_overnight_wording(planner, murree):
    plan = _make_plan(planner, murree, days=2, nights=0)
    itinerary = planner.generate_itinerary(plan)
    assert len(itinerary) == 2
    text = " ".join(
        f"{entry['title']} {entry['details']}" for entry in itinerary)
    assert "overnight" not in text.lower()
    # The plan's own stored itinerary agrees.
    assert len(plan.itinerary) == 2


# -- preview / confirm / cancel changes ------------------------------------

def test_preview_changes_returns_new_object_original_unchanged(
        planner, murree):
    plan = _make_plan(planner, murree)
    preview = planner.preview_changes(plan, travellers=2)
    assert preview is not plan
    assert isinstance(preview, TripPlan)
    assert preview.travellers == 2
    assert plan.travellers == 4
    assert plan.total_cost == 54180
    assert plan.cost_breakdown["total"] == 54180


def test_preview_changes_recalculates_total(planner, murree):
    plan = _make_plan(planner, murree)
    preview = planner.preview_changes(plan, travellers=2)
    # 2 travellers: 6000 + 16000 + 7200 + 3000 + 1600 = 33800; +5% = 35490
    assert preview.total_cost == 35490
    assert preview.cost_per_person == 17745
    assert preview.feasibility == "Within Budget"
    assert len(preview.itinerary) == 3


def test_preview_changes_destination_recalculates(planner, murree):
    plan = _make_plan(planner, murree)
    preview = planner.preview_changes(plan, destination_name="Nathiagali")
    assert preview.destination_name == "Nathiagali"
    assert plan.destination_name == "Murree"
    # Nathiagali 4 travellers, 3 days, 2 nights = 63210.
    assert preview.total_cost == 63210


def test_preview_changes_budget_only_updates_feasibility(planner, murree):
    plan = _make_plan(planner, murree)
    preview = planner.preview_changes(plan, budget=10000)
    assert preview.budget == 10000
    assert preview.total_cost == 54180
    assert preview.feasibility == "Over Budget"
    assert plan.budget == 100000
    assert plan.feasibility == "Within Budget"


def test_preview_changes_departure_city(planner, murree):
    plan = _make_plan(planner, murree)
    preview = planner.preview_changes(plan, departure_city="Islamabad")
    assert preview.departure_city == "Islamabad"
    assert preview.total_cost == plan.total_cost
    assert plan.departure_city == "Lahore"


def test_preview_changes_preferences_recalculate(planner, murree):
    plan = _make_plan(planner, murree)
    preview = planner.preview_changes(
        plan, transport_preference="Budget",
        accommodation_preference="Budget")
    assert preview.total_cost == 43680
    assert plan.total_cost == 54180


def test_confirm_changes_applies_preview_values(planner, murree):
    plan = _make_plan(planner, murree)
    preview = planner.preview_changes(plan, travellers=2, budget=50000)
    updated = planner.confirm_changes(plan, preview)
    assert isinstance(updated, TripPlan)
    assert updated.travellers == 2
    assert updated.budget == 50000
    assert updated.total_cost == 35490
    assert updated.feasibility == "Within Budget"


def test_cancel_changes_returns_none_and_plan_unchanged(planner, murree):
    plan = _make_plan(planner, murree)
    before = plan.to_dict()
    preview = planner.preview_changes(plan, travellers=2, budget=1000)
    assert planner.cancel_changes(preview) is None
    assert plan.to_dict() == before
    assert plan.travellers == 4
    assert plan.budget == 100000


# -- recalculate -----------------------------------------------------------

def test_recalculate_recomputes_after_manual_change(planner, murree):
    plan = _make_plan(planner, murree)
    plan.travellers = 2
    recalculated = planner.recalculate(plan)
    assert recalculated.total_cost == 35490
    assert recalculated.cost_breakdown["total"] == 35490
    assert recalculated.feasibility == "Within Budget"


def test_recalculate_invalid_destination_raises(planner, murree):
    plan = _make_plan(planner, murree)
    plan.destination_name = "Nowhere Land"
    with pytest.raises(ValueError):
        planner.recalculate(plan)


# -- confirm / confirmed plans ---------------------------------------------

def test_confirm_plan_sets_confirmed_and_persists(
        planner, murree, data_manager):
    plan = _make_plan(planner, murree)
    confirmed = planner.confirm_plan(plan)
    assert confirmed.status == TripPlan.STATUS_CONFIRMED
    assert confirmed.status == "confirmed"
    saved = data_manager.load_trips()
    assert len(saved) == 1
    assert saved[0].destination_name == "Murree"
    assert saved[0].status == "confirmed"
    assert saved[0].total_cost == 54180


def test_get_confirmed_plans_only_confirmed(planner, murree):
    plan1 = _make_plan(planner, murree)
    plan2 = _make_plan(planner, murree, travellers=2)
    planner.confirm_plan(plan1)
    confirmed = planner.get_confirmed_plans()
    assert len(confirmed) == 1
    assert confirmed[0].destination_name == "Murree"
    assert confirmed[0].travellers == 4
    assert confirmed[0].status == "confirmed"
    # The unconfirmed draft is not listed.
    planner.confirm_plan(plan2)
    assert len(planner.get_confirmed_plans()) == 2


def test_get_confirmed_plans_empty_when_none_confirmed(planner):
    assert planner.get_confirmed_plans() == []
