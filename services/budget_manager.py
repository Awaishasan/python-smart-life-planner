"""Budget management service for the Monthly Budget Manager.

BudgetManager is the service layer between the menu and the stored
MonthlyBudget objects: it validates input, enforces the rules (no
duplicate month/type budgets, planned totals never above the budget
total), keeps a short log of recent actions, and persists every change.
"""

from collections import Counter, defaultdict, deque, namedtuple
from datetime import date as _date

from models.budget import (
    BUDGET_SUBCLASSES,
    HomeKitchenBudget,
    MonthlyBudget,
    PersonalFinanceBudget,
)
from models.expense import Expense
from utils.validators import (
    validate_amount,
    validate_month,
    validate_non_empty_text,
    validate_positive_number,
)

# Kept as module constants for callers/tests; the lists live on the
# budget subclasses (HomeKitchenBudget / PersonalFinanceBudget).
HOME_KITCHEN_CATEGORIES = list(HomeKitchenBudget.DEFAULT_CATEGORIES)

PERSONAL_FINANCE_CATEGORIES = list(PersonalFinanceBudget.DEFAULT_CATEGORIES)

# Categories offered by default for each budget type.
DEFAULT_CATEGORIES = {
    MonthlyBudget.TYPE_HOME_KITCHEN: HOME_KITCHEN_CATEGORIES,
    MonthlyBudget.TYPE_PERSONAL_FINANCE: PERSONAL_FINANCE_CATEGORIES,
}

MonthlySummary = namedtuple("MonthlySummary", [
    "month",
    "budget_type",
    "total_amount",
    "total_planned",
    "total_actual",
    "remaining",
    "savings",
    "savings_percentage",
])


class BudgetManager:
    """Create and manage monthly budgets, their categories and expenses."""

    def __init__(self, data_manager):
        self.data_manager = data_manager
        self.budgets = list(data_manager.load_budgets())
        # Short, human-readable log of the latest actions (newest last).
        self.recent_activity = deque(maxlen=20)

    # -- internal helpers ---------------------------------------------------
    def _persist(self):
        """Save all budgets through the data manager."""
        self.data_manager.save_budgets(self.budgets)

    def _log(self, message):
        """Record one human-readable action in the recent-activity log."""
        self.recent_activity.append(message)

    # -- budgets ------------------------------------------------------------
    def create_budget(self, month, budget_type, total_amount,
                      categories_planned=None):
        """Create a budget for a month/type pair that does not exist yet."""
        month = validate_month(month)
        if budget_type not in MonthlyBudget.TYPES:
            raise ValueError(
                f"Budget type must be one of: "
                f"{', '.join(MonthlyBudget.TYPES)}, got {budget_type!r}.")
        total_amount = validate_positive_number(total_amount, "total_amount")
        for existing in self.budgets:
            if existing.month == month and existing.budget_type == budget_type:
                raise ValueError(
                    f"A {budget_type} budget for {month} already exists.")
        if categories_planned is None:
            categories_planned = {
                category: 0.0
                for category in DEFAULT_CATEGORIES[budget_type]
            }
        budget_class = BUDGET_SUBCLASSES.get(budget_type, MonthlyBudget)
        budget = budget_class.new(month, budget_type, total_amount,
                                  categories_planned)
        self.budgets.append(budget)
        self._persist()
        self._log(f"Created {budget_type} budget for {month} "
                  f"({budget.total_amount:,.0f} PKR).")
        return budget

    def get_budget(self, budget_id):
        """The budget with this id, or None when there is no such budget."""
        for budget in self.budgets:
            if budget.budget_id == budget_id:
                return budget
        return None

    def list_budgets(self):
        """A copy of the list of all budgets."""
        return list(self.budgets)

    def delete_budget(self, budget_id):
        """Delete a budget; True when deleted, False when not found."""
        budget = self.get_budget(budget_id)
        if budget is None:
            return False
        self.budgets.remove(budget)
        self._persist()
        self._log(f"Deleted {budget.budget_type} budget for {budget.month}.")
        return True

    # -- categories ---------------------------------------------------------
    def add_category(self, budget, category, planned=0.0):
        """Add a planned category to a budget."""
        category = validate_non_empty_text(category, "category")
        if category in budget.categories_planned:
            raise ValueError(
                f"Category {category!r} already exists in this budget.")
        planned = validate_amount(planned, "planned amount")
        budget.categories_planned[category] = planned
        self._persist()
        self._log(f"Added category {category!r} to the "
                  f"{budget.budget_type} budget for {budget.month}.")

    def update_category(self, budget, old_name, new_name):
        """Rename a category, re-labelling its expenses too."""
        if old_name not in budget.categories_planned:
            raise ValueError(f"Category {old_name!r} does not exist.")
        new_name = validate_non_empty_text(new_name, "new category name")
        if new_name != old_name and new_name in budget.categories_planned:
            raise ValueError(
                f"Category {new_name!r} already exists in this budget.")
        if new_name == old_name:
            return
        planned = budget.categories_planned.pop(old_name)
        budget.categories_planned[new_name] = planned
        for expense in budget.expenses:
            if expense.category == old_name:
                expense.category = new_name
        self._persist()
        self._log(f"Renamed category {old_name!r} to {new_name!r} in the "
                  f"{budget.budget_type} budget for {budget.month}.")

    def remove_category(self, budget, category):
        """Remove only the planned entry; expenses keep their label."""
        if category not in budget.categories_planned:
            raise ValueError(f"Category {category!r} does not exist.")
        del budget.categories_planned[category]
        self._persist()
        self._log(f"Removed category {category!r} from the "
                  f"{budget.budget_type} budget for {budget.month} "
                  f"(expenses keep the category label).")

    def set_planned(self, budget, category, amount):
        """Set the planned amount for an existing category."""
        if category not in budget.categories_planned:
            raise ValueError(
                f"Category {category!r} does not exist. "
                f"Use add_category first.")
        amount = validate_amount(amount, "planned amount")
        new_total = (budget.total_planned()
                     - budget.categories_planned[category] + amount)
        if new_total > budget.total_amount:
            raise ValueError(
                f"Total planned ({new_total:,.0f}) would exceed the budget "
                f"total ({budget.total_amount:,.0f}).")
        budget.categories_planned[category] = amount
        self._persist()
        self._log(f"Set planned amount for {category!r} to "
                  f"{amount:,.0f} PKR in the {budget.month} budget.")

    # -- expenses -----------------------------------------------------------
    def _ensure_category(self, budget, category):
        """Auto-add an unknown category with a planned amount of 0.0."""
        if category not in budget.categories_planned:
            budget.categories_planned[category] = 0.0
            self._log(f"Auto-added custom category {category!r} "
                      f"(planned 0.0) to the {budget.month} budget.")

    def add_expense(self, budget, category, description, amount, date=None):
        """Record an actual expense (overspending is allowed, not blocked)."""
        category = validate_non_empty_text(category, "category")
        amount = validate_amount(amount, "amount")
        description = validate_non_empty_text(description, "description")
        # Expense defaults date to None, which its own __init__ cannot
        # handle (the parameter shadows the datetime.date import), so
        # default to today here.
        if date is None:
            date = _date.today().isoformat()
        self._ensure_category(budget, category)
        expense = Expense.new(category, description, amount, date)
        budget.expenses.append(expense)
        self._persist()
        self._log(f"Added expense {amount:,.0f} PKR ({category}) "
                  f"to the {budget.month} budget.")
        return expense

    def update_expense(self, budget, expense_id, category=None,
                       description=None, amount=None, date=None):
        """Update only the given fields of an expense."""
        expense = None
        for candidate in budget.expenses:
            if candidate.expense_id == expense_id:
                expense = candidate
                break
        if expense is None:
            raise ValueError(f"No expense with id {expense_id!r}.")
        if category is not None:
            category = validate_non_empty_text(category, "category")
            self._ensure_category(budget, category)
            expense.category = category
        if description is not None:
            expense.description = validate_non_empty_text(
                description, "description")
        if amount is not None:
            expense.amount = validate_amount(amount, "amount")
        if date is not None:
            expense.date = date
        self._persist()
        self._log(f"Updated expense {expense_id} in the "
                  f"{budget.month} budget.")
        return expense

    def delete_expense(self, budget, expense_id):
        """Delete an expense; True when deleted, False when not found."""
        for expense in budget.expenses:
            if expense.expense_id == expense_id:
                budget.expenses.remove(expense)
                self._persist()
                self._log(f"Deleted expense {expense_id} from the "
                          f"{budget.month} budget.")
                return True
        return False

    # -- views --------------------------------------------------------------
    def expense_totals_by_category(self, budget):
        """Counter mapping each category to its total actual spending."""
        totals = Counter()
        for expense in budget.expenses:
            totals[expense.category] += expense.amount
        return totals

    def expenses_grouped_by_category(self, budget):
        """defaultdict mapping each category to its list of expenses."""
        grouped = defaultdict(list)
        for expense in budget.expenses:
            grouped[expense.category].append(expense)
        return grouped

    def get_recent_activity(self):
        """The recent-activity log as a list (oldest first)."""
        return list(self.recent_activity)

    def monthly_summary(self, budget):
        """A MonthlySummary snapshot of the budget's totals."""
        return MonthlySummary(
            month=budget.month,
            budget_type=budget.budget_type,
            total_amount=budget.total_amount,
            total_planned=budget.total_planned(),
            total_actual=budget.total_actual(),
            remaining=budget.remaining_balance(),
            savings=budget.savings(),
            savings_percentage=budget.savings_percentage(),
        )
