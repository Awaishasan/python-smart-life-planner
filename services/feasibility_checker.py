"""Feasibility checker for the Pakistan Trip Planner.

FeasibilityChecker compares a trip's total cost against the user's
budget and reports the verdict, the money left over and any shortfall.
All money is in PKR.
"""


class FeasibilityChecker:
    """Judge whether a trip's total cost fits inside a budget."""

    def check(self, total_cost, budget):
        """Return the feasibility verdict for a total cost and budget.

        "Within Budget" when the total is under the budget,
        "Exactly Within Budget" when it equals the budget, and
        "Over Budget" when it exceeds the budget.
        """
        total_cost = float(total_cost)
        budget = float(budget)
        if total_cost < budget:
            return "Within Budget"
        if total_cost == budget:
            return "Exactly Within Budget"
        return "Over Budget"

    def remaining(self, total_cost, budget):
        """Money left from the budget (negative when over budget)."""
        return float(budget) - float(total_cost)

    def shortage(self, total_cost, budget):
        """Extra money needed (0.0 when the trip fits the budget)."""
        return max(0.0, float(total_cost) - float(budget))
