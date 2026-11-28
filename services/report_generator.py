"""Report data builder for the Smart Life Planner.

ReportGenerator turns a TripPlan or a MonthlyBudget into the plain dict
that the PDF generator renders, and keeps the index of generated reports
(data/reports.json) up to date.
"""

import secrets
from datetime import datetime


class ReportGenerator:
    """Build report data dicts and record them in the reports index."""

    def __init__(self, data_manager, developer: dict):
        self.data_manager = data_manager
        self.developer = dict(developer)

    # -- ids ----------------------------------------------------------------
    def new_report_id(self, kind):
        """A report id like SLP-TRIP-20261127-A3F9 (unique per call)."""
        if kind not in ("trip", "budget"):
            raise ValueError(f"Report kind must be 'trip' or 'budget', "
                             f"got {kind!r}.")
        stamp = datetime.now().strftime("%Y%m%d")
        suffix = "".join(secrets.choice("0123456789ABCDEF")
                         for _ in range(4))
        return f"SLP-{kind.upper()}-{stamp}-{suffix}"

    # -- report data --------------------------------------------------------
    def trip_report_data(self, plan):
        """The data dict for a Pakistan trip plan report."""
        return {
            "report_id": self.new_report_id("trip"),
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "app_name": self.developer.get("app_name")
                        or "Smart Life Planner",
            "report_title": "Pakistan Trip Plan",
            "destination": plan.destination_name,
            "departure_city": plan.departure_city,
            "travellers": plan.travellers,
            "days": plan.days,
            "nights": plan.nights,
            "travel_category": plan.travel_category,
            "transport_preference": plan.transport_preference,
            "accommodation_preference": plan.accommodation_preference,
            "breakdown": dict(plan.cost_breakdown),
            "total": plan.total_cost,
            "cost_per_person": plan.cost_per_person,
            "budget": plan.budget,
            "remaining": plan.remaining_budget,
            "shortage": max(0.0, plan.total_cost - plan.budget),
            "feasibility": plan.feasibility,
            "itinerary": list(plan.itinerary),
            "developer": dict(self.developer),
        }

    def budget_report_data(self, budget, summary):
        """The data dict for a monthly financial report."""
        return {
            "report_id": self.new_report_id("budget"),
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "app_name": self.developer.get("app_name")
                        or "Smart Life Planner",
            "report_title": "Monthly Financial Report",
            "month": budget.month,
            "budget_type": budget.budget_type,
            "total_amount": budget.total_amount,
            "categories": budget.category_summary(),
            "total_planned": summary.total_planned,
            "total_actual": summary.total_actual,
            "remaining_balance": summary.remaining,
            "savings": summary.savings,
            "savings_percentage": summary.savings_percentage,
            "overspending_categories": budget.overspending_categories(),
            "unallocated_amount": budget.unallocated_amount(),
            "developer": dict(self.developer),
        }

    # -- reports index ------------------------------------------------------
    def record_report(self, meta: dict):
        """Append a report reference to the reports index and return it."""
        reports = self.data_manager.load_reports()
        reports.append(meta)
        self.data_manager.save_reports(reports)
        return meta

    def list_reports(self):
        """All recorded report references."""
        return self.data_manager.load_reports()
