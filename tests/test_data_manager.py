"""Tests for utils/data_manager.py.

All tests use a tmp_path base directory, so nothing touches the real
data/ or config/ directories.
"""

import json
from pathlib import Path

import pytest

from models.budget import MonthlyBudget
from models.destination import Destination
from models.trip import TripPlan
from utils.data_manager import DataManager
from utils.validators import validate_email

DEVELOPER = {
    "app_name": "Smart Life Planner",
    "developer_name": "Awais Hassan",
    "github_username": "Awaishasan",
    "email": "muhammadawaishassan1@gmail.com",
    "version": "1.0.0",
}

MURREE = {
    "name": "Murree", "region": "Punjab", "category": "Mountains",
    "transport_cost_per_person": 2000,
    "accommodation_cost_per_room_per_night": 5000,
    "food_cost_per_person_per_day": 1200,
    "activities_cost_per_person": 1500,
    "misc_cost_per_person": 800, "room_capacity": 4,
}

NATHIAGALI = dict(
    MURREE, name="Nathiagali", region="Khyber Pakhtunkhwa",
    transport_cost_per_person=2500,
    accommodation_cost_per_room_per_night=6000,
    food_cost_per_person_per_day=1300,
    activities_cost_per_person=1800,
)


@pytest.fixture
def manager(tmp_path):
    return DataManager(tmp_path)


def _write(manager, relative_path, text):
    path = Path(manager.base_dir) / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _write_json(manager, relative_path, data):
    return _write(manager, relative_path, json.dumps(data))


# -- generic JSON ----------------------------------------------------------

def test_load_json_missing_file_returns_default(manager):
    assert manager.load_json("data/nope.json", []) == []
    assert manager.load_json("data/nope.json", {"fallback": True}) \
        == {"fallback": True}


def test_load_json_empty_file_returns_default(manager):
    _write(manager, "data/empty.json", "")
    _write(manager, "data/blank.json", "   \n  ")
    assert manager.load_json("data/empty.json", [1, 2]) == [1, 2]
    assert manager.load_json("data/blank.json", "default") == "default"


def test_load_json_corrupt_file_returns_default(manager):
    _write(manager, "data/corrupt.json", "{not valid json")
    _write(manager, "data/truncated.json", '{"a": ')
    assert manager.load_json("data/corrupt.json", []) == []
    assert manager.load_json("data/truncated.json", {}) == {}


def test_load_json_valid_data(manager):
    _write_json(manager, "data/ok.json", {"a": 1, "b": [1, 2]})
    assert manager.load_json("data/ok.json", {}) == {"a": 1, "b": [1, 2]}


def test_load_json_null_returns_default(manager):
    _write(manager, "data/null.json", "null")
    assert manager.load_json("data/null.json", []) == []


def test_save_json_roundtrip_and_creates_parent_dirs(manager):
    path = manager.save_json("data/nested/deep/file.json", {"x": [1, 2, 3]})
    assert path.exists()
    assert manager.load_json("data/nested/deep/file.json", {}) \
        == {"x": [1, 2, 3]}


def test_ensure_dir_creates_nested_dirs(manager):
    path = manager.ensure_dir("a/b/c")
    assert path.is_dir()
    # Calling again is harmless.
    assert manager.ensure_dir("a/b/c") == path


# -- developer config ------------------------------------------------------

def test_load_developer_config(manager):
    _write_json(manager, "config/developer.json", DEVELOPER)
    config = manager.load_developer_config()
    assert config == DEVELOPER
    assert config["developer_name"] == "Awais Hassan"
    assert config["github_username"] == "Awaishasan"
    assert validate_email(config["email"]) is True


def test_load_developer_config_missing_returns_empty(manager):
    assert manager.load_developer_config() == {}


def test_load_developer_config_corrupt_returns_empty(manager):
    _write(manager, "config/developer.json", "{broken")
    assert manager.load_developer_config() == {}


def test_load_developer_config_non_dict_returns_empty(manager):
    _write_json(manager, "config/developer.json", ["not", "a", "dict"])
    assert manager.load_developer_config() == {}


# -- emergency allowance ---------------------------------------------------

def test_emergency_allowance_pct_default_when_missing(manager):
    assert manager.emergency_allowance_pct() == 5.0


def test_emergency_allowance_pct_from_file(manager):
    _write_json(manager, "data/destinations.json",
                {"destinations": [], "emergency_allowance_pct": 10.0})
    assert manager.emergency_allowance_pct() == 10.0


def test_emergency_allowance_pct_bad_value_falls_back(manager):
    _write_json(manager, "data/destinations.json",
                {"destinations": [], "emergency_allowance_pct": "bad"})
    assert manager.emergency_allowance_pct() == 5.0
    _write_json(manager, "data/destinations.json", ["not", "a", "dict"])
    assert manager.emergency_allowance_pct() == 5.0


# -- destinations ----------------------------------------------------------

def test_load_destinations_returns_destination_objects(manager):
    _write_json(manager, "data/destinations.json",
                {"destinations": [MURREE, NATHIAGALI],
                 "emergency_allowance_pct": 5.0})
    destinations = manager.load_destinations()
    assert len(destinations) == 2
    assert all(isinstance(d, Destination) for d in destinations)
    assert destinations[0].name == "Murree"
    assert destinations[0].transport_cost_per_person == 2000
    assert destinations[0].room_capacity == 4
    assert destinations[1].name == "Nathiagali"


def test_load_destinations_missing_file_returns_empty(manager):
    assert manager.load_destinations() == []


def test_load_destinations_skips_bad_records_without_crashing(manager):
    bad_missing_keys = {"name": "Broken"}
    bad_not_a_dict = "just a string"
    bad_missing_costs = {"name": "Also Broken", "region": "R",
                         "category": "Mountains", "room_capacity": 4}
    _write_json(manager, "data/destinations.json",
                {"destinations": [MURREE, bad_missing_keys,
                                  bad_not_a_dict, bad_missing_costs,
                                  NATHIAGALI]})
    destinations = manager.load_destinations()
    assert [d.name for d in destinations] == ["Murree", "Nathiagali"]


def test_load_destinations_not_a_dict_returns_empty(manager):
    _write_json(manager, "data/destinations.json", [MURREE])
    assert manager.load_destinations() == []
    _write(manager, "data/destinations.json", "{corrupt")
    assert manager.load_destinations() == []


# -- trips -----------------------------------------------------------------

def _trip():
    return TripPlan(
        destination_name="Murree", departure_city="Lahore",
        travellers=4, days=3, nights=2, budget=100000,
        cost_breakdown={"total": 54180, "cost_per_person": 13545},
        feasibility="Within Budget", status=TripPlan.STATUS_CONFIRMED)


def test_trips_save_load_roundtrip(manager):
    manager.save_trips([_trip()])
    loaded = manager.load_trips()
    assert len(loaded) == 1
    assert isinstance(loaded[0], TripPlan)
    assert loaded[0].destination_name == "Murree"
    assert loaded[0].travellers == 4
    assert loaded[0].total_cost == 54180
    assert loaded[0].status == "confirmed"


def test_trips_load_missing_file_returns_empty(manager):
    assert manager.load_trips() == []


def test_trips_load_skips_bad_records(manager):
    _write_json(manager, "data/trips.json",
                [_trip().to_dict(), {"destination_name": "Broken"},
                 "not a dict"])
    loaded = manager.load_trips()
    assert len(loaded) == 1
    assert loaded[0].destination_name == "Murree"


def test_trips_save_load_empty_list(manager):
    manager.save_trips([])
    assert manager.load_trips() == []


# -- budgets ---------------------------------------------------------------

def _budget():
    return MonthlyBudget.new(
        "2026-11", MonthlyBudget.TYPE_HOME_KITCHEN, 100000,
        categories_planned={"Grocery": 30000, "Rent": 0.0})


def test_budgets_save_load_roundtrip(manager):
    budget = _budget()
    manager.save_budgets([budget])
    loaded = manager.load_budgets()
    assert len(loaded) == 1
    assert isinstance(loaded[0], MonthlyBudget)
    assert loaded[0].budget_id == budget.budget_id
    assert loaded[0].month == "2026-11"
    assert loaded[0].total_amount == 100000
    assert loaded[0].categories_planned["Grocery"] == 30000


def test_budgets_load_missing_file_returns_empty(manager):
    assert manager.load_budgets() == []


def test_budgets_load_corrupt_returns_empty(manager):
    _write(manager, "data/budgets.json", "{corrupt")
    assert manager.load_budgets() == []
    _write_json(manager, "data/budgets.json", {"not": "a list"})
    assert manager.load_budgets() == []


# -- reports ---------------------------------------------------------------

def test_reports_save_load_roundtrip(manager):
    reports = [{"report_id": "SLP-TRIP-20261127-0001", "kind": "trip"},
               {"report_id": "SLP-BUDGET-20261127-0002", "kind": "budget"}]
    manager.save_reports(reports)
    assert manager.load_reports() == reports


def test_load_reports_missing_file_returns_empty(manager):
    assert manager.load_reports() == []


def test_load_reports_non_list_returns_empty(manager):
    _write_json(manager, "data/reports.json", {"report_id": "x"})
    assert manager.load_reports() == []
