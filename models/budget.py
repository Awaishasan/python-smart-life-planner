"""MonthlyBudget model for the Monthly Budget Manager.

A MonthlyBudget holds one month of money: the total amount, the planned
amount per category, and the actual Expense records. All totals are derived
from those three pieces of data, so they can never drift out of sync.
"""

import uuid
from datetime import datetime

from models.expense import Expense


class MonthlyBudget:
    """One month's budget: type, total, planned amounts, actual expenses."""

    TYPE_HOME_KITCHEN = "Home & Kitchen"
    TYPE_PERSONAL_FINANCE = "Personal Finance"
    TYPES = (TYPE_HOME_KITCHEN, TYPE_PERSONAL_FINANCE)

    def __init__(self, budget_id, month, budget_type, total_amount,
                 categories_planned=None, expenses=None, created_at=None):
        self.budget_id = budget_id
        self.month = month  # "YYYY-MM"
        self.budget_type = budget_type
        self.total_amount = float(total_amount)
        self.categories_planned = dict(categories_planned or {})
        self.expenses = list(expenses or [])
        self.created_at = created_at or datetime.now().isoformat(timespec="seconds")

    @classmethod
    def new(cls, month, budget_type, total_amount, categories_planned=None):
        """Create a budget with a fresh unique id."""
        return cls(uuid.uuid4().hex[:12], month, budget_type, total_amount,
                   categories_planned)

    @classmethod
    def from_dict(cls, data):
        """Rebuild a MonthlyBudget from its stored JSON record.

        Called on the base class, the stored budget_type picks the
        right subclass (HomeKitchenBudget / PersonalFinanceBudget),
        so a saved budget comes back as the kind it was created as.
        """
        if cls is MonthlyBudget:
            subtype = BUDGET_SUBCLASSES.get(data.get("budget_type"))
            if subtype is not None:
                cls = subtype
        return cls(
            budget_id=data["budget_id"],
            month=data["month"],
            budget_type=data["budget_type"],
            total_amount=data["total_amount"],
            categories_planned=data.get("categories_planned", {}),
            expenses=[Expense.from_dict(e) for e in data.get("expenses", [])],
            created_at=data.get("created_at"),
        )

    def to_dict(self):
        """Serialise to the JSON record format."""
        return {
            "budget_id": self.budget_id,
            "month": self.month,
            "budget_type": self.budget_type,
            "total_amount": self.total_amount,
            "categories_planned": dict(self.categories_planned),
            "expenses": [e.to_dict() for e in self.expenses],
            "created_at": self.created_at,
        }

    # -- totals (all derived, never stored) --------------------------------
    def total_planned(self):
        """Sum of the planned amounts of all categories."""
        return sum(self.categories_planned.values())

    def total_actual(self):
        """Sum of all recorded actual expenses."""
        return sum(e.amount for e in self.expenses)

    def remaining_balance(self):
        """Money left: total amount minus actual spending."""
        return self.total_amount - self.total_actual()

    def savings(self):
        """Money saved this month (negative when overspent overall)."""
        return self.remaining_balance()

    def savings_percentage(self):
        """Savings as a percentage of the total amount (0 when total is 0)."""
        if self.total_amount <= 0:
            return 0.0
        return (self.savings() / self.total_amount) * 100

    def unallocated_amount(self):
        """Total amount not assigned to any category plan."""
        return self.total_amount - self.total_planned()

    # -- category views -----------------------------------------------------
    def category_actual(self, category):
        """Actual spending in one category."""
        return sum(e.amount for e in self.expenses if e.category == category)

    def category_difference(self, category):
        """Planned minus actual for one category (negative = overspent)."""
        return self.categories_planned.get(category, 0.0) - self.category_actual(category)

    def overspending_categories(self):
        """Categories where actual spending passed the planned amount."""
        return [c for c in self.categories_planned
                if self.category_actual(c) > self.categories_planned[c]]

    def category_summary(self):
        """One row per category: planned, actual, difference.

        Categories that only appear in expenses (no plan) are included
        with a planned amount of 0.
        """
        names = list(self.categories_planned)
        for e in self.expenses:
            if e.category not in names:
                names.append(e.category)
        return [{
            "category": name,
            "planned": self.categories_planned.get(name, 0.0),
            "actual": self.category_actual(name),
            "difference": self.category_difference(name),
        } for name in names]

    def __repr__(self):
        return (f"MonthlyBudget(month={self.month!r}, type={self.budget_type!r}, "
                f"total={self.total_amount!r})")


class HomeKitchenBudget(MonthlyBudget):
    """A Home & Kitchen monthly budget.

    Inherits every behaviour from MonthlyBudget; only the default
    categories differ from the Personal Finance kind.
    """

    DEFAULT_CATEGORIES = [
        "Grocery",
        "Electricity",
        "Gas",
        "Water",
        "Internet",
        "Rent",
        "Kitchen Supplies",
        "Medical",
        "Transportation",
        "Emergency Savings",
        "Other",
    ]


class PersonalFinanceBudget(MonthlyBudget):
    """A Personal Finance monthly budget (same behaviour, other categories)."""

    DEFAULT_CATEGORIES = [
        "Cosmetics / Personal Care",
        "Fitness / Gym",
        "Health / Medical",
        "Shopping",
        "Clothing",
        "Food / Restaurants",
        "Transportation",
        "Education",
        "Entertainment",
        "Investments / Savings",
        "Other",
    ]


# budget_type -> the MonthlyBudget subclass used for that kind of budget.
BUDGET_SUBCLASSES = {
    MonthlyBudget.TYPE_HOME_KITCHEN: HomeKitchenBudget,
    MonthlyBudget.TYPE_PERSONAL_FINANCE: PersonalFinanceBudget,
}
