"""Tests for pdf/pdf_generator.py (via services/report_generator.py).

Report data is built with the real ReportGenerator from a confirmed
TripPlan and a MonthlyBudget, exactly as the app does it. PDFs are built
with pageCompression=0, so their text is searchable in the raw bytes.
"""

import json
import re
from datetime import date
from pathlib import Path

import pytest

from models.budget import MonthlyBudget
from models.destination import Destination
from models.trip import TripPlan
from pdf.pdf_generator import PDFGenerator
from services.budget_manager import BudgetManager
from services.feasibility_checker import FeasibilityChecker
from services.report_generator import ReportGenerator
from services.trip_calculator import TripCalculator
from services.trip_optimizer import TripOptimizer
from services.trip_planner import TripPlanner
from utils.calculations import format_pkr
from utils.data_manager import DataManager

DEVELOPER = {
    "developer_name": "Awais Hassan",
    "github_username": "Awaishasan",
    "email": "muhammadawaishassan1@gmail.com",
    "app_name": "Smart Life Planner",
}

MURREE = {
    "name": "Murree", "region": "Punjab", "category": "Mountains",
    "transport_cost_per_person": 2000,
    "accommodation_cost_per_room_per_night": 5000,
    "food_cost_per_person_per_day": 1200,
    "activities_cost_per_person": 1500,
    "misc_cost_per_person": 800, "room_capacity": 4,
}


@pytest.fixture
def data_manager(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "destinations.json").write_text(
        json.dumps({"destinations": [MURREE],
                    "emergency_allowance_pct": 5.0}),
        encoding="utf-8")
    (data_dir / "trips.json").write_text("[]", encoding="utf-8")
    (data_dir / "budgets.json").write_text("[]", encoding="utf-8")
    (data_dir / "reports.json").write_text("[]", encoding="utf-8")
    return DataManager(tmp_path)


@pytest.fixture
def reports_dir(tmp_path):
    return tmp_path / "reports"


@pytest.fixture
def report_generator(data_manager):
    return ReportGenerator(data_manager, DEVELOPER)


@pytest.fixture
def pdf_generator(reports_dir):
    return PDFGenerator(str(reports_dir), DEVELOPER)


@pytest.fixture
def confirmed_plan(data_manager):
    calculator = TripCalculator()
    checker = FeasibilityChecker()
    optimizer = TripOptimizer(calculator, checker)
    planner = TripPlanner(data_manager, calculator, checker, optimizer)
    destination = Destination.from_dict(MURREE)
    plan = planner.create_plan(
        destination, "Lahore", 4, 3, 2, 100000,
        "Standard", "Standard", "Standard")
    return planner.confirm_plan(plan)


@pytest.fixture
def trip_report_data(report_generator, confirmed_plan):
    return report_generator.trip_report_data(confirmed_plan)


@pytest.fixture
def budget_with_summary(data_manager):
    manager = BudgetManager(data_manager)
    budget = manager.create_budget(
        "2026-11", MonthlyBudget.TYPE_HOME_KITCHEN, 100000)
    manager.set_planned(budget, "Grocery", 30000)
    manager.set_planned(budget, "Electricity", 10000)
    manager.add_expense(budget, "Grocery", "Weekly shop", 25000, "2026-11-05")
    manager.add_expense(budget, "Electricity", "Bill", 12000, "2026-11-06")
    return budget, manager.monthly_summary(budget)


@pytest.fixture
def budget_report_data(report_generator, budget_with_summary):
    budget, summary = budget_with_summary
    return report_generator.budget_report_data(budget, summary)


def _page_count(raw: bytes) -> int:
    """Pages in an uncompressed PDF: '/Type /Page' objects minus the
    '/Type /Pages' tree node (whose text contains '/Type /Page')."""
    return raw.count(b"/Type /Page") - raw.count(b"/Type /Pages")


# -- report ids ------------------------------------------------------------

def test_new_report_id_trip_format(report_generator):
    report_id = report_generator.new_report_id("trip")
    assert re.fullmatch(r"SLP-TRIP-\d{8}-[A-Za-z0-9]{4}", report_id)
    assert report_id.split("-")[2] == date.today().strftime("%Y%m%d")


def test_new_report_id_budget_format(report_generator):
    report_id = report_generator.new_report_id("budget")
    assert re.fullmatch(r"SLP-BUDGET-\d{8}-[A-Za-z0-9]{4}", report_id)
    assert report_id.split("-")[2] == date.today().strftime("%Y%m%d")


# -- report data -----------------------------------------------------------

def test_trip_report_data_keys_and_values(
        trip_report_data, confirmed_plan):
    assert trip_report_data["report_title"] == "Pakistan Trip Plan"
    assert trip_report_data["app_name"] == "Smart Life Planner"
    assert trip_report_data["destination"] == "Murree"
    assert trip_report_data["departure_city"] == "Lahore"
    assert trip_report_data["travellers"] == 4
    assert trip_report_data["days"] == 3
    assert trip_report_data["nights"] == 2
    assert trip_report_data["travel_category"] == "Standard"
    assert trip_report_data["total"] == 54180
    assert trip_report_data["cost_per_person"] == 13545
    assert trip_report_data["budget"] == 100000
    assert trip_report_data["remaining"] == 100000 - 54180
    assert trip_report_data["shortage"] == 0
    assert trip_report_data["feasibility"] == "Within Budget"
    assert len(trip_report_data["itinerary"]) == 3
    assert trip_report_data["breakdown"]["total"] == 54180
    assert trip_report_data["developer"] == DEVELOPER
    assert re.fullmatch(
        r"SLP-TRIP-\d{8}-[A-Za-z0-9]{4}", trip_report_data["report_id"])
    assert trip_report_data["generated_at"]


def test_budget_report_data_keys_and_values(budget_report_data):
    assert budget_report_data["report_title"] == "Monthly Financial Report"
    assert budget_report_data["app_name"] == "Smart Life Planner"
    assert budget_report_data["month"] == "2026-11"
    assert budget_report_data["budget_type"] == "Home & Kitchen"
    assert budget_report_data["total_amount"] == 100000
    assert budget_report_data["total_planned"] == 40000
    assert budget_report_data["total_actual"] == 37000
    assert budget_report_data["remaining_balance"] == 63000
    assert budget_report_data["savings"] == 63000
    assert budget_report_data["savings_percentage"] == pytest.approx(63.0)
    assert budget_report_data["overspending_categories"] == ["Electricity"]
    assert budget_report_data["unallocated_amount"] == 60000
    assert budget_report_data["developer"] == DEVELOPER
    assert re.fullmatch(
        r"SLP-BUDGET-\d{8}-[A-Za-z0-9]{4}",
        budget_report_data["report_id"])
    by_category = {row["category"]: row
                   for row in budget_report_data["categories"]}
    assert by_category["Grocery"]["planned"] == 30000
    assert by_category["Grocery"]["actual"] == 25000
    assert by_category["Electricity"]["actual"] == 12000


def test_record_report_and_list_reports(report_generator, trip_report_data):
    recorded = report_generator.record_report(trip_report_data)
    assert isinstance(recorded, dict)
    assert recorded["report_id"] == trip_report_data["report_id"]
    listed = report_generator.list_reports()
    assert isinstance(listed, list)
    assert any(entry["report_id"] == trip_report_data["report_id"]
               for entry in listed)


# -- trip PDF --------------------------------------------------------------

def test_generate_trip_pdf_creates_file(
        pdf_generator, trip_report_data, reports_dir):
    path = pdf_generator.generate_trip_pdf(trip_report_data)
    assert isinstance(path, str)
    assert Path(path).exists()
    assert Path(path).suffix == ".pdf"
    assert Path(path).read_bytes().startswith(b"%PDF")


def test_trip_pdf_default_filename(pdf_generator, trip_report_data):
    path = pdf_generator.generate_trip_pdf(trip_report_data)
    expected = (f"SmartLifePlanner_Trip_{trip_report_data['report_id']}.pdf")
    assert Path(path).name == expected


def test_trip_pdf_contains_developer_info_title_and_destination(
        pdf_generator, trip_report_data):
    path = pdf_generator.generate_trip_pdf(trip_report_data)
    raw = Path(path).read_bytes()
    assert b"Awais Hassan" in raw
    assert b"Awaishasan" in raw
    assert b"muhammadawaishassan1@gmail.com" in raw
    assert b"Pakistan Trip Plan" in raw
    assert b"Murree" in raw


def test_trip_pdf_contains_formatted_total(pdf_generator, trip_report_data):
    path = pdf_generator.generate_trip_pdf(trip_report_data)
    raw = Path(path).read_bytes()
    assert b"PKR " in raw
    assert format_pkr(54180).encode() in raw  # b"PKR 54,180"
    assert b"54,180" in raw


def test_trip_pdf_footer_on_every_page(pdf_generator, trip_report_data):
    path = pdf_generator.generate_trip_pdf(trip_report_data)
    raw = Path(path).read_bytes()
    pages = _page_count(raw)
    assert pages >= 1
    # The developer email is in the footer on every page and nowhere else.
    assert raw.count(b"muhammadawaishassan1@gmail.com") == pages
    assert raw.count(b"Awais Hassan") >= pages
    assert raw.count(b"Awaishasan") >= pages


def test_generate_trip_pdf_twice_produces_unique_filenames(
        pdf_generator, trip_report_data):
    first = pdf_generator.generate_trip_pdf(trip_report_data)
    second = pdf_generator.generate_trip_pdf(trip_report_data)
    assert first != second
    assert Path(first).exists()
    assert Path(second).exists()
    assert Path(first).read_bytes().startswith(b"%PDF")
    assert Path(second).read_bytes().startswith(b"%PDF")


def test_generate_trip_pdf_custom_filename(
        pdf_generator, trip_report_data, reports_dir):
    path = pdf_generator.generate_trip_pdf(
        trip_report_data, filename="my-trip.pdf")
    assert Path(path).name == "my-trip.pdf"
    assert Path(path).exists()


# -- budget PDF ------------------------------------------------------------

def test_generate_budget_pdf_creates_file(
        pdf_generator, budget_report_data):
    path = pdf_generator.generate_budget_pdf(budget_report_data)
    assert isinstance(path, str)
    assert Path(path).exists()
    assert Path(path).read_bytes().startswith(b"%PDF")


def test_budget_pdf_default_filename(pdf_generator, budget_report_data):
    path = pdf_generator.generate_budget_pdf(budget_report_data)
    expected = (
        f"SmartLifePlanner_Budget_{budget_report_data['report_id']}.pdf")
    assert Path(path).name == expected


def test_budget_pdf_contains_developer_title_month_category(
        pdf_generator, budget_report_data):
    path = pdf_generator.generate_budget_pdf(budget_report_data)
    raw = Path(path).read_bytes()
    assert b"Awais Hassan" in raw
    assert b"Awaishasan" in raw
    assert b"muhammadawaishassan1@gmail.com" in raw
    assert b"Monthly Financial Report" in raw
    assert b"2026-11" in raw
    assert b"Grocery" in raw
    assert b"Electricity" in raw


def test_budget_pdf_numbers_match_report_data(
        pdf_generator, budget_report_data):
    path = pdf_generator.generate_budget_pdf(budget_report_data)
    raw = Path(path).read_bytes()
    assert format_pkr(30000).encode() in raw  # Grocery planned, b"PKR 30,000"
    assert format_pkr(25000).encode() in raw  # Grocery actual
    assert format_pkr(37000).encode() in raw  # total actual
    assert format_pkr(100000).encode() in raw  # total amount


def test_budget_pdf_footer_on_every_page(pdf_generator, budget_report_data):
    path = pdf_generator.generate_budget_pdf(budget_report_data)
    raw = Path(path).read_bytes()
    pages = _page_count(raw)
    assert pages >= 1
    assert raw.count(b"muhammadawaishassan1@gmail.com") == pages


def test_generate_budget_pdf_twice_produces_unique_filenames(
        pdf_generator, budget_report_data):
    first = pdf_generator.generate_budget_pdf(budget_report_data)
    second = pdf_generator.generate_budget_pdf(budget_report_data)
    assert first != second
    assert Path(first).exists()
    assert Path(second).exists()


def test_generate_budget_pdf_custom_filename(
        pdf_generator, budget_report_data):
    path = pdf_generator.generate_budget_pdf(
        budget_report_data, filename="my-budget.pdf")
    assert Path(path).name == "my-budget.pdf"
    assert Path(path).exists()
