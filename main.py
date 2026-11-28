"""Smart Life Planner - menu-driven command line app.

Two modules:
  1. Pakistan Trip Planner - plan a trip inside a PKR budget, with
     feasibility checks, cheaper alternatives and a PDF report.
  2. Monthly Budget Manager - plan a month of spending by category,
     record actual expenses and get a monthly financial report (PDF).

Run:  python main.py
Exit: choose 5, or press Ctrl+C / Ctrl+D at any prompt.

All costs are estimates in PKR, not guaranteed prices.
"""

import sys
from pathlib import Path

# Make sure the project root is importable when run as `python main.py`
# from anywhere.
sys.path.insert(0, str(Path(__file__).resolve().parent))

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
from utils.validators import (
    parse_float_input,
    parse_int_input,
    validate_amount,
    validate_choice,
    validate_days,
    validate_month,
    validate_nights,
    validate_non_empty_text,
    validate_positive_number,
    validate_travellers,
)

# ---------------------------------------------------------------------------
# Small input helpers. Every helper returns None on EOF (Ctrl+D), which the
# caller treats as "go back" (or "exit" on the main menu). Invalid input
# prints a clear message and asks again instead of crashing.
# ---------------------------------------------------------------------------


def _read(prompt):
    """Read one line; None on EOF."""
    try:
        return input(prompt)
    except EOFError:
        print()
        return None


def ask_text(prompt, field="value"):
    """Ask for non-empty text."""
    while True:
        raw = _read(prompt)
        if raw is None:
            return None
        try:
            return validate_non_empty_text(raw, field)
        except ValueError as exc:
            print(f"  !! {exc}")


def ask_float(prompt, field="value", validator=validate_positive_number):
    """Ask for a number, validated by the given validator function."""
    while True:
        raw = _read(prompt)
        if raw is None:
            return None
        try:
            value = parse_float_input(raw, field)
            return validator(value, field)
        except ValueError as exc:
            print(f"  !! {exc}")


def ask_int(prompt, field="value", validator=None):
    """Ask for a whole number, optionally validated."""
    while True:
        raw = _read(prompt)
        if raw is None:
            return None
        try:
            value = parse_int_input(raw, field)
            return validator(value) if validator else value
        except ValueError as exc:
            print(f"  !! {exc}")


def ask_option(prompt, options):
    """Ask the user to pick one option, by number or by name.

    Returns the chosen option string, or None on EOF.
    """
    print(prompt)
    for index, option in enumerate(options, start=1):
        print(f"  {index}. {option}")
    while True:
        raw = _read("Your choice: ")
        if raw is None:
            return None
        raw = raw.strip()
        if raw.isdigit():
            number = int(raw)
            if 1 <= number <= len(options):
                return options[number - 1]
            print(f"  !! Please enter a number from 1 to {len(options)}.")
            continue
        try:
            return validate_choice(raw, options)
        except ValueError:
            print("  !! Invalid choice. Enter a number or one of: "
                  + ", ".join(options) + ".")


def ask_yes_no(prompt):
    """Ask a yes/no question; returns True/False, or None on EOF."""
    while True:
        raw = _read(prompt + " (y/n): ")
        if raw is None:
            return None
        answer = raw.strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("  !! Please answer y or n.")


def _banner(title):
    print()
    print("=" * 62)
    print(title)
    print("=" * 62)


# ---------------------------------------------------------------------------
# Trip display helpers
# ---------------------------------------------------------------------------


def print_breakdown(plan):
    """Print the full cost breakdown of a trip plan."""
    b = plan.cost_breakdown
    print()
    print(f"Destination: {plan.destination_name} ({plan.departure_city} -> "
          f"{plan.destination_name})")
    print(f"Travellers: {plan.travellers} | Days: {plan.days} | "
          f"Nights: {plan.nights} | Category: {plan.travel_category}")
    print(f"Transport: {plan.transport_preference} | "
          f"Accommodation: {plan.accommodation_preference}")
    print("-" * 62)
    for label, key in (("Transport", "transport"),
                       ("Accommodation", "accommodation"),
                       ("Food", "food"),
                       ("Activities", "activities"),
                       ("Miscellaneous", "misc")):
        print(f"  {label:<22} {format_pkr(b[key]):>15}")
    print(f"  {'Subtotal':<22} {format_pkr(b['subtotal']):>15}")
    print(f"  Emergency allowance "
          f"({b['emergency_allowance_pct']:.0f}%)"
          f"  {format_pkr(b['emergency_allowance']):>15}")
    print(f"  {'TOTAL ESTIMATED COST':<22} {format_pkr(b['total']):>15}")
    print("-" * 62)
    print(f"  Cost per person: {format_pkr(b['cost_per_person'])} | "
          f"Rooms needed: {b['rooms']}")
    print(f"  Budget: {format_pkr(plan.budget)}")
    if plan.remaining_budget >= 0:
        print(f"  Remaining budget: {format_pkr(plan.remaining_budget)}")
    else:
        print(f"  SHORTAGE: {format_pkr(-plan.remaining_budget)} over budget")
    print(f"  Feasibility: {plan.feasibility}")
    print("  Note: all costs are estimates, not guaranteed prices.")


def print_itinerary(plan):
    """Print the day-wise itinerary of a trip plan."""
    print()
    print(f"--- Day-wise Itinerary: {plan.destination_name} "
          f"({plan.days} days, {plan.nights} nights) ---")
    for day in plan.itinerary:
        print(f"Day {day['day']}: {day['title']}")
        for detail in day["details"]:
            print(f"  - {detail}")


def pick_destination(planner, category=None):
    """Let the user pick a destination (number or name); None on EOF."""
    destinations = planner.list_destinations(category)
    if not destinations:
        print("  !! No destinations found for that type.")
        return None
    print("Available destinations:")
    for index, dest in enumerate(destinations, start=1):
        print(f"  {index}. {dest.name} ({dest.region}, {dest.category})")
    while True:
        raw = _read("Choose a destination (number or name): ")
        if raw is None:
            return None
        raw = raw.strip()
        if raw.isdigit():
            number = int(raw)
            if 1 <= number <= len(destinations):
                return destinations[number - 1]
            print(f"  !! Please enter a number from 1 to "
                  f"{len(destinations)}.")
            continue
        found = planner.find_destination(raw)
        if found is not None:
            return found
        print(f"  !! Unknown destination {raw!r}. "
              "Enter a number or a name from the list.")


def save_or_update_plan(planner, plan):
    """Save a plan, replacing any earlier saved copy of the same plan.

    confirm_plan() always appends, so a plan that was already saved is
    removed first. This gives upsert behaviour: confirming twice never
    creates a duplicate record.
    """
    data_manager = planner.data_manager
    trips = [t for t in data_manager.load_trips()
             if t.created_at != plan.created_at]
    data_manager.save_trips(trips)
    return planner.confirm_plan(plan)


# ---------------------------------------------------------------------------
# Module 1: Pakistan Trip Planner
# ---------------------------------------------------------------------------


def trip_flow(planner, report_generator, pdf_generator):
    """Run the trip planner: build, adjust, confirm and report a trip."""
    _banner("Pakistan Trip Planner")
    print("Plan a trip inside your budget. Costs are estimates in PKR.")

    budget = ask_float("Enter your budget (PKR): ", "budget")
    if budget is None:
        return
    travellers = ask_int("Number of travellers (1-20): ", "travellers",
                         validate_travellers)
    if travellers is None:
        return
    dest_type = ask_option("Destination type:",
                           ["Mountains", "Historical Places",
                            "Lakes & Nature", "Any"])
    if dest_type is None:
        return
    category = None if dest_type == "Any" else dest_type
    destination = pick_destination(planner, category)
    if destination is None:
        return
    departure = ask_text("Departure city: ", "departure city")
    if departure is None:
        return
    days = ask_int("Number of days (1-30): ", "days", validate_days)
    if days is None:
        return
    nights = ask_int(f"Number of nights (0-{days}): ", "nights",
                     lambda v: validate_nights(v, days))
    if nights is None:
        return
    travel_category = ask_option("Travel category:",
                                 list(Destination.TRANSPORT_CATEGORIES))
    if travel_category is None:
        return
    transport = ask_option("Transport preference:",
                           list(Destination.TRANSPORT_CATEGORIES))
    if transport is None:
        return
    accommodation = ask_option("Accommodation preference:",
                               list(Destination.ACCOMMODATION_CATEGORIES))
    if accommodation is None:
        return

    try:
        plan = planner.create_plan(
            destination, departure, travellers, days, nights, budget,
            travel_category, transport, accommodation)
    except ValueError as exc:
        print(f"  !! Could not create the plan: {exc}")
        return

    print_breakdown(plan)
    print_itinerary(plan)

    # -- adjust / confirm loop: the plan is only saved on confirm --------
    while True:
        print()
        print("--- Trip options ---")
        print("  1. Modify the plan (budget, travellers, destination, "
              "days, nights, preferences)")
        print("  2. View cost breakdown")
        print("  3. View itinerary")
        print("  4. See cheaper alternatives"
              + (" (over budget!)" if plan.feasibility == "Over Budget"
                 else ""))
        print("  5. Confirm plan and save")
        print("  6. Back to main menu (without saving)")
        choice = _read("Your choice: ")
        if choice is None:
            return
        choice = choice.strip()

        if choice == "1":
            _modify_plan(planner, plan)
        elif choice == "2":
            print_breakdown(plan)
        elif choice == "3":
            print_itinerary(plan)
        elif choice == "4":
            _show_alternatives(planner, plan)
        elif choice == "5":
            plan = save_or_update_plan(planner, plan)
            print(f"\nPlan confirmed and saved. Status: {plan.status}.")
            _offer_trip_pdf(plan, report_generator, pdf_generator)
        elif choice == "6":
            if plan.status != TripPlan.STATUS_CONFIRMED:
                print("Back to main menu. The unconfirmed plan was "
                      "not saved.")
            return
        else:
            print("  !! Invalid choice. Please enter 1-6.")


def _modify_plan(planner, plan):
    """Change one thing about the plan, with review / confirm / cancel."""
    field = ask_option("What do you want to change?",
                       ["Budget", "Travellers", "Destination", "Days",
                        "Nights", "Travel category", "Transport preference",
                        "Accommodation preference", "Departure city"])
    if field is None:
        return
    changes = {}
    if field == "Budget":
        value = ask_float("New budget (PKR): ", "budget")
        if value is None:
            return
        changes["budget"] = value
    elif field == "Travellers":
        from utils.validators import validate_travellers
        value = ask_int("New number of travellers (1-20): ", "travellers",
                        validate_travellers)
        if value is None:
            return
        changes["travellers"] = value
    elif field == "Destination":
        dest = pick_destination(planner)
        if dest is None:
            return
        changes["destination_name"] = dest.name
    elif field == "Days":
        from utils.validators import validate_days
        value = ask_int("New number of days (1-30): ", "days",
                        validate_days)
        if value is None:
            return
        changes["days"] = value
        if plan.nights > value:
            print(f"  Nights reduced from {plan.nights} to {value} "
                  "so nights do not exceed days.")
            changes["nights"] = value
    elif field == "Nights":
        from utils.validators import validate_nights
        value = ask_int(f"New number of nights (0-{plan.days}): ",
                        "nights",
                        lambda v: validate_nights(v, plan.days))
        if value is None:
            return
        changes["nights"] = value
    elif field == "Travel category":
        value = ask_option("New travel category:",
                           list(Destination.TRANSPORT_CATEGORIES))
        if value is None:
            return
        changes["travel_category"] = value
    elif field == "Transport preference":
        value = ask_option("New transport preference:",
                           list(Destination.TRANSPORT_CATEGORIES))
        if value is None:
            return
        changes["transport_preference"] = value
    elif field == "Accommodation preference":
        value = ask_option("New accommodation preference:",
                           list(Destination.ACCOMMODATION_CATEGORIES))
        if value is None:
            return
        changes["accommodation_preference"] = value
    elif field == "Departure city":
        value = ask_text("New departure city: ", "departure city")
        if value is None:
            return
        changes["departure_city"] = value

    try:
        preview = planner.preview_changes(plan, **changes)
    except ValueError as exc:
        print(f"  !! That change is not valid: {exc}")
        return
    print("\n--- Preview of the changed plan ---")
    print_breakdown(preview)
    confirm = ask_yes_no("Confirm these changes?")
    if confirm is None:
        print("Change not confirmed. The plan is unchanged.")
        return
    if confirm:
        planner.confirm_changes(plan, preview)
        print("Changes confirmed and applied.")
    else:
        planner.cancel_changes(preview)
        print("Changes cancelled. The plan is unchanged.")


def _show_alternatives(planner, plan):
    """Show the optimiser's fitting alternatives and let one be applied."""
    destinations = planner.list_destinations()
    alternatives = planner.optimizer.suggest_alternatives(
        planner.find_destination(plan.destination_name),
        plan.travellers, plan.days, plan.nights, plan.budget,
        plan.travel_category, plan.transport_preference,
        plan.accommodation_preference, destinations)
    if not alternatives:
        print("No cheaper alternatives found. The trip already fits "
              "the budget, or nothing else fits either.")
        return
    print()
    print("--- Cheaper alternatives (all fit the budget) ---")
    for index, alt in enumerate(alternatives, start=1):
        print(f"  {index}. [{alt['type']}] {alt['description']} - "
              f"total {format_pkr(alt['total_cost'])}, remaining "
              f"{format_pkr(alt['remaining_budget'])}")
    raw = _read("Apply one (number), or press Enter to skip: ")
    if raw is None or raw.strip() == "":
        return
    if not raw.strip().isdigit():
        print("  !! Please enter a number.")
        return
    number = int(raw.strip())
    if not 1 <= number <= len(alternatives):
        print(f"  !! Please enter a number from 1 to {len(alternatives)}.")
        return
    alt = alternatives[number - 1]
    changes = {}
    if alt["type"] == "increase_budget":
        changes["budget"] = alt["required_budget"]
    else:
        changes = {
            "destination_name": alt["destination"],
            "travellers": alt["travellers"],
            "days": alt["days"],
            "nights": alt["nights"],
            "travel_category": alt["travel_category"],
            "transport_preference": alt["transport_preference"],
            "accommodation_preference": alt["accommodation_preference"],
        }
    try:
        preview = planner.preview_changes(plan, **changes)
    except ValueError as exc:
        print(f"  !! That alternative could not be applied: {exc}")
        return
    print("\n--- Preview of the alternative ---")
    print_breakdown(preview)
    confirm = ask_yes_no("Apply this alternative?")
    if confirm:
        planner.confirm_changes(plan, preview)
        print("Alternative applied.")
    else:
        planner.cancel_changes(preview)
        print("Alternative not applied. The plan is unchanged.")


def _offer_trip_pdf(plan, report_generator, pdf_generator):
    """Offer the PDF report. Only ever called for a confirmed plan."""
    if plan.status != TripPlan.STATUS_CONFIRMED:
        print("  !! A PDF can only be generated after the plan is "
              "confirmed.")
        return
    generate = ask_yes_no("Generate the PDF trip report?")
    if not generate:
        return
    report_data = report_generator.trip_report_data(plan)
    plan.report_id = report_data["report_id"]
    path = pdf_generator.generate_trip_pdf(report_data)
    report_generator.record_report({
        "report_id": report_data["report_id"],
        "kind": "trip",
        "title": f"Pakistan Trip Plan - {plan.destination_name}",
        "filename": Path(path).name,
        "created_at": report_data["generated_at"],
    })
    print(f"PDF saved: {path}")


# ---------------------------------------------------------------------------
# Module 2: Monthly Budget Manager
# ---------------------------------------------------------------------------


def budget_flow(budget_manager, report_generator, pdf_generator):
    """Run the monthly budget manager: pick/create a budget, manage it."""
    _banner("Monthly Budget Manager")
    while True:
        print()
        print("  1. Create a new monthly budget")
        print("  2. Open an existing monthly budget")
        print("  3. Back to main menu")
        choice = _read("Your choice: ")
        if choice is None:
            return
        choice = choice.strip()
        if choice == "1":
            budget = _create_budget(budget_manager)
            if budget is not None:
                _manage_budget(budget, budget_manager, report_generator,
                               pdf_generator)
        elif choice == "2":
            budget = _pick_budget(budget_manager)
            if budget is not None:
                _manage_budget(budget, budget_manager, report_generator,
                               pdf_generator)
        elif choice == "3":
            return
        else:
            print("  !! Invalid choice. Please enter 1-3.")


def _create_budget(budget_manager):
    """Ask for month, type and total; return the new budget or None."""
    month = None
    while month is None:
        raw = _read("Budget month (YYYY-MM, e.g. 2026-11): ")
        if raw is None:
            return None
        try:
            month = validate_month(raw)
        except ValueError as exc:
            print(f"  !! {exc}")
    budget_type = ask_option("Budget type:",
                             ["Home & Kitchen", "Personal Finance"])
    if budget_type is None:
        return None
    total = ask_float("Total monthly amount (PKR): ", "total amount")
    if total is None:
        return None
    try:
        budget = budget_manager.create_budget(month, budget_type, total)
    except ValueError as exc:
        print(f"  !! {exc}")
        return None
    print(f"Budget created for {month} ({budget_type}) - "
          f"{format_pkr(total)}.")
    return budget


def _pick_budget(budget_manager):
    """Let the user pick one of the saved budgets; None when none/back."""
    budgets = budget_manager.list_budgets()
    if not budgets:
        print("No monthly budgets saved yet. Create one first.")
        return None
    print("Saved budgets:")
    for index, budget in enumerate(budgets, start=1):
        print(f"  {index}. {budget.month} - {budget.budget_type} - "
              f"{format_pkr(budget.total_amount)}")
    while True:
        raw = _read("Choose a budget (number): ")
        if raw is None:
            return None
        if raw.strip().isdigit():
            number = int(raw.strip())
            if 1 <= number <= len(budgets):
                return budgets[number - 1]
        print(f"  !! Please enter a number from 1 to {len(budgets)}.")


def _print_budget_summary(budget, budget_manager):
    """Print totals, savings and overspending for one budget."""
    summary = budget_manager.monthly_summary(budget)
    print()
    print(f"--- {budget.month} | {budget.budget_type} ---")
    print(f"  Total amount:      {format_pkr(summary.total_amount)}")
    print(f"  Total planned:     {format_pkr(summary.total_planned)}")
    print(f"  Total actual:      {format_pkr(summary.total_actual)}")
    print(f"  Remaining balance: {format_pkr(summary.remaining)}")
    print(f"  Savings:           {format_pkr(summary.savings)} "
          f"({summary.savings_percentage:.1f}%)")
    print(f"  Unallocated:       {format_pkr(budget.unallocated_amount())}")
    overspending = budget.overspending_categories()
    if overspending:
        print("  Overspending in: " + ", ".join(overspending))
    else:
        print("  Overspending in: none")


def _print_category_table(budget):
    """Print the planned / actual / difference table for one budget."""
    print()
    print(f"--- Category-wise: {budget.month} ---")
    print(f"  {'Category':<28} {'Planned':>13} {'Actual':>13} "
          f"{'Difference':>13}")
    for row in budget.category_summary():
        print(f"  {row['category']:<28} "
              f"{format_pkr(row['planned']):>13} "
              f"{format_pkr(row['actual']):>13} "
              f"{format_pkr(row['difference']):>13}")


def _pick_category(budget, prompt="Category: "):
    """Pick a category from the budget's list (number or name)."""
    names = [row["category"] for row in budget.category_summary()]
    if not names:
        print("  !! No categories yet.")
        return None
    print("Categories:")
    for index, name in enumerate(names, start=1):
        print(f"  {index}. {name}")
    raw = _read(prompt)
    if raw is None:
        return None
    raw = raw.strip()
    if raw.isdigit():
        number = int(raw)
        if 1 <= number <= len(names):
            return names[number - 1]
        print(f"  !! Please enter a number from 1 to {len(names)}.")
        return None
    for name in names:
        if name.lower() == raw.lower():
            return name
    print(f"  !! Unknown category {raw!r}.")
    return None


def _pick_expense(budget):
    """Pick one expense by its id; None when none/invalid."""
    if not budget.expenses:
        print("No expenses recorded yet.")
        return None
    print("Expenses:")
    for expense in budget.expenses:
        print(f"  {expense.expense_id} | {expense.category} | "
              f"{expense.description} | {format_pkr(expense.amount)} | "
              f"{expense.date}")
    raw = _read("Expense id: ")
    if raw is None:
        return None
    for expense in budget.expenses:
        if expense.expense_id == raw.strip():
            return expense
    print(f"  !! No expense with id {raw.strip()!r}.")
    return None


def _manage_budget(budget, budget_manager, report_generator, pdf_generator):
    """The per-budget menu: categories, expenses, report, PDF."""
    while True:
        print()
        print(f"--- Budget: {budget.month} | {budget.budget_type} ---")
        print("  1. View summary")
        print("  2. View category-wise breakdown")
        print("  3. Add category")
        print("  4. Rename category")
        print("  5. Remove category")
        print("  6. Set planned amount")
        print("  7. Add expense")
        print("  8. Update expense")
        print("  9. Delete expense")
        print("  10. Monthly financial report")
        print("  11. Generate PDF report")
        print("  12. Back")
        choice = _read("Your choice: ")
        if choice is None:
            return
        choice = choice.strip()

        if choice == "1":
            _print_budget_summary(budget, budget_manager)
        elif choice == "2":
            _print_category_table(budget)
        elif choice == "3":
            name = ask_text("New category name: ", "category")
            if name is None:
                continue
            amount = ask_float("Planned amount (PKR, 0 if none): ",
                               "planned amount", validate_amount)
            if amount is None:
                continue
            try:
                budget_manager.add_category(budget, name, amount)
                print(f"Category {name!r} added.")
            except ValueError as exc:
                print(f"  !! {exc}")
        elif choice == "4":
            old = _pick_category(budget, "Rename which category? ")
            if old is None:
                continue
            new = ask_text("New name: ", "category")
            if new is None:
                continue
            try:
                budget_manager.update_category(budget, old, new)
                print(f"Category renamed to {new!r}.")
            except ValueError as exc:
                print(f"  !! {exc}")
        elif choice == "5":
            name = _pick_category(budget, "Remove which category? ")
            if name is None:
                continue
            try:
                budget_manager.remove_category(budget, name)
                print(f"Category {name!r} removed (its expenses stay "
                      "recorded).")
            except ValueError as exc:
                print(f"  !! {exc}")
        elif choice == "6":
            name = _pick_category(budget, "Set planned amount for: ")
            if name is None:
                continue
            amount = ask_float("Planned amount (PKR): ", "planned amount",
                               validate_amount)
            if amount is None:
                continue
            try:
                budget_manager.set_planned(budget, name, amount)
                print(f"Planned amount for {name!r} set to "
                      f"{format_pkr(amount)}.")
            except ValueError as exc:
                print(f"  !! {exc}")
        elif choice == "7":
            category = ask_text("Expense category: ", "category")
            if category is None:
                continue
            description = ask_text("Description: ", "description")
            if description is None:
                continue
            amount = ask_float("Amount (PKR): ", "amount",
                               validate_amount)
            if amount is None:
                continue
            expense = budget_manager.add_expense(
                budget, category, description, amount)
            print(f"Expense recorded ({expense.expense_id}).")
        elif choice == "8":
            expense = _pick_expense(budget)
            if expense is None:
                continue
            print("Leave a field blank to keep its current value.")
            raw = _read(f"Category [{expense.category}]: ")
            if raw is None:
                continue
            category = raw.strip() or None
            raw = _read(f"Description [{expense.description}]: ")
            if raw is None:
                continue
            description = raw.strip() or None
            amount = None
            raw = _read(f"Amount (PKR) [{expense.amount}]: ")
            if raw is None:
                continue
            if raw.strip():
                try:
                    amount = validate_amount(
                        parse_float_input(raw, "amount"), "amount")
                except ValueError as exc:
                    print(f"  !! {exc}")
                    continue
            try:
                budget_manager.update_expense(
                    budget, expense.expense_id, category=category,
                    description=description, amount=amount)
                print("Expense updated.")
            except ValueError as exc:
                print(f"  !! {exc}")
        elif choice == "9":
            expense = _pick_expense(budget)
            if expense is None:
                continue
            confirm = ask_yes_no(
                f"Delete expense {expense.expense_id} "
                f"({format_pkr(expense.amount)})?")
            if confirm:
                budget_manager.delete_expense(budget, expense.expense_id)
                print("Expense deleted.")
        elif choice == "10":
            _print_budget_summary(budget, budget_manager)
            _print_category_table(budget)
            print()
            print("Recent activity:")
            for entry in budget_manager.get_recent_activity():
                print(f"  - {entry}")
        elif choice == "11":
            summary = budget_manager.monthly_summary(budget)
            report_data = report_generator.budget_report_data(
                budget, summary)
            path = pdf_generator.generate_budget_pdf(report_data)
            report_generator.record_report({
                "report_id": report_data["report_id"],
                "kind": "budget",
                "title": f"Monthly Financial Report - {budget.month}",
                "filename": Path(path).name,
                "created_at": report_data["generated_at"],
            })
            print(f"PDF saved: {path}")
        elif choice == "12":
            return
        else:
            print("  !! Invalid choice. Please enter 1-12.")


# ---------------------------------------------------------------------------
# Reports and developer info
# ---------------------------------------------------------------------------


def view_reports(report_generator):
    """List the previously generated report references."""
    _banner("Previous Reports")
    reports = report_generator.list_reports()
    if not reports:
        print("No reports generated yet. Confirm a trip plan or open a "
              "monthly budget and generate its PDF first.")
        return
    for index, report in enumerate(reports, start=1):
        print(f"  {index}. [{report.get('kind', '?')}] "
              f"{report.get('title', '?')}")
        print(f"      Report ID: {report.get('report_id', '?')} | "
              f"File: {report.get('filename', '?')} | "
              f"Created: {report.get('created_at', '?')}")


def developer_information(developer):
    """Show who built the app."""
    _banner("Developer Information")
    print(f"  App:       {developer.get('app_name', 'Smart Life Planner')} "
          f"v{developer.get('version', '')}")
    print(f"  Developer: {developer.get('developer_name', '')}")
    print(f"  GitHub:    {developer.get('github_username', '')}")
    print(f"  Email:     {developer.get('email', '')}")


# ---------------------------------------------------------------------------
# Main menu
# ---------------------------------------------------------------------------


def main():
    """Run Smart Life Planner until the user chooses Exit."""
    base_dir = Path(__file__).resolve().parent
    data_manager = DataManager(base_dir)
    data_manager.ensure_dir("reports")
    developer = data_manager.load_developer_config()

    calculator = TripCalculator()
    feasibility_checker = FeasibilityChecker()
    optimizer = TripOptimizer(calculator, feasibility_checker)
    trip_planner = TripPlanner(data_manager, calculator,
                               feasibility_checker, optimizer)
    budget_manager = BudgetManager(data_manager)
    report_generator = ReportGenerator(data_manager, developer)
    pdf_generator = PDFGenerator(data_manager.reports_dir, developer)

    print("=" * 62)
    print("Smart Life Planner".center(62))
    print("Plan trips across Pakistan and manage your monthly budget."
          .center(62))
    print("=" * 62)

    while True:
        print()
        print("--- Main Menu ---")
        print("  1. Pakistan Trip Planner")
        print("  2. Monthly Budget Manager")
        print("  3. View Previous Reports")
        print("  4. Developer Information")
        print("  5. Exit")
        try:
            choice = _read("Your choice: ")
        except KeyboardInterrupt:
            print("\nGoodbye!")
            return
        if choice is None:
            print("Goodbye!")
            return
        choice = choice.strip()
        if choice == "1":
            trip_flow(trip_planner, report_generator, pdf_generator)
        elif choice == "2":
            budget_flow(budget_manager, report_generator, pdf_generator)
        elif choice == "3":
            view_reports(report_generator)
        elif choice == "4":
            developer_information(developer)
        elif choice == "5":
            print("Goodbye! Thanks for using Smart Life Planner.")
            return
        else:
            print("  !! Invalid choice. Please enter 1-5.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nGoodbye!")
