# Smart Life Planner

A menu-driven command-line app (Python) that answers two everyday questions:

1. **"Can I afford this Pakistan trip, and if not, what can I change?"**
2. **"Where did my monthly money go?"**

It plans a trip inside a budget in Pakistani rupees (PKR), tells you honestly
whether the trip fits, and suggests concrete changes when it does not. It also
tracks a monthly budget — planned amounts against actual spending — and turns
both into PDF reports you can keep or share.

All trip costs are **estimates, not guaranteed prices** — the app says so on
screen and on every PDF. Bad input never crashes the app: every prompt is
validated, and an invalid value is explained and asked again.

## Features

- **Pakistan Trip Planner** — 10 destinations, budget and feasibility check,
  day-wise itinerary, cheaper alternatives when over budget, and a PDF trip
  report.
- **Monthly Budget Manager** — two budget types (Home & Kitchen, Personal
  Finance), custom categories, planned vs. actual tracking, overspending
  detection, savings, and a PDF financial report.
- **Previous Reports** — a list of every report generated so far, with its
  report ID and file name.
- **Developer Information** — app name, version, developer, GitHub and email,
  all read from `config/developer.json`.
- **Persistent storage** — trips, budgets and report references are saved as
  JSON in `data/`, so closing the app loses nothing.
- **342 passing tests** (pytest) covering the calculator, optimiser, planner,
  budget manager, validators, storage and PDF generation.

## How it works

Run `python main.py`. The main menu is shown, and the app runs until you
choose Exit:

```
--- Main Menu ---
  1. Pakistan Trip Planner
  2. Monthly Budget Manager
  3. View Previous Reports
  4. Developer Information
  5. Exit
```

### Module 1 — Pakistan Trip Planner

Step by step, the app asks for:

1. **Budget (PKR)** — the most the trip may cost.
2. **Travellers (1–20)** — how many people are going.
3. **Destination type** — Mountains, Historical Places, Lakes & Nature, or Any.
4. **Destination** — chosen by number or name from the filtered list. The 10
   destinations in `data/destinations.json` are Murree, Nathiagali, Swat,
   Kalam, Hunza, Skardu, Naran, Lahore, Islamabad and Fairy Meadows.
5. **Departure city** — e.g. Islamabad.
6. **Days (1–30)** and **nights (0–days)** — zero nights is allowed, for a
   day trip with no hotel stay.
7. **Travel category** — Budget, Standard or Premium (stored on the plan).
8. **Transport preference** and **accommodation preference** — Budget,
   Standard or Premium each; these are what change the price (see
   [Destination cost assumptions](#destination-cost-assumptions)).

The app then calculates the full cost breakdown and shows it:

- Transport = per-person transport cost × transport multiplier × travellers
- Rooms = travellers ÷ room capacity, rounded up
- Accommodation = cost per room/night × accommodation multiplier × rooms ×
  nights (zero nights means zero accommodation)
- Food = per-person-per-day food cost × travellers × days
- Activities and miscellaneous = per-person cost × travellers
- Emergency allowance = 5% of the subtotal
- Total, cost per person, and remaining budget (or shortage)

Feasibility is one of three verdicts: **Within Budget** (total under the
budget), **Exactly Within Budget** (total equals the budget), or **Over
Budget** (total exceeds the budget). A day-wise itinerary is generated for the
actual number of days and nights and the destination — day 1 is departure and
arrival, the middle days are sightseeing and activities suited to the
destination's category, and the last day is the return journey.

After the plan is shown, a trip-options menu offers:

```
  1. Modify the plan (budget, travellers, destination, days, nights, preferences)
  2. View cost breakdown
  3. View itinerary
  4. See cheaper alternatives
  5. Confirm plan and save
  6. Back to main menu (without saving)
```

**Dynamic modification.** Any part of the plan — budget, travellers,
destination, days, nights, accommodation, transport or travel category — can
be changed without restarting. Changes are first shown as a preview with the
fully recalculated cost; they only take effect when confirmed. A cancelled
change never overwrites the confirmed plan.

**Confirming** marks the plan confirmed and saves it to `data/trips.json`.
Only then does the app ask *"Generate the PDF trip report?"* — a trip PDF is
only ever made for a confirmed plan. Choosing "Back to main menu" without
confirming discards the draft.

### Module 2 — Monthly Budget Manager

First choose **Create a new monthly budget** or **Open an existing monthly
budget** (or go back). Creating a budget asks for:

1. **Budget month** in `YYYY-MM` form, e.g. `2026-11`.
2. **Budget type** — (A) Home & Kitchen or (B) Personal Finance.
3. **Total monthly amount (PKR)**.

Each type starts with its default categories, all planned at PKR 0:

- **Home & Kitchen** — Grocery, Electricity, Gas, Water, Internet, Rent,
  Kitchen Supplies, Medical, Transportation, Emergency Savings, Other.
- **Personal Finance** — Cosmetics / Personal Care, Fitness / Gym, Health /
  Medical, Shopping, Clothing, Food / Restaurants, Transportation, Education,
  Entertainment, Investments / Savings, Other.

**Custom categories are allowed** — adding an expense in a new category
auto-creates that category with a planned amount of 0.

Inside a budget, a 12-option menu offers:

```
  1. View summary
  2. View category-wise breakdown
  3. Add category
  4. Rename category
  5. Remove category
  6. Set planned amount
  7. Add expense
  8. Update expense
  9. Delete expense
  10. Monthly financial report
  11. Generate PDF report
  12. Back
```

The rules, as implemented:

- One budget per month + type — creating a second Home & Kitchen budget for
  the same month is rejected.
- **Planned amounts:** setting a planned amount is refused if the new total
  planned would exceed the budget total.
- **Expenses:** each expense records a category, a description, an amount and
  a date (today by default). Expenses can be updated or deleted. Recording an
  expense that pushes a category over its plan is allowed — it is reported as
  overspending, not blocked.
- **Renaming** a category re-labels its expenses too; **removing** a category
  deletes only the planned entry, and its expenses keep the old label.
- **Summary figures** are always derived from the planned amounts and the
  expense records, never stored separately, so they cannot drift out of sync:
  total planned, total actual, remaining balance (total − actual), savings
  and savings %, unallocated amount (total − planned), and the list of
  categories where actual spending passed the planned amount.
- Every change is saved to `data/budgets.json` immediately.

### Module 3 — View Previous Reports

Lists every generated report (trip and budget) from `data/reports.json`:
kind, title, report ID, file name and creation time. If no report has been
generated yet, it says so and explains how to generate one.

### Module 4 — Developer Information

Prints the app name and version, developer name, GitHub username and email —
all read from `config/developer.json`.

## Recommendation / optimisation approach

When a trip is over budget, "See cheaper alternatives" asks `TripOptimizer`
for alternatives. It computes five kinds, each by **fully recalculating the
trip cost** with the changed values:

1. **Increase budget** — the minimum budget the trip actually needs (the total
   cost) and how much extra that is.
2. **Reduce travellers** — the largest smaller group size whose trip fits the
   budget.
3. **Reduce duration** — the longest shortened trip (most days first, then
   most nights) whose cost fits the budget.
4. **Change destination** — every other destination compared under the same
   travellers, days, nights and preferences.
5. **Adjust preferences** — cheaper transport/accommodation combinations
   (Budget/Budget, Budget/Standard, Standard/Budget, cheapest first).

Only alternatives whose full recalculated cost fits the budget are
recommended. They are ranked deterministically: **same destination first,
then more travellers, then more days, then lower total cost** — so the
suggestion closest to the original plan comes first.

## Folder structure

```
.
├── .gitignore
├── README.md
├── config/
│   └── developer.json
├── data/
│   ├── budgets.json
│   ├── destinations.json
│   ├── reports.json
│   └── trips.json
├── docs/
│   └── screenshots/
│       ├── budget_report-1.png
│       └── trip_report-1.png
├── main.py
├── models/
│   ├── __init__.py
│   ├── budget.py
│   ├── destination.py
│   ├── expense.py
│   └── trip.py
├── pdf/
│   ├── __init__.py
│   └── pdf_generator.py
├── reports/
│   └── .gitkeep
├── requirements.txt
├── services/
│   ├── __init__.py
│   ├── budget_manager.py
│   ├── feasibility_checker.py
│   ├── report_generator.py
│   ├── trip_calculator.py
│   ├── trip_optimizer.py
│   └── trip_planner.py
├── tests/
│   ├── __init__.py
│   ├── test_budget_manager.py
│   ├── test_data_manager.py
│   ├── test_feasibility_checker.py
│   ├── test_pdf_generator.py
│   ├── test_trip_calculator.py
│   ├── test_trip_optimizer.py
│   ├── test_trip_planner.py
│   └── test_validators.py
└── utils/
    ├── __init__.py
    ├── calculations.py
    ├── data_manager.py
    └── validators.py
```

`data/trips.json`, `data/budgets.json` and `data/reports.json` are runtime
files created and updated by the app; `data/destinations.json` is the shipped
destination catalogue. Generated PDFs land in `reports/`.

## Python concepts used

| Concept | Where it is used |
|---|---|
| Variables and types | Typed values throughout — `float` money, `int` travellers/days/nights, `str` names and months, `bool` checks; e.g. `Destination` converts costs with `float(...)` and room capacity with `int(...)`. |
| Conditions and loops | Menu loops in `main.py` (`while True` with a numbered choice); `if/elif/else` for the three feasibility verdicts; loops over destinations, categories and expenses in the services. |
| Functions | Pure helpers in `utils/calculations.py` (`rooms_needed`, `emergency_allowance`, `format_pkr`, `percentage`) and validators in `utils/validators.py`; each service method does one job. |
| String handling and formatting | f-strings for all output and report text; `format_pkr()` formats amounts as `PKR 125,000`; `str.strip()`/`.lower()` normalise input; regular expressions validate months (`YYYY-MM`) and email addresses in `utils/validators.py`. |
| Lists, dicts, sets, tuples | Lists of destinations, expenses and itinerary days; dicts for cost breakdowns, planned amounts and report data; tuples for fixed choices such as `Destination.CATEGORIES` and `MonthlyBudget.TYPES`; a set of destination names in `DataManager.load_destinations()` skips duplicate records in `destinations.json`. |
| Comprehensions | Generator expressions for totals, e.g. `sum(e.amount for e in self.expenses if e.category == category)` in `MonthlyBudget`, and list comprehensions for category summaries and filtered destination lists. |
| File and exception handling | `DataManager` reads/writes all JSON with `try/except`: a missing, empty or corrupt file loads as a default instead of crashing. Validators raise `ValueError` with a plain message; the menu layer in `main.py` catches it, prints the message and asks again. |
| OOP | See [OOP classes](#oop-classes--responsibilities) below. |
| `collections` module | See [Collections used](#collections-used--why) below. |
| pytest | The whole `tests/` suite — see [Testing](#testing). |

## OOP classes + responsibilities

The design separates **models** (data), **services** (logic) and **utilities**
(input/storage). Inheritance is used where the two budget kinds differ:
`HomeKitchenBudget` and `PersonalFinanceBudget` both inherit from
`MonthlyBudget` and share all of its behaviour — they differ only in their
default categories. `BudgetManager.create_budget()` creates the right
subclass for the chosen type, and `MonthlyBudget.from_dict()` restores a
saved budget as the subclass it was created as. Everything else is
composition: each model has `from_dict()` / `to_dict()` for JSON and a
`__repr__()`, and services receive their collaborators through `__init__`.
State lives on the object and is read or changed through its methods and
properties (for example, `MonthlyBudget` totals are methods computed from
planned amounts and expenses, and `TripPlan.total_cost` is a property read
from the breakdown).

| Class | File | Responsibility |
|---|---|---|
| `Destination` | `models/destination.py` | One destination's data: name, region, category, per-person/per-room/per-day costs, room capacity, and which transport/accommodation categories it offers. |
| `TripPlan` | `models/trip.py` | One trip: the user's choices plus the calculated breakdown, feasibility verdict and itinerary; `draft` until confirmed. Properties expose total cost, cost per person and remaining budget. |
| `Expense` | `models/expense.py` | One actual expense: category, description, amount and date, with a unique id. |
| `MonthlyBudget` | `models/budget.py` | One month's budget: type, total amount, planned amounts per category and the expense records. All totals (planned, actual, remaining, savings, savings %, unallocated, overspending categories, per-category summary) are derived from those. |
| `HomeKitchenBudget`, `PersonalFinanceBudget` | `models/budget.py` | The two budget kinds, inheriting from `MonthlyBudget`; they add only their default category lists. |
| `TripCalculator` | `services/trip_calculator.py` | Turns a destination and the trip choices into the full cost breakdown, applying the transport/accommodation multipliers and the 5% emergency allowance. |
| `FeasibilityChecker` | `services/feasibility_checker.py` | Compares total cost with the budget: verdict (Within / Exactly Within / Over Budget), remaining money and shortage. |
| `TripOptimizer` | `services/trip_optimizer.py` | The five kinds of cheaper alternatives for an over-budget trip, recalculated and ranked (see above). |
| `TripPlanner` | `services/trip_planner.py` | Builds plans, recalculates them, generates the day-wise itinerary, and handles preview → confirm / cancel of changes and confirmation + saving of plans. |
| `BudgetManager` | `services/budget_manager.py` | Creates and manages monthly budgets, categories and expenses; enforces the rules (no duplicate month/type, planned total within the budget total) and persists every change. |
| `ReportGenerator` | `services/report_generator.py` | Builds the plain report-data dicts for trip and budget PDFs, creates unique report IDs, and records each report in `data/reports.json`. |
| `PDFGenerator` | `pdf/pdf_generator.py` | Renders the report-data dicts into A4 PDFs with reportlab. |
| `DataManager` | `utils/data_manager.py` | The **only** place that touches the `data/` JSON files: destinations, trips, budgets, report references and the developer config. |

Supporting modules: `utils/validators.py` (all input validation),
`utils/calculations.py` (pure arithmetic: rooms, emergency allowance, PKR
formatting, percentages), and `main.py` (menus, prompts and printing — no
business logic).

## Collections used + why

All four live in `services/budget_manager.py`:

- **`Counter`** — `expense_totals_by_category()` totals actual spending per
  category. A counter is the natural fit: each expense just adds its amount
  to its category's running total.
- **`defaultdict(list)`** — `expenses_grouped_by_category()` groups the
  expense records by category. The default empty list means a new category
  needs no "create the list first" check.
- **`deque(maxlen=20)`** — `recent_activity` keeps a short log of the latest
  actions (budget created, expense added, …). The fixed length of 20 means
  old entries drop off automatically instead of growing forever.
- **`namedtuple` `MonthlySummary`** — `monthly_summary()` returns one
  immutable snapshot of a budget's totals (month, type, total, planned,
  actual, remaining, savings, savings %) that can be passed to the report
  generator as a single value.

## Destination cost assumptions

Costs are **planning estimates in PKR**, stored in `data/destinations.json` —
not guaranteed prices. The file also holds the emergency allowance (5%).

- **Transport** is priced per person; **accommodation** per room per night;
  **food** per person per day; **activities and miscellaneous** per person.
- **Transport multipliers:** Budget 1.0, Standard 1.5, Premium 2.5.
- **Accommodation multipliers:** Budget 1.0, Standard 1.6, Premium 2.8.
- **Emergency allowance:** 5% of the subtotal, added to every trip.
- **Room capacity:** 4 travellers per room for every destination except
  Fairy Meadows, which is 3. Rooms are always rounded up (at least 1).

To change a destination's prices, edit its record in
`data/destinations.json` — no code change is needed.

## Install + run

Requires **Python 3.12**. `requirements.txt` contains only two packages:
`pytest` (testing) and `reportlab` (PDF generation).

```bash
python3 -m venv venv
venv/bin/pip install -r requirements.txt
python main.py
```

On Windows, activate the virtual environment first, then run the app:

```bash
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Testing

The project uses **pytest**. From the project root, with the virtual
environment active:

```bash
python -m pytest tests/ -q
```

Or, without activating first:

```bash
./venv/bin/python -m pytest tests/ -q
```

Result: **342 passed.**

What each test file covers:

- `test_trip_planner.py` — listing and finding destinations (including
  case-insensitive lookup), creating plans, preview/confirm/cancel of changes,
  and itinerary generation; uses a temporary data directory seeded with three
  destinations.
- `test_trip_calculator.py` — exact hand-computed totals for a reference
  destination, all breakdown keys, the 5% emergency allowance, zero nights
  giving zero accommodation, Budget/Standard/Premium totals, and the
  multiplier tables.
- `test_feasibility_checker.py` — the three verdicts, remaining balance and
  shortage, including boundary cases (one rupee under, exactly equal).
- `test_trip_optimizer.py` — all five alternative types, including the cases
  where no alternative fits and the ranking order.
- `test_budget_manager.py` — creating budgets (defaults, duplicates, invalid
  months), categories (add/rename/remove, planned-total limit), expenses
  (add/update/delete) and the summary figures.
- `test_validators.py` — travellers, days and nights limits, positive and
  non-negative amounts, month format, choices and non-empty text.
- `test_data_manager.py` — JSON loading/saving, including missing, empty and
  corrupt files returning defaults, and loading destinations, trips, budgets
  and the developer config.
- `test_pdf_generator.py` — report-ID format, trip and budget report-data
  contents, recording/listing reports, and generating real PDFs (checked for
  title, destination, developer info and unique filenames).

All tests use temporary directories, so running them never touches the real
`data/` files.

## PDF generation

PDFs are built with **reportlab** (A4) in two steps: `ReportGenerator` builds
a plain data dict (and a unique report ID), and `PDFGenerator` renders it.
Every page carries a footer with the developer info from
`config/developer.json` — `Developed by <name> | GitHub: <username> | <email>`
on the left and the page number on the right.

**Filenames are unique and never overwritten.** A trip report is named
`SmartLifePlanner_Trip_SLP-TRIP-YYYYMMDD-XXXX.pdf` and a budget report
`SmartLifePlanner_Budget_SLP-BUDGET-YYYYMMDD-XXXX.pdf`, where `XXXX` is a
random 4-character code. If a file with that name already exists, a `-2`,
`-3`, … suffix is added. Files are saved in `reports/`, and each report is
recorded in `data/reports.json` so it appears under View Previous Reports.

**Trip PDF** — generated only after the plan is confirmed in the app (the app
asks *"Generate the PDF trip report?"* after confirmation). Contents: the
app heading and "Pakistan Trip Plan" title, generation date and unique report
ID, destination, departure city, travellers, days and nights, transport and
accommodation preferences, the full cost breakdown, total and cost per
person, budget with remaining amount or shortage, feasibility status, the
day-wise itinerary, and the note that all costs are estimates, not guaranteed
prices.

**Budget PDF** — generated from a saved monthly budget (menu option 11).
Contents: the app heading and "Monthly Financial Report" title, month, report
date and unique report ID, budget type and total amount, the category-wise
table (planned / actual / difference per category), totals, remaining balance,
savings and savings %, overspending categories, and the unallocated amount.

## Sample outputs

### Trip demo — Hunza, 4 travellers, 5 days, 4 nights, Standard, budget PKR 300,000

Reproduce it with:

```bash
printf '1\n300000\n4\n1\n5\nIslamabad\n5\n4\n2\n2\n2\n5\ny\n6\n5\n' | python main.py
```

Cost breakdown shown by the app:

```
Destination: Hunza (Islamabad -> Hunza)
Travellers: 4 | Days: 5 | Nights: 4 | Category: Standard
Transport: Standard | Accommodation: Standard
--------------------------------------------------------------
  Transport                   PKR 72,000
  Accommodation               PKR 64,000
  Food                        PKR 36,000
  Activities                  PKR 16,000
  Miscellaneous                PKR 6,000
  Subtotal                   PKR 194,000
  Emergency allowance (5%)        PKR 9,700
  TOTAL ESTIMATED COST       PKR 203,700
--------------------------------------------------------------
  Cost per person: PKR 50,925 | Rooms needed: 1
  Budget: PKR 300,000
  Remaining budget: PKR 96,300
  Feasibility: Within Budget
  Note: all costs are estimates, not guaranteed prices.
```

Total PKR 203,700, cost per person PKR 50,925, remaining PKR 96,300 —
Within Budget.

![Sample trip report, Hunza](docs/screenshots/trip_report-1.png)

### Budget demo — 2026-11, Home & Kitchen, total PKR 150,000

Reproduce it with:

```bash
printf '2\n1\n2026-11\n1\n150000\n6\n1\n40000\n7\nGrocery\nWeekly groceries\n12000\n7\nElectricity\nNovember bill\n8500\n1\n11\n12\n3\n5\n' | python main.py
```

(On Windows use `py main.py` with the same typed input.)

The demo sets a planned PKR 40,000 for Grocery, then records two expenses —
Grocery PKR 12,000 and Electricity PKR 8,500. The summary shown by the app:

```
--- 2026-11 | Home & Kitchen ---
  Total amount:      PKR 150,000
  Total planned:     PKR 40,000
  Total actual:      PKR 20,500
  Remaining balance: PKR 129,500
  Savings:           PKR 129,500 (86.3%)
  Unallocated:       PKR 110,000
  Overspending in: Electricity
```

Electricity is flagged as overspending because it has no planned amount
(PKR 0) and PKR 8,500 was spent on it.

![Sample monthly budget report, 2026-11](docs/screenshots/budget_report-1.png)

## Developer configuration

`config/developer.json` holds the identity shown in the app and in every PDF:

```json
{
  "app_name": "Smart Life Planner",
  "developer_name": "Awais Hassan",
  "email": "muhammadawaishassan1@gmail.com",
  "github_username": "Awaishasan",
  "version": "1.0.0"
}
```

The **Developer Information** menu (option 4) and the **footer on every PDF
page** read from this file. To change the name, GitHub username or email
shown in reports, edit this file — no code change is needed. If the file is
missing or invalid, the app falls back to empty values rather than crashing.

## Notes / limitations

- **Costs are estimates.** Transport, accommodation, food, activities and
  miscellaneous prices in `data/destinations.json` are planning figures in
  PKR. Real prices vary by season, operator and availability — check before
  booking.
- **Maxima:** 20 travellers per trip, 30 days, and nights from 0 up to the
  number of days. The app rejects values outside these ranges and asks again.
- **Trip PDFs only after confirmation.** A draft plan cannot be turned into a
  PDF; confirm the plan first, then answer "y" when the app offers the report.
- **Do not commit generated reports or personal records.** `.gitignore`
  already excludes `data/trips.json`, `data/budgets.json`,
  `data/reports.json` and `reports/*.pdf` — your saved trips, budgets and
  generated PDFs stay on your machine and out of version control.
- **No network access.** The app works fully offline; the only files it reads
  are the local JSON files under `data/` and `config/`.
