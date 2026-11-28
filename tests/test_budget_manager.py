"""Tests for services/budget_manager.py.

All storage goes through a tmp_path DataManager, so nothing touches the
real data/ directory.
"""

from collections import Counter, defaultdict
from datetime import date

import pytest

from models.budget import MonthlyBudget
from models.expense import Expense
from services.budget_manager import (
    HOME_KITCHEN_CATEGORIES,
    PERSONAL_FINANCE_CATEGORIES,
    BudgetManager,
)
from utils.data_manager import DataManager


@pytest.fixture
def data_manager(tmp_path):
    return DataManager(tmp_path)


@pytest.fixture
def manager(data_manager):
    return BudgetManager(data_manager)


@pytest.fixture
def budget(manager):
    return manager.create_budget(
        "2026-11", MonthlyBudget.TYPE_HOME_KITCHEN, 100000)


def _planned_budget(manager, total=100000):
    """Budget with plans Grocery 30000 / Electricity 10000 and two expenses."""
    b = manager.create_budget(
        "2026-11", MonthlyBudget.TYPE_HOME_KITCHEN, total)
    manager.set_planned(b, "Grocery", 30000)
    manager.set_planned(b, "Electricity", 10000)
    manager.add_expense(b, "Grocery", "Weekly shop", 25000, "2026-11-05")
    manager.add_expense(b, "Electricity", "Bill", 12000, "2026-11-06")
    return b


# -- category constants ----------------------------------------------------

def test_home_kitchen_categories_have_eleven_items():
    assert len(HOME_KITCHEN_CATEGORIES) == 11
    for expected in ("Grocery", "Electricity", "Gas", "Water", "Internet",
                     "Rent", "Kitchen Supplies", "Medical", "Transportation",
                     "Emergency Savings", "Other"):
        assert expected in HOME_KITCHEN_CATEGORIES


def test_personal_finance_categories_have_eleven_items():
    assert len(PERSONAL_FINANCE_CATEGORIES) == 11
    for expected in ("Cosmetics / Personal Care", "Fitness / Gym",
                     "Health / Medical", "Shopping", "Clothing",
                     "Food / Restaurants", "Transportation", "Education",
                     "Entertainment", "Investments / Savings", "Other"):
        assert expected in PERSONAL_FINANCE_CATEGORIES


# -- create_budget ---------------------------------------------------------

def test_create_budget_defaults_all_home_categories_zero(manager, budget):
    assert isinstance(budget, MonthlyBudget)
    assert budget.month == "2026-11"
    assert budget.budget_type == MonthlyBudget.TYPE_HOME_KITCHEN
    assert budget.total_amount == 100000
    assert set(budget.categories_planned) == set(HOME_KITCHEN_CATEGORIES)
    assert all(v == 0.0 for v in budget.categories_planned.values())
    assert budget.expenses == []
    assert budget.budget_id


def test_create_budget_personal_finance_defaults(manager):
    b = manager.create_budget(
        "2026-11", MonthlyBudget.TYPE_PERSONAL_FINANCE, 50000)
    assert set(b.categories_planned) == set(PERSONAL_FINANCE_CATEGORIES)
    assert all(v == 0.0 for v in b.categories_planned.values())


def test_create_budget_with_custom_planned(manager):
    b = manager.create_budget(
        "2026-11", MonthlyBudget.TYPE_HOME_KITCHEN, 100000,
        categories_planned={"Grocery": 20000, "Rent": 30000})
    assert b.categories_planned["Grocery"] == 20000
    assert b.categories_planned["Rent"] == 30000
    assert b.total_planned() == 50000


def test_create_budget_duplicate_month_and_type_raises(manager, budget):
    with pytest.raises(ValueError):
        manager.create_budget(
            "2026-11", MonthlyBudget.TYPE_HOME_KITCHEN, 50000)


def test_create_budget_same_month_different_type_ok(manager, budget):
    other = manager.create_budget(
        "2026-11", MonthlyBudget.TYPE_PERSONAL_FINANCE, 50000)
    assert other.budget_id != budget.budget_id
    assert len(manager.list_budgets()) == 2


@pytest.mark.parametrize("bad_month", ["2026-13", "2026-00", "11-2026", "", "2026-1"])
def test_create_budget_invalid_month_raises(manager, bad_month):
    with pytest.raises(ValueError):
        manager.create_budget(
            bad_month, MonthlyBudget.TYPE_HOME_KITCHEN, 100000)


def test_create_budget_invalid_type_raises(manager):
    with pytest.raises(ValueError):
        manager.create_budget("2026-11", "Business", 100000)


@pytest.mark.parametrize("bad_total", [0, -100, -0.01])
def test_create_budget_non_positive_total_raises(manager, bad_total):
    with pytest.raises(ValueError):
        manager.create_budget(
            "2026-11", MonthlyBudget.TYPE_HOME_KITCHEN, bad_total)


def test_get_budget_and_list_budgets(manager, budget):
    assert manager.get_budget(budget.budget_id) is budget
    assert budget in manager.list_budgets()
    assert len(manager.list_budgets()) == 1


def test_get_budget_unknown_returns_none(manager):
    assert manager.get_budget("no-such-id") is None


# -- categories ------------------------------------------------------------

def test_add_category(manager, budget):
    manager.add_category(budget, "Pet Food", planned=5000)
    assert budget.categories_planned["Pet Food"] == 5000
    assert budget.total_planned() == 5000


def test_add_category_defaults_planned_zero(manager, budget):
    manager.add_category(budget, "Pet Food")
    assert budget.categories_planned["Pet Food"] == 0.0


def test_add_category_duplicate_raises(manager, budget):
    with pytest.raises(ValueError):
        manager.add_category(budget, "Grocery", planned=1000)


def test_update_category_renames_plan_and_expenses(manager, budget):
    manager.set_planned(budget, "Grocery", 20000)
    manager.add_expense(budget, "Grocery", "Shop", 5000, "2026-11-02")
    manager.update_category(budget, "Grocery", "Groceries")
    assert "Grocery" not in budget.categories_planned
    assert budget.categories_planned["Groceries"] == 20000
    assert budget.expenses[0].category == "Groceries"
    assert budget.category_actual("Groceries") == 5000
    assert budget.category_actual("Grocery") == 0


def test_remove_category_removes_plan_only(manager, budget):
    manager.set_planned(budget, "Grocery", 20000)
    manager.add_expense(budget, "Grocery", "Shop", 5000, "2026-11-02")
    manager.remove_category(budget, "Grocery")
    assert "Grocery" not in budget.categories_planned
    # The expense itself is untouched: only the planned entry is removed.
    assert len(budget.expenses) == 1
    assert budget.expenses[0].category == "Grocery"
    assert budget.category_actual("Grocery") == 5000


def test_set_planned_updates_total(manager, budget):
    manager.set_planned(budget, "Grocery", 20000)
    manager.set_planned(budget, "Rent", 30000)
    assert budget.total_planned() == 50000
    assert budget.unallocated_amount() == 50000


def test_set_planned_missing_category_raises(manager, budget):
    with pytest.raises(ValueError):
        manager.set_planned(budget, "No Such Category", 1000)


def test_set_planned_exceeds_total_raises(manager, budget):
    with pytest.raises(ValueError):
        manager.set_planned(budget, "Grocery", 100001)


def test_set_planned_cumulative_exceeds_total_raises(manager, budget):
    manager.set_planned(budget, "Grocery", 60000)
    with pytest.raises(ValueError):
        manager.set_planned(budget, "Rent", 50000)
    # The failed update did not change anything.
    assert budget.categories_planned["Rent"] == 0.0
    assert budget.total_planned() == 60000


# -- expenses --------------------------------------------------------------

def test_add_expense_returns_expense_and_updates_totals(manager, budget):
    expense = manager.add_expense(
        budget, "Grocery", "Weekly shop", 2500, "2026-11-05")
    assert isinstance(expense, Expense)
    assert expense.expense_id
    assert expense.category == "Grocery"
    assert expense.description == "Weekly shop"
    assert expense.amount == 2500
    assert expense.date == "2026-11-05"
    assert expense in budget.expenses
    assert budget.total_actual() == 2500
    assert budget.remaining_balance() == 97500


def test_add_expense_defaults_date_to_today(manager, budget):
    expense = manager.add_expense(budget, "Grocery", "Shop", 100)
    assert expense.date == date.today().isoformat()


def test_add_expense_unknown_category_auto_added(manager, budget):
    expense = manager.add_expense(
        budget, "Pet Food", "Cat food", 1500, "2026-11-03")
    assert expense.category == "Pet Food"
    assert budget.categories_planned["Pet Food"] == 0.0
    assert budget.category_actual("Pet Food") == 1500


def test_add_expense_negative_amount_raises(manager, budget):
    with pytest.raises(ValueError):
        manager.add_expense(budget, "Grocery", "Shop", -100)
    assert budget.expenses == []


def test_add_expense_zero_amount_allowed(manager, budget):
    expense = manager.add_expense(budget, "Grocery", "Free sample", 0)
    assert expense.amount == 0
    assert budget.total_actual() == 0


def test_two_added_expenses_have_different_ids(manager, budget):
    first = manager.add_expense(budget, "Grocery", "One", 100)
    second = manager.add_expense(budget, "Grocery", "Two", 200)
    assert first.expense_id != second.expense_id


def test_update_expense_changes_amount_and_description(manager, budget):
    expense = manager.add_expense(
        budget, "Grocery", "Shop", 1000, "2026-11-02")
    updated = manager.update_expense(
        budget, expense.expense_id, amount=1500, description="Big shop")
    assert isinstance(updated, Expense)
    assert updated.expense_id == expense.expense_id
    assert updated.amount == 1500
    assert updated.description == "Big shop"
    assert updated.date == "2026-11-02"
    assert budget.total_actual() == 1500


def test_update_expense_can_change_category(manager, budget):
    expense = manager.add_expense(budget, "Grocery", "Shop", 1000)
    manager.update_expense(budget, expense.expense_id, category="Rent")
    assert budget.expenses[0].category == "Rent"
    assert budget.category_actual("Grocery") == 0
    assert budget.category_actual("Rent") == 1000


def test_update_expense_missing_id_raises(manager, budget):
    with pytest.raises(ValueError):
        manager.update_expense(budget, "no-such-id", amount=100)


def test_delete_expense_true_then_false(manager, budget):
    expense = manager.add_expense(budget, "Grocery", "Shop", 1000)
    assert manager.delete_expense(budget, expense.expense_id) is True
    assert budget.expenses == []
    assert budget.total_actual() == 0
    assert manager.delete_expense(budget, expense.expense_id) is False


def test_delete_expense_unknown_returns_false(manager, budget):
    assert manager.delete_expense(budget, "no-such-id") is False


# -- totals / summaries ------------------------------------------------------

def test_empty_expenses_totals_are_zero(manager, budget):
    assert budget.total_actual() == 0
    assert budget.remaining_balance() == 100000
    assert budget.savings() == 100000
    assert budget.savings_percentage() == 100.0
    assert budget.overspending_categories() == []
    assert budget.category_actual("Grocery") == 0


def test_totals_savings_and_percentage_math(manager):
    b = _planned_budget(manager)
    assert b.total_planned() == 40000
    assert b.total_actual() == 37000
    assert b.remaining_balance() == 63000
    assert b.savings() == 63000
    assert b.savings_percentage() == pytest.approx(63.0)
    assert b.unallocated_amount() == 60000


def test_overspending_categories(manager):
    b = _planned_budget(manager)
    # Electricity: planned 10000, actual 12000 -> overspent.
    # Grocery: planned 30000, actual 25000 -> fine.
    assert b.overspending_categories() == ["Electricity"]


def test_category_difference_values(manager):
    b = _planned_budget(manager)
    assert b.category_difference("Grocery") == 5000
    assert b.category_difference("Electricity") == -2000
    assert b.category_difference("Rent") == 0.0


def test_category_summary_rows(manager):
    b = _planned_budget(manager)
    summary = {row["category"]: row for row in b.category_summary()}
    assert summary["Grocery"] == {
        "category": "Grocery", "planned": 30000,
        "actual": 25000, "difference": 5000}
    assert summary["Electricity"] == {
        "category": "Electricity", "planned": 10000,
        "actual": 12000, "difference": -2000}
    assert set(summary) >= set(HOME_KITCHEN_CATEGORIES)
    for row in b.category_summary():
        assert set(row) == {"category", "planned", "actual", "difference"}


def test_expense_totals_by_category_counter(manager):
    b = _planned_budget(manager)
    totals = manager.expense_totals_by_category(b)
    assert isinstance(totals, Counter)
    assert totals["Grocery"] == 25000
    assert totals["Electricity"] == 12000
    assert totals["Rent"] == 0
    assert sum(totals.values()) == 37000


def test_expenses_grouped_by_category(manager):
    b = _planned_budget(manager)
    manager.add_expense(b, "Grocery", "More", 1000, "2026-11-07")
    grouped = manager.expenses_grouped_by_category(b)
    assert isinstance(grouped, defaultdict)
    assert len(grouped["Grocery"]) == 2
    assert len(grouped["Electricity"]) == 1
    assert all(isinstance(e, Expense) for e in grouped["Grocery"])
    assert {e.description for e in grouped["Grocery"]} == {
        "Weekly shop", "More"}


def test_monthly_summary_values(manager):
    b = _planned_budget(manager)
    summary = manager.monthly_summary(b)
    assert summary.month == "2026-11"
    assert summary.budget_type == MonthlyBudget.TYPE_HOME_KITCHEN
    assert summary.total_amount == 100000
    assert summary.total_planned == 40000
    assert summary.total_actual == 37000
    assert summary.remaining == 63000
    assert summary.savings == 63000
    assert summary.savings_percentage == pytest.approx(63.0)


def test_monthly_summary_empty_budget(manager, budget):
    summary = manager.monthly_summary(budget)
    assert summary.total_planned == 0
    assert summary.total_actual == 0
    assert summary.remaining == 100000
    assert summary.savings_percentage == 100.0


def test_recent_activity_non_empty_after_actions(manager, budget):
    assert isinstance(manager.get_recent_activity(), list)
    manager.add_expense(budget, "Grocery", "Shop", 1000, "2026-11-02")
    activity = manager.get_recent_activity()
    assert isinstance(activity, list)
    assert len(activity) >= 1


# -- delete_budget -----------------------------------------------------------

def test_delete_budget_removes_it(manager, budget, data_manager):
    assert manager.delete_budget(budget.budget_id) is True
    assert manager.get_budget(budget.budget_id) is None
    assert manager.list_budgets() == []
    assert data_manager.load_budgets() == []


def test_delete_budget_unknown_returns_false(manager):
    assert manager.delete_budget("no-such-id") is False


def test_budgets_persist_through_data_manager(manager, budget, data_manager):
    manager.add_expense(budget, "Grocery", "Shop", 1000, "2026-11-02")
    saved = data_manager.load_budgets()
    assert len(saved) == 1
    assert saved[0].budget_id == budget.budget_id
    assert saved[0].total_actual() == 1000
