"""Tests for services/trip_optimizer.py.

Reference totals (Standard/Standard, 4 travellers, 3 days, 2 nights):
    Murree     total 54180   (12000 + 16000 + 14400 + 6000 + 3200, +5%)
    Nathiagali total 63210   (15000 + 19200 + 15600 + 7200 + 3200, +5%)
    Hunza      total 154980  (72000 + 32000 + 21600 + 16000 + 6000, +5%)
    Lahore     total 77700   (18000 + 25600 + 19200 + 8000 + 3200, +5%)
    Swat       total 84210   (27000 + 22400 + 16800 + 10000 + 4000, +5%)

Over-budget fixtures used below:
    * Murree, budget 30000  -> total 54180, shortage 24180.
      - 1 traveller fits (26145); 2 do not (35490).
      - 1 day / 0 nights fits (27300).
      - No cheaper preference combo fits (cheapest is 43680).
      - No other destination fits at 4 travellers.
    * Hunza, budget 60000   -> total 154980, shortage 94980.
      - Even 1 traveller does not fit (63945).
      - Murree fits as another destination (54180).
    * Nathiagali, budget 60000 -> total 63210, shortage 3210.
      - 3 travellers fit (52447.50); cheaper preferences fit;
        Murree fits as another destination.
"""

import pytest

from models.destination import Destination
from services.feasibility_checker import FeasibilityChecker
from services.trip_calculator import TripCalculator
from services.trip_optimizer import TripOptimizer


def _destination(name, region, category, transport, room, food,
                 activities, misc, capacity=4):
    return Destination(
        name=name, region=region, category=category,
        transport_cost_per_person=transport,
        accommodation_cost_per_room_per_night=room,
        food_cost_per_person_per_day=food,
        activities_cost_per_person=activities,
        misc_cost_per_person=misc,
        room_capacity=capacity,
    )


@pytest.fixture
def murree():
    return _destination("Murree", "Punjab", "Mountains",
                        2000, 5000, 1200, 1500, 800)


@pytest.fixture
def nathiagali():
    return _destination("Nathiagali", "Khyber Pakhtunkhwa", "Mountains",
                        2500, 6000, 1300, 1800, 800)


@pytest.fixture
def hunza():
    return _destination("Hunza", "Gilgit-Baltistan", "Mountains",
                        12000, 10000, 1800, 4000, 1500)


@pytest.fixture
def lahore():
    return _destination("Lahore", "Punjab", "Historical Places",
                        3000, 8000, 1600, 2000, 800)


@pytest.fixture
def swat():
    return _destination("Swat", "Khyber Pakhtunkhwa", "Mountains",
                        4500, 7000, 1400, 2500, 1000)


@pytest.fixture
def all_destinations(murree, nathiagali, hunza, lahore, swat):
    return [murree, nathiagali, hunza, lahore, swat]


@pytest.fixture
def calculator():
    return TripCalculator()


@pytest.fixture
def checker():
    return FeasibilityChecker()


@pytest.fixture
def optimizer(calculator, checker):
    return TripOptimizer(calculator, checker)


def _as_list(result):
    """Normalise a helper result (dict, list, or None) to a list of dicts."""
    if result is None:
        return []
    if isinstance(result, dict):
        return [result]
    return list(result)


def _expected_total(calculator, destination, travellers, days, nights,
                    transport="Standard", accommodation="Standard"):
    return calculator.calculate(
        destination, travellers, days, nights,
        "Standard", transport, accommodation)["total"]


# -- increase_budget -------------------------------------------------------

def test_increase_budget_states_required_and_additional(
        optimizer, murree):
    result = optimizer.suggest_budget_increase(
        murree, 4, 3, 2, 30000, "Standard", "Standard", "Standard")
    alternatives = _as_list(result)
    assert len(alternatives) == 1
    alt = alternatives[0]
    assert alt["type"] == "increase_budget"
    assert alt["required_budget"] == 54180
    assert alt["additional_budget"] == 24180
    assert alt["total_cost"] == 54180
    assert alt["destination"] == "Murree"


def test_increase_budget_for_hunza(optimizer, hunza):
    result = optimizer.suggest_budget_increase(
        hunza, 4, 3, 2, 60000, "Standard", "Standard", "Standard")
    alt = _as_list(result)[0]
    assert alt["required_budget"] == 154980
    assert alt["additional_budget"] == 94980


# -- reduce_travellers -----------------------------------------------------

def test_reduce_travellers_finds_max_fitting_count(optimizer, murree, calculator):
    result = optimizer.suggest_fewer_travellers(
        murree, 4, 3, 2, 30000, "Standard", "Standard", "Standard")
    alternatives = _as_list(result)
    assert alternatives, "expected at least one fitting traveller count"
    assert all(a["total_cost"] <= 30000 for a in alternatives)
    assert all(a["travellers"] < 4 for a in alternatives)
    assert all(a["destination"] == "Murree" for a in alternatives)
    # 1 traveller fits (26145); 2 do not (35490) -> max fitting count is 1.
    assert max(a["travellers"] for a in alternatives) == 1
    best = max(alternatives, key=lambda a: a["travellers"])
    assert best["total_cost"] == 26145
    assert best["remaining_budget"] == 30000 - 26145


def test_reduce_travellers_totals_match_calculator(
        optimizer, murree, calculator):
    alternatives = _as_list(optimizer.suggest_fewer_travellers(
        murree, 4, 3, 2, 30000, "Standard", "Standard", "Standard"))
    for alt in alternatives:
        assert alt["total_cost"] == _expected_total(
            calculator, murree, alt["travellers"], alt["days"],
            alt["nights"], alt["transport_preference"],
            alt["accommodation_preference"])


def test_reduce_travellers_none_fit_returns_empty(optimizer, hunza):
    # Even 1 Hunza traveller costs 63945, above a 60000 budget.
    result = optimizer.suggest_fewer_travellers(
        hunza, 4, 3, 2, 60000, "Standard", "Standard", "Standard")
    assert _as_list(result) == []


# -- reduce_duration -------------------------------------------------------

def test_reduce_duration_finds_fitting_shorter_trip(optimizer, murree):
    result = optimizer.suggest_shorter_trip(
        murree, 4, 3, 2, 30000, "Standard", "Standard", "Standard")
    alternatives = _as_list(result)
    assert alternatives, "expected at least one fitting shorter trip"
    for alt in alternatives:
        assert alt["type"] == "reduce_duration"
        assert alt["total_cost"] <= 30000
        assert alt["days"] < 3
        assert alt["nights"] <= alt["days"]
        assert alt["destination"] == "Murree"
    # Only 1 day / 0 nights fits (27300); 2 days never fits at this budget.
    assert max(a["days"] for a in alternatives) == 1
    assert any(a["days"] == 1 and a["nights"] == 0
               and a["total_cost"] == 27300 for a in alternatives)


def test_reduce_duration_none_fit_returns_empty(optimizer, hunza):
    # Even a 1-day Hunza trip for 4 travellers costs 72000+ in transport.
    result = optimizer.suggest_shorter_trip(
        hunza, 4, 3, 2, 10000, "Standard", "Standard", "Standard")
    assert _as_list(result) == []


# -- change_destination ----------------------------------------------------

def test_change_destination_only_returns_fitting_destinations(
        optimizer, hunza, all_destinations, calculator):
    result = optimizer.suggest_other_destinations(
        hunza, 4, 3, 2, 60000, "Standard", "Standard", "Standard",
        all_destinations)
    alternatives = _as_list(result)
    assert alternatives
    assert all(a["type"] == "change_destination" for a in alternatives)
    assert all(a["total_cost"] <= 60000 for a in alternatives)
    assert all(a["destination"] != "Hunza" for a in alternatives)
    # Only Murree (54180) fits; Nathiagali (63210) does not.
    assert {a["destination"] for a in alternatives} == {"Murree"}
    assert alternatives[0]["total_cost"] == 54180


def test_change_destination_totals_match_calculator(
        optimizer, hunza, all_destinations, calculator):
    by_name = {d.name: d for d in all_destinations}
    alternatives = _as_list(optimizer.suggest_other_destinations(
        hunza, 4, 3, 2, 60000, "Standard", "Standard", "Standard",
        all_destinations))
    for alt in alternatives:
        assert alt["total_cost"] == _expected_total(
            calculator, by_name[alt["destination"]], alt["travellers"],
            alt["days"], alt["nights"], alt["transport_preference"],
            alt["accommodation_preference"])


def test_change_destination_none_affordable_returns_empty(
        optimizer, hunza, all_destinations):
    result = optimizer.suggest_other_destinations(
        hunza, 4, 3, 2, 1000, "Standard", "Standard", "Standard",
        all_destinations)
    assert _as_list(result) == []


# -- adjust_preferences ----------------------------------------------------

def test_adjust_preferences_only_returns_cheaper_fitting_combos(
        optimizer, murree, calculator):
    result = optimizer.suggest_cheaper_preferences(
        murree, 4, 3, 2, 50000, "Standard", "Standard", "Standard")
    alternatives = _as_list(result)
    assert alternatives
    for alt in alternatives:
        assert alt["type"] == "adjust_preferences"
        assert alt["total_cost"] <= 50000
        assert alt["destination"] == "Murree"
        assert alt["travellers"] == 4 and alt["days"] == 3
        # At least one preference must be cheaper than Standard.
        assert (alt["transport_preference"] == "Budget"
                or alt["accommodation_preference"] == "Budget")
        assert alt["total_cost"] == _expected_total(
            calculator, murree, 4, 3, 2, alt["transport_preference"],
            alt["accommodation_preference"])
    # Budget/Budget 43680, Budget/Standard 49980, Standard/Budget 47880.
    assert {a["total_cost"] for a in alternatives} == {43680, 47880, 49980}


def test_adjust_preferences_none_fit_returns_empty(optimizer, murree):
    # Cheapest Murree combo (Budget/Budget) is 43680, above 30000.
    result = optimizer.suggest_cheaper_preferences(
        murree, 4, 3, 2, 30000, "Standard", "Standard", "Standard")
    assert _as_list(result) == []


# -- suggest_alternatives (ranked, combined) -------------------------------

def test_suggest_alternatives_only_fitting_except_increase_budget(
        optimizer, murree, all_destinations):
    alternatives = optimizer.suggest_alternatives(
        murree, 4, 3, 2, 30000, "Standard", "Standard", "Standard",
        all_destinations)
    assert isinstance(alternatives, list)
    assert alternatives
    for alt in alternatives:
        if alt["type"] == "increase_budget":
            assert alt["required_budget"] == 54180
            assert alt["additional_budget"] == 24180
        else:
            assert alt["total_cost"] <= 30000
            assert alt["remaining_budget"] == 30000 - alt["total_cost"]


def test_suggest_alternatives_have_required_keys(
        optimizer, murree, all_destinations):
    alternatives = optimizer.suggest_alternatives(
        murree, 4, 3, 2, 30000, "Standard", "Standard", "Standard",
        all_destinations)
    required = {
        "type", "description", "destination", "travellers", "days",
        "nights", "travel_category", "transport_preference",
        "accommodation_preference", "total_cost", "remaining_budget",
    }
    for alt in alternatives:
        assert required <= set(alt)
        assert alt["description"]


def test_suggest_alternatives_ranked_same_destination_first(
        optimizer, nathiagali, all_destinations):
    # Nathiagali, budget 60000: same-destination fixes exist (fewer
    # travellers, shorter trip, cheaper preferences) and Murree fits as
    # another destination, so ranking across both groups is observable.
    alternatives = optimizer.suggest_alternatives(
        nathiagali, 4, 3, 2, 60000, "Standard", "Standard", "Standard",
        all_destinations)
    fitting = [a for a in alternatives if a["type"] != "increase_budget"]
    assert fitting
    assert any(a["destination"] == "Nathiagali" for a in fitting)
    assert any(a["destination"] == "Murree" for a in fitting)
    # Same destination first: no other-destination alternative may appear
    # before a same-destination one.
    seen_other = False
    for alt in fitting:
        if alt["destination"] != "Nathiagali":
            seen_other = True
        elif seen_other:
            pytest.fail("same-destination alternative ranked after "
                        "a different-destination one")
    # Within the ranking, order is: more travellers, then more days,
    # then lower total.
    assert fitting == sorted(
        fitting,
        key=lambda a: (a["destination"] != "Nathiagali",
                       -a["travellers"], -a["days"], a["total_cost"]))


def test_suggest_alternatives_nathiagali_case_contents(
        optimizer, nathiagali, all_destinations):
    alternatives = optimizer.suggest_alternatives(
        nathiagali, 4, 3, 2, 60000, "Standard", "Standard", "Standard",
        all_destinations)
    by_type = {}
    for alt in alternatives:
        by_type.setdefault(alt["type"], []).append(alt)
    assert by_type["increase_budget"][0]["required_budget"] == 63210
    assert by_type["increase_budget"][0]["additional_budget"] == 3210
    assert max(a["travellers"]
               for a in by_type["reduce_travellers"]) == 3
    assert any(a["destination"] == "Murree"
               for a in by_type["change_destination"])
    assert all(a["total_cost"] <= 60000
               for a in by_type["adjust_preferences"])


def test_suggest_alternatives_no_destination_affordable(
        optimizer, hunza, all_destinations):
    alternatives = optimizer.suggest_alternatives(
        hunza, 4, 3, 2, 1000, "Standard", "Standard", "Standard",
        all_destinations)
    assert isinstance(alternatives, list)
    # Nothing fits at a 1000 budget: only the increase_budget alternative
    # may be present (or the list may be empty apart from it).
    assert all(a["type"] == "increase_budget" for a in alternatives)
    for alt in alternatives:
        assert alt["required_budget"] == 154980
        assert alt["additional_budget"] == 153980


def test_suggest_alternatives_types_are_known(
        optimizer, murree, all_destinations):
    alternatives = optimizer.suggest_alternatives(
        murree, 4, 3, 2, 30000, "Standard", "Standard", "Standard",
        all_destinations)
    known = {"increase_budget", "reduce_travellers", "reduce_duration",
             "change_destination", "adjust_preferences"}
    assert {a["type"] for a in alternatives} <= known
