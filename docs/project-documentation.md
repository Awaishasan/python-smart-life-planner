# Smart Life Planner — Project Documentation

**Project:** Smart Life Planner — Pakistan Trip Planner & Monthly Budget Manager
**Version:** 1.0.0
**Developer:** Awais Hassan — GitHub: [Awaishasan](https://github.com/Awaishasan) — muhammadawaishassan1@gmail.com
**Repository:** https://github.com/Awaishasan/python-smart-life-planner
**Stack:** Python 3.10+ (developed and tested on Python 3.12), reportlab, pytest, JSON
**Interface:** menu-driven command-line application (`python main.py`)

> All trip costs are **estimates** based on the rates in `data/destinations.json`.
> They are not guaranteed market prices; actual costs vary by season,
> availability and provider.

---

## 1. What the application does

Smart Life Planner has two modules behind one main menu:

| Menu | Module | Purpose |
| --- | --- | --- |
| 1 | Pakistan Trip Planner | Plan a trip inside a budget, with cost breakdown, feasibility verdict, cheaper alternatives, itinerary and PDF report |
| 2 | Monthly Budget Manager | Create monthly budgets, plan categories, record actual expenses, see savings and overspending, PDF report |
| 3 | View Previous Reports | List every PDF report generated so far (from `data/reports.json`) |
| 4 | Developer Information | Show app name, version, developer, GitHub username and email |
| 5 | Exit | Quit the application |

---

## 2. Architecture

The application is layered. Data flows in one direction: the menu calls
services, services use models and utilities, and only `DataManager`
touches files on disk.

```
User (terminal)
      │
      ▼
main.py — main(), trip_flow(), budget_flow(), view_reports(),
          developer_information(), ask_*() helpers,
          print_breakdown(), print_itinerary()
      │  calls
      ▼
services/ — TripPlanner, TripCalculator, FeasibilityChecker,
            TripOptimizer, BudgetManager, ReportGenerator
      │  uses
      ▼
models/ — Destination, TripPlan, MonthlyBudget (+ subclasses),
          Expense
      │  stored / loaded by
      ▼
utils/ — DataManager (the only class that touches data/),
         validators, calculations
      │  reads / writes
      ▼
data/*.json, config/developer.json      reports/*.pdf (via pdf/)
```

See `uml/system-architecture.svg` for the diagram version of this picture.

### 2.1 Module responsibilities

**`main.py` (CLI layer, ~900 lines)**

- `main()` — builds the services, prints the banner and runs the main menu loop.
- `trip_flow()` — asks for budget, travellers, category, destination, departure city, days, nights and preferences; shows the breakdown and itinerary; runs the adjust/confirm loop (options 1–6).
- `_modify_plan()` — change one field, preview the recalculated plan, confirm or cancel.
- `_show_alternatives()` — list the optimiser's alternatives and apply one (through the same preview/confirm step).
- `_offer_trip_pdf()` — offer the PDF report after a plan is confirmed.
- `budget_flow()`, `_create_budget()`, `_pick_budget()`, `_manage_budget()` — the 12-option per-budget menu (summary, categories, expenses, report, PDF).
- `view_reports()` — list previous reports from the reports index.
- `developer_information()` — print the developer details from `config/developer.json`.
- Input helpers: `ask_text()`, `ask_float()`, `ask_int()`, `ask_option()` (number or name), `ask_yes_no()` — all re-prompt on invalid input instead of crashing.
- Display helpers: `print_breakdown()`, `print_itinerary()`.

**`models/` — plain data objects with `from_dict()` / `to_dict()`**

| Class | File | Holds |
| --- | --- | --- |
| `Destination` | `models/destination.py` | One place: name, region, category, per-person transport/food/activities/misc costs, per-room-per-night accommodation cost, room capacity. `CATEGORIES = ("Mountains", "Historical Places", "Lakes & Nature")`; transport and accommodation preferences are Budget / Standard / Premium. |
| `TripPlan` | `models/trip.py` | One trip: destination, departure city, travellers, days, nights, budget, preferences, status (`draft` / `confirmed`), cost breakdown, feasibility verdict, itinerary, report id, created time. Properties `total_cost`, `cost_per_person`, `remaining_budget` are derived from the breakdown. |
| `MonthlyBudget` | `models/budget.py` | One month: id, month (`YYYY-MM`), type, total amount, planned amounts per category, list of `Expense` records. All totals (`total_planned()`, `total_actual()`, `remaining_balance()`, `savings()`, `savings_percentage()`, `category_summary()`, `overspending_categories()`) are derived, never stored. `from_dict()` restores the right subclass from the stored `budget_type`. |
| `HomeKitchenBudget` / `PersonalFinanceBudget` | `models/budget.py` | Subclasses of `MonthlyBudget`. Same behaviour; only `DEFAULT_CATEGORIES` differ (11 categories each). |
| `Expense` | `models/expense.py` | One actual spending record: id, category, description, amount, date. `new()` creates one with a fresh unique id. |

**`services/` — business logic**

| Class | File | Does |
| --- | --- | --- |
| `TripCalculator` | `services/trip_calculator.py` | `calculate()` turns a destination + choices into the breakdown dict: transport, accommodation, food, activities, misc, subtotal, emergency allowance (5%), total, cost per person, rooms. Transport multipliers: Budget 1.0, Standard 1.5, Premium 2.5. Accommodation multipliers: Budget 1.0, Standard 1.6, Premium 2.8. Zero nights ⇒ accommodation 0. Rooms = `ceil(travellers / room_capacity)`, at least 1. |
| `FeasibilityChecker` | `services/feasibility_checker.py` | `check(total, budget)` returns `"Within Budget"`, `"Exactly Within Budget"` or `"Over Budget"`; `remaining()` and `shortage()` give the money left / needed. |
| `TripOptimizer` | `services/trip_optimizer.py` | `suggest_alternatives()` collects five kinds of fitting alternatives — budget increase, fewer travellers, shorter trip, other destinations, cheaper preferences — and ranks them: same destination first, then more travellers, then more days, then lower total. Each kind has its own method (`suggest_budget_increase`, `suggest_fewer_travellers`, `suggest_shorter_trip`, `suggest_other_destinations`, `suggest_cheaper_preferences`). Every alternative is recalculated with the real calculator, never hardcoded. |
| `TripPlanner` | `services/trip_planner.py` | `list_destinations()` / `find_destination()` (case-insensitive); `create_plan()` builds a draft with breakdown, feasibility and itinerary; `recalculate()` recomputes a plan in place; `preview_changes()` builds a *new* recalculated plan and leaves the original untouched; `confirm_changes()` / `cancel_changes()` apply or discard a preview; `confirm_plan()` marks a plan confirmed and saves it; `get_confirmed_plans()`; `generate_itinerary()` builds the day-wise itinerary with category-specific activities (Mountains / Historical Places / Lakes & Nature). |
| `BudgetManager` | `services/budget_manager.py` | Owns the list of budgets and persists every change. `create_budget()` (rejects duplicate month/type and non-positive totals); `add_category()` / `update_category()` (renames expenses too) / `remove_category()` / `set_planned()` (planned total may never exceed the budget total); `add_expense()` (unknown category is auto-added with planned 0) / `update_expense()` / `delete_expense()`; `expense_totals_by_category()` (a `Counter`); `expenses_grouped_by_category()` (a `defaultdict`); `monthly_summary()` (a `MonthlySummary` namedtuple); `recent_activity` (a `deque(maxlen=20)` log of the latest actions). |
| `ReportGenerator` | `services/report_generator.py` | `new_report_id()` makes ids like `SLP-TRIP-20261128-268F`; `trip_report_data()` / `budget_report_data()` build the plain dicts the PDF generator renders; `record_report()` / `list_reports()` maintain the reports index in `data/reports.json`. |

**`utils/`**

| Module | Does |
| --- | --- |
| `utils/data_manager.py` | `DataManager` is the only class that touches `data/`. `load_json()` / `save_json()` (missing, empty or corrupt files load as the given default); `load_destinations()` (skips bad records, de-duplicates by name); `load_trips()` / `save_trips()`; `load_budgets()` / `save_budgets()`; `load_reports()` / `save_reports()`; `load_developer_config()`; `emergency_allowance_pct()` (from `destinations.json`, default 5.0). |
| `utils/validators.py` | Every function returns a clean typed value or raises `ValueError` with a user-facing message: `parse_float_input()`, `parse_int_input()`, `validate_positive_number()`, `validate_amount()`, `validate_travellers()` (1–20), `validate_days()` (1–30), `validate_nights()` (0–days), `validate_month()` (`YYYY-MM`), `validate_email()`, `validate_choice()`, `validate_non_empty_text()`. |
| `utils/calculations.py` | Pure helpers, no I/O: `rooms_needed()` (ceil, at least 1), `emergency_allowance()` (percentage of subtotal), `format_pkr()` (`PKR 125,000`), `percentage()`. |

**`pdf/pdf_generator.py`**

- `PDFGenerator` renders the report-data dicts into A4 PDFs with reportlab. It never imports models or services.
- `generate_trip_pdf()` — trip details, cost breakdown, budget summary (remaining / shortage, feasibility), day-wise itinerary, estimate disclaimer.
- `generate_budget_pdf()` — budget overview, category-wise planned/actual/difference table, summary (totals, remaining, savings, savings %, unallocated), overspending list.
- `_footer()` runs on **every page**: `Developed by Awais Hassan | GitHub: Awaishasan | muhammadawaishassan1@gmail.com` on the left, `Page N` on the right.
- `_unique_path()` never overwrites an existing file — a second report gets `-2`, `-3`, … in its name.

**`config/developer.json`** — app name, developer name, email, GitHub username, version. The PDF footer and the Developer Information screen read it, so the details are configurable without touching code.

---

## 3. Data flow

### 3.1 Trip planning

```
User input (budget, travellers, category, destination, city, days,
nights, preferences)
  → TripPlanner.create_plan()
      → TripCalculator.calculate()  → breakdown dict
      → FeasibilityChecker.check()  → "Within Budget" / "Exactly Within Budget" / "Over Budget"
      → TripPlanner.generate_itinerary()
  → TripPlan (draft) shown with breakdown + itinerary
  → user edits: preview_changes() → confirm_changes() / cancel_changes()
  → user confirms: confirm_plan() → DataManager.save_trips() → data/trips.json
  → user wants PDF: ReportGenerator.trip_report_data()
      → PDFGenerator.generate_trip_pdf() → reports/SmartLifePlanner_Trip_<id>.pdf
      → ReportGenerator.record_report() → data/reports.json
```

If the trip is over budget, `TripOptimizer.suggest_alternatives()` is
called from the options menu. Every alternative is recalculated with the
real `TripCalculator`; the optimiser never hardcodes a price.

### 3.2 Monthly budget

```
create_budget(month, type, total) → MonthlyBudget (HomeKitchenBudget or
PersonalFinanceBudget) → DataManager.save_budgets() → data/budgets.json
  → set_planned() per category (planned total ≤ budget total enforced)
  → add_expense() / update_expense() / delete_expense()
      → DataManager.save_budgets() after every change
  → monthly_summary() → totals, remaining, savings, savings %, overspending
  → user wants PDF: budget_report_data() → generate_budget_pdf()
      → reports/SmartLifePlanner_Budget_<id>.pdf → record_report()
```

### 3.3 Data files

| File | Contents |
| --- | --- |
| `data/destinations.json` | `emergency_allowance_pct` (5.0) and the `destinations` list (10 destinations with per-person / per-room costs). This is the only data file that ships with real content. |
| `data/trips.json` | Confirmed trip plans (starts empty: `[]`). |
| `data/budgets.json` | Monthly budgets with categories and expenses (starts empty: `[]`). |
| `data/reports.json` | Index of generated PDF reports (starts empty: `[]`). |
| `reports/` | Generated PDFs land here at runtime; the folder ships with only `.gitkeep`. |

All three runtime JSON files and `reports/*.pdf` are git-ignored, so
personal trip and budget records are never committed.

---

## 4. Cost model (trip planner)

All amounts in PKR. Base costs come from `data/destinations.json`
(per person, except accommodation which is per room per night).

| Destination | Category | Transport /person | Room /night | Food /person/day | Activities /person | Misc /person | Room capacity |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Murree | Mountains | 2,000 | 5,000 | 1,200 | 1,500 | 800 | 4 |
| Nathiagali | Mountains | 2,500 | 6,000 | 1,300 | 1,800 | 800 | 4 |
| Swat | Mountains | 4,500 | 7,000 | 1,400 | 2,500 | 1,000 | 4 |
| Kalam | Mountains | 6,000 | 8,000 | 1,500 | 3,000 | 1,000 | 4 |
| Hunza | Mountains | 12,000 | 10,000 | 1,800 | 4,000 | 1,500 | 4 |
| Skardu | Mountains | 15,000 | 12,000 | 2,000 | 5,000 | 1,500 | 4 |
| Naran | Lakes & Nature | 5,000 | 7,000 | 1,400 | 2,500 | 1,000 | 4 |
| Lahore | Historical Places | 3,000 | 8,000 | 1,600 | 2,000 | 800 | 4 |
| Islamabad | Historical Places | 2,500 | 9,000 | 1,800 | 2,000 | 800 | 4 |
| Fairy Meadows | Mountains | 8,000 | 9,000 | 1,600 | 3,500 | 1,200 | 3 |

Formulas (`TripCalculator.calculate()`):

- Transport = base transport × transport multiplier × travellers
  (multipliers: Budget 1.0, Standard 1.5, Premium 2.5)
- Rooms = max(1, ceil(travellers / room capacity))
- Accommodation = base room cost × accommodation multiplier × rooms × nights
  (multipliers: Budget 1.0, Standard 1.6, Premium 2.8; **0 when nights = 0**)
- Food = base food × travellers × days
- Activities = base activities × travellers
- Miscellaneous = base misc × travellers
- Subtotal = transport + accommodation + food + activities + misc
- Emergency allowance = 5% of subtotal
- Total = subtotal + emergency allowance
- Cost per person = total / travellers

Worked example (verified by running the app, 28 Nov 2026): Hunza,
4 travellers, 5 days, 4 nights, all Standard — transport PKR 72,000;
accommodation PKR 64,000; food PKR 36,000; activities PKR 16,000;
miscellaneous PKR 6,000; subtotal PKR 194,000; emergency allowance
PKR 9,700; **total PKR 203,700**; cost per person PKR 50,925; 1 room.
Budget PKR 300,000 ⇒ remaining PKR 96,300, **Within Budget**.
The same trip against a PKR 100,000 budget is **Over Budget** by
PKR 103,700, and the optimiser suggests: increase the budget to
PKR 203,700, visit Murree instead (PKR 81,060), or visit Nathiagali
instead (PKR 94,290).

---

## 5. Budget model (monthly budget manager)

- Two budget types, each with 11 default categories:
  - **Home & Kitchen:** Grocery, Electricity, Gas, Water, Internet, Rent,
    Kitchen Supplies, Medical, Transportation, Emergency Savings, Other.
  - **Personal Finance:** Cosmetics / Personal Care, Fitness / Gym,
    Health / Medical, Shopping, Clothing, Food / Restaurants,
    Transportation, Education, Entertainment, Investments / Savings, Other.
- A budget is created for one month (`YYYY-MM`) and one type; the same
  month/type pair cannot be created twice.
- Planned amounts are set per category; the planned total may never
  exceed the budget total (`set_planned()` enforces this).
- Expenses are actual spending records. Adding an expense to an unknown
  category auto-adds that category with planned 0. Updating an expense
  can change its category, description and amount. Deleting an expense
  removes only that record.
- Derived figures: total planned, total actual, remaining balance
  (total − actual), savings (= remaining balance), savings %
  (savings / total × 100), unallocated amount (total − planned).
- Overspending: a category is flagged when its actual spending exceeds
  its planned amount. Overspending is **detected, never blocked** — an
  expense can exceed its plan and is flagged in the summary and the PDF.

Worked example (verified by running the app, 28 Nov 2026): Home &
Kitchen budget for 2026-11, total PKR 150,000; Grocery planned
PKR 40,000; expenses Electricity PKR 15,000 and Grocery PKR 5,500.
Total planned PKR 40,000; total actual PKR 20,500; remaining
PKR 129,500; savings PKR 129,500 (86.3%); unallocated PKR 110,000;
overspending in Electricity.

---

## 6. Python concepts used

- **OOP:** models (`Destination`, `TripPlan`, `MonthlyBudget`,
  `Expense`), services, and inheritance (`HomeKitchenBudget` /
  `PersonalFinanceBudget` extend `MonthlyBudget`; `MonthlyBudget.from_dict()`
  restores the right subclass). Properties (`TripPlan.total_cost`,
  `cost_per_person`, `remaining_budget`) derive values instead of storing them.
- **Collections (meaningful use, in `services/budget_manager.py`):**
  `Counter` in `expense_totals_by_category()`, `defaultdict(list)` in
  `expenses_grouped_by_category()`, `deque(maxlen=20)` for the
  recent-activity log, `namedtuple MonthlySummary` for
  `monthly_summary()`. A `set` is also used in `DataManager.load_destinations()`
  to de-duplicate destination names, and list/dict comprehensions are used
  throughout (for example `overspending_categories()` and `category_summary()`).
- **File handling & JSON persistence:** `DataManager` (`load_json` /
  `save_json`); missing, empty or corrupt files load as safe defaults.
- **Exception handling:** validators raise `ValueError` with user-facing
  messages; the menu layer catches them and re-prompts instead of crashing.
- **Functions and modules:** the code is split into `models/`,
  `services/`, `utils/` and `pdf/` by responsibility; no module does
  another module's job.

---

## 7. Installation and running

### Windows (PowerShell)

```powershell
git clone https://github.com/Awaishasan/python-smart-life-planner.git
cd python-smart-life-planner
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

### Linux / macOS

```bash
git clone https://github.com/Awaishasan/python-smart-life-planner.git
cd python-smart-life-planner
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py
```

Requirements: Python 3.10 or newer and Git. Dependencies are only
`pytest` and `reportlab` (see `requirements.txt`).

### Run the tests

```bash
pytest -v
```

Last verified run: **342 passed, 0 failed** (28 Nov 2026, Python 3.12,
`pytest -v`, 0.91 s). See `README.md` section J for the test-case table.

### HTML preview

Open `web/index.html` in a browser, or serve the project folder so the
relative diagram and screenshot links resolve:

```bash
python -m http.server 8000
# then open http://localhost:8000/web/index.html
```

GitHub Pages deployment is **pending** — the live URL is not set up yet.
Exact steps are in `README.md` section L.

---

## 8. PDF reports

| Report | Generated when | File | Contents |
| --- | --- | --- | --- |
| Trip report | After a trip plan is confirmed, if the user says yes | `reports/SmartLifePlanner_Trip_SLP-TRIP-<date>-<code>.pdf` | Trip details, cost breakdown, budget summary (remaining / shortage, feasibility), day-wise itinerary, estimate disclaimer |
| Budget report | From the budget menu, option 11 | `reports/SmartLifePlanner_Budget_SLP-BUDGET-<date>-<code>.pdf` | Budget overview, category-wise planned/actual/difference table, summary (totals, remaining, savings, savings %, unallocated), overspending list |

Report ids look like `SLP-TRIP-20261128-268F` (kind, date, random code).
Filenames are unique — generating the same report twice never overwrites
the first file. Every page carries the footer
`Developed by Awais Hassan | GitHub: Awaishasan | muhammadawaishassan1@gmail.com`
on the left and `Page N` on the right. Every generated report is recorded
in `data/reports.json` and listed under main-menu option 3, Previous Reports.

Real examples: `docs/screenshots/trip_report-1.png` and
`docs/screenshots/budget_report-1.png` are the first pages of reports
generated by the application.

---

## 9. Testing

The suite is `tests/` — 8 files, 342 tests, all passing:

| File | Tests | Covers |
| --- | --- | --- |
| `tests/test_trip_planner.py` | 27 | Plan creation, preview/confirm/cancel, itinerary, confirmed-plan storage |
| `tests/test_trip_calculator.py` | 22 | Exact cost values, multipliers, zero nights, rooms, invalid inputs |
| `tests/test_feasibility_checker.py` | 10 | Within / Exactly / Over Budget, remaining, shortage, boundaries |
| `tests/test_trip_optimizer.py` | 18 | All five alternative kinds, ranking, no-fit cases |
| `tests/test_budget_manager.py` | 45 | Budget CRUD, categories, expenses, totals, savings, overspending, collections use |
| `tests/test_validators.py` | 26 | Every validator, valid and invalid values |
| `tests/test_data_manager.py` | 28 | JSON round-trips, missing/empty/corrupt files, bad records |
| `tests/test_pdf_generator.py` | 19 | PDF creation, unique filenames, footer on every page, content checks |

The counts above are the test functions per file. Several tests are
parametrized, so one function covers many cases and the suite runs
**342 cases in total**. The authoritative count is the pytest run itself:
**342 passed**. The per-file table in `README.md` section J maps the
18 required scenarios to their real test functions.

Covered edge cases include: zero travellers, zero days, zero nights
(accommodation 0, no overnight wording in the itinerary), nights greater
than days, negative budgets and amounts, invalid destination names,
exact-budget equality, one-rupee-over / one-rupee-under boundaries,
cancelled modifications leaving the plan unchanged, duplicate
month/type budgets, planned totals above the budget total, corrupt and
missing JSON files, duplicate destination records, and PDF generation
with unique filenames.

---

## 10. Diagrams

All diagrams are in `docs/uml/` as SVG (they open in any browser) and
are also embedded as Mermaid diagrams in `README.md` section F.

| File | Shows |
| --- | --- |
| `docs/uml/system-architecture.svg` | Layers, modules and data flow |
| `docs/uml/trip-planning-workflow.svg` | Trip planning activity flow |
| `docs/uml/budget-management-workflow.svg` | Budget management activity flow |
| `docs/uml/uml-use-case.svg` | Use case diagram (14 use cases, one actor) |
| `docs/uml/uml-class.svg` | Class diagram (real classes, attributes, methods, relationships) |
| `docs/uml/trip-calculation-sequence.svg` | Sequence diagram for trip cost calculation |

---

## 11. Limitations and notes

- **Estimates only.** Trip costs come from `data/destinations.json` and
  are estimates, not live market prices. There is no online price lookup.
- **CLI only.** The application is a terminal program. `web/` is a
  static project preview page, not a running web app.
- **Single user, local data.** Budgets and trips are stored in local JSON
  files; there is no login, no multi-user support and no cloud sync.
- **No live totals while typing.** Costs are calculated when a plan is
  created or modified, not keystroke by keystroke.
- **PDFs are generated on demand** and only for confirmed trip plans.
- **Currency is PKR throughout.** There is no currency conversion.
- **Travellers are capped at 20 and trips at 30 days** by the validators.
- **No license file.** The project is shared without a license (all
  rights reserved by default); see `README.md` section O.

---

## 12. Future improvements

See `README.md` section N for the full list. In short: live price
updates, multi-currency support, trip history search and filters,
recurring monthly budgets, charts in the PDF reports, CSV/Excel export,
and a web interface built on the existing services.
