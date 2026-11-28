"""Expense model for the Monthly Budget Manager.

One Expense is one actual spending record inside a monthly budget. The
planned amount for a category lives on the MonthlyBudget, not on the expense.
"""

import uuid
from datetime import date as _date


class Expense:
    """A single actual expense: category, description, amount and date."""

    def __init__(self, expense_id, category, description, amount, date=None):
        self.expense_id = expense_id
        self.category = category
        self.description = description
        self.amount = float(amount)
        self.date = date or _date.today().isoformat()

    @classmethod
    def new(cls, category, description, amount, date=None):
        """Create an expense with a fresh unique id."""
        return cls(uuid.uuid4().hex[:12], category, description, amount, date)

    @classmethod
    def from_dict(cls, data):
        """Rebuild an Expense from its stored JSON record."""
        return cls(
            expense_id=data["expense_id"],
            category=data["category"],
            description=data.get("description", ""),
            amount=data["amount"],
            date=data.get("date"),
        )

    def to_dict(self):
        """Serialise to the JSON record format."""
        return {
            "expense_id": self.expense_id,
            "category": self.category,
            "description": self.description,
            "amount": self.amount,
            "date": self.date,
        }

    def __repr__(self):
        return (f"Expense(id={self.expense_id!r}, category={self.category!r}, "
                f"amount={self.amount!r})")
