"""Tests for services/trip_calculator.py.

Hand-computed reference case (Murree-like destination):
    transport 2000, room 5000, food 1200, activities 1500, misc 800,
    room capacity 4; 4 travellers, 3 days, 2 nights, Standard/Standard:
    transport     = 2000 * 1.5 * 4         = 12000
    rooms         = ceil(4 / 4)            = 1
    accommodation = 5000 * 1.6 * 1 * 2     = 16000
    food          = 1200 * 4 * 3           = 14400
    activities    = 1500 * 4               = 6000
    misc          = 800 * 4                = 3200
    subtotal      = 51600
    emergency     = 5% of 51600            = 2580
    total         = 54180
    per person    = 54180 / 4              = 13545
"""

import pytest

from models.destination import Destination
from services.trip_calculator import (
    ACCOMMODATION_MULTIPLIERS,
    EMERGENCY_ALLOWANCE_PCT,
    TRANSPORT_MULTIPLIERS,
    TripCalculator,
)


@pytest.fixture
def murree():
    """The hand-computed reference destination."""
    return Destination(
        name="Murree",
        region="Punjab",
        category="Mountains",
        transport_cost_per_person=2000,
        accommodation_cost_per_room_per_night=5000,
        food_cost_per_person_per_day=1200,
        activities_cost_per_person=1500,
        misc_cost_per_person=800,
        room_capacity=4,
    )


@pytest.fixture
def calculator():
    return TripCalculator()


def test_known_standard_case_exact_values(calculator, murree):
    result = calculator.calculate(murree, 4, 3, 2)
    assert result["transport"] == 12000
    assert result["accommodation"] == 16000
    assert result["food"] == 14400
    assert result["activities"] == 6000
    assert result["misc"] == 3200
    assert result["subtotal"] == 51600
    assert result["emergency_allowance"] == 2580
    assert result["emergency_allowance_pct"] == 5.0
    assert result["total"] == 54180
    assert result["cost_per_person"] == 13545
    assert result["rooms"] == 1


def test_all_breakdown_keys_present(calculator, murree):
    result = calculator.calculate(murree, 4, 3, 2)
    assert set(result) >= {
        "transport", "accommodation", "food", "activities", "misc",
        "subtotal", "emergency_allowance", "emergency_allowance_pct",
        "total", "cost_per_person", "rooms",
    }


def test_emergency_allowance_pct_constant_is_five():
    assert EMERGENCY_ALLOWANCE_PCT == 5.0


def test_zero_nights_gives_zero_accommodation(calculator, murree):
    result = calculator.calculate(murree, 4, 3, 0)
    assert result["accommodation"] == 0
    assert result["rooms"] == 1
    # 12000 + 0 + 14400 + 6000 + 3200 = 35600; +5% = 37380
    assert result["subtotal"] == 35600
    assert result["emergency_allowance"] == 1780
    assert result["total"] == 37380
    assert result["cost_per_person"] == 9345


def test_budget_preferences_exact_total(calculator, murree):
    result = calculator.calculate(
        murree, 4, 3, 2,
        travel_category="Budget",
        transport_preference="Budget",
        accommodation_preference="Budget",
    )
    # 8000 + 10000 + 14400 + 6000 + 3200 = 41600; +5% = 43680
    assert result["transport"] == 8000
    assert result["accommodation"] == 10000
    assert result["subtotal"] == 41600
    assert result["emergency_allowance"] == 2080
    assert result["total"] == 43680
    assert result["cost_per_person"] == 10920


def test_premium_preferences_exact_total(calculator, murree):
    result = calculator.calculate(
        murree, 4, 3, 2,
        travel_category="Premium",
        transport_preference="Premium",
        accommodation_preference="Premium",
    )
    # 20000 + 28000 + 14400 + 6000 + 3200 = 71600; +5% = 75180
    assert result["transport"] == 20000
    assert result["accommodation"] == 28000
    assert result["subtotal"] == 71600
    assert result["emergency_allowance"] == 3580
    assert result["total"] == 75180
    assert result["cost_per_person"] == 18795


def test_budget_total_less_than_standard_less_than_premium(calculator, murree):
    budget = calculator.calculate(murree, 4, 3, 2, "Budget", "Budget", "Budget")
    standard = calculator.calculate(murree, 4, 3, 2)
    premium = calculator.calculate(
        murree, 4, 3, 2, "Premium", "Premium", "Premium")
    assert budget["total"] < standard["total"] < premium["total"]


def test_multiplier_tables_match_contract():
    assert TRANSPORT_MULTIPLIERS == {"Budget": 1.0, "Standard": 1.5, "Premium": 2.5}
    assert ACCOMMODATION_MULTIPLIERS == {
        "Budget": 1.0, "Standard": 1.6, "Premium": 2.8}


def test_cheaper_transport_only_changes_transport(calculator, murree):
    standard = calculator.calculate(murree, 4, 3, 2)
    cheap_transport = calculator.calculate(
        murree, 4, 3, 2, "Standard", "Budget", "Standard")
    assert cheap_transport["transport"] == 8000
    assert cheap_transport["accommodation"] == standard["accommodation"]
    assert cheap_transport["food"] == standard["food"]
    assert cheap_transport["total"] < standard["total"]


@pytest.mark.parametrize(
    "travellers,capacity,expected_rooms",
    [(1, 4, 1), (4, 4, 1), (5, 4, 2), (8, 4, 2), (9, 4, 3),
     (1, 3, 1), (3, 3, 1), (4, 3, 2), (7, 3, 3), (20, 4, 5)],
)
def test_rooms_needed_parametrized(calculator, travellers, capacity, expected_rooms):
    destination = Destination(
        name="Test", region="R", category="Mountains",
        transport_cost_per_person=1000,
        accommodation_cost_per_room_per_night=1000,
        food_cost_per_person_per_day=100,
        activities_cost_per_person=100,
        misc_cost_per_person=100,
        room_capacity=capacity,
    )
    result = calculator.calculate(destination, travellers, 2, 1)
    assert result["rooms"] == expected_rooms


def test_multiple_rooms_scale_accommodation(calculator, murree):
    result = calculator.calculate(murree, 5, 3, 2)
    assert result["rooms"] == 2
    # 15000 + 32000 + 18000 + 7500 + 4000 = 76500; +5% = 80325
    assert result["transport"] == 15000
    assert result["accommodation"] == 32000
    assert result["subtotal"] == 76500
    assert result["total"] == 80325
    assert result["cost_per_person"] == 16065


def test_single_traveller_one_room(calculator, murree):
    result = calculator.calculate(murree, 1, 3, 2)
    assert result["rooms"] == 1
    # 3000 + 16000 + 3600 + 1500 + 800 = 24900; +5% = 26145
    assert result["total"] == 26145
    assert result["cost_per_person"] == 26145


def test_emergency_allowance_is_five_percent_of_subtotal(calculator, murree):
    result = calculator.calculate(murree, 4, 3, 2)
    assert result["emergency_allowance"] == pytest.approx(
        result["subtotal"] * 0.05)
    assert result["total"] == pytest.approx(
        result["subtotal"] + result["emergency_allowance"])


def test_cost_per_person_divides_total(calculator, murree):
    for travellers in (1, 2, 4, 7):
        result = calculator.calculate(murree, travellers, 3, 2)
        assert result["cost_per_person"] == pytest.approx(
            result["total"] / travellers)


def test_food_scales_with_days(calculator, murree):
    one_day = calculator.calculate(murree, 4, 1, 0)
    three_days = calculator.calculate(murree, 4, 3, 0)
    assert one_day["food"] == 4800
    assert three_days["food"] == 14400
    assert three_days["food"] == 3 * one_day["food"]


def test_default_preferences_are_standard(calculator, murree):
    default = calculator.calculate(murree, 4, 3, 2)
    explicit = calculator.calculate(
        murree, 4, 3, 2, "Standard", "Standard", "Standard")
    assert default == explicit


@pytest.mark.parametrize("bad_travellers", [0, -1, 21, 100, "abc", "", 2.5, None])
def test_invalid_travellers_raise(calculator, murree, bad_travellers):
    with pytest.raises(ValueError):
        calculator.calculate(murree, bad_travellers, 3, 2)


@pytest.mark.parametrize("bad_days", [0, -1, 31, 100, "x", ""])
def test_invalid_days_raise(calculator, murree, bad_days):
    with pytest.raises(ValueError):
        calculator.calculate(murree, 4, bad_days, 2)


@pytest.mark.parametrize("bad_nights", [-1, 4, 30, "x"])
def test_invalid_nights_raise(calculator, murree, bad_nights):
    # 4 nights > 3 days, -1 is negative, "x" is not a number.
    with pytest.raises(ValueError):
        calculator.calculate(murree, 4, 3, bad_nights)


def test_nights_equal_to_days_is_valid(calculator, murree):
    result = calculator.calculate(murree, 4, 3, 3)
    assert result["accommodation"] == 5000 * 1.6 * 1 * 3


@pytest.mark.parametrize("bad_preference", ["Luxury", "Economy", "", "standard "])
def test_unknown_transport_preference_raises(calculator, murree, bad_preference):
    with pytest.raises(ValueError):
        calculator.calculate(
            murree, 4, 3, 2, "Standard", bad_preference, "Standard")


@pytest.mark.parametrize("bad_preference", ["Luxury", "Deluxe", ""])
def test_unknown_accommodation_preference_raises(calculator, murree, bad_preference):
    with pytest.raises(ValueError):
        calculator.calculate(
            murree, 4, 3, 2, "Standard", "Standard", bad_preference)
