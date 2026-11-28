# Smart Life Planner

## Pakistan Trip Planner & Monthly Budget Manager

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Tests](https://img.shields.io/badge/tests-342%20passed-brightgreen)

---

## A. Project Title and Introduction

**Smart Life Planner** is a menu-driven Python application with two
modules: a **Pakistan Trip Planner** that plans a trip inside your budget,
and a **Monthly Budget Manager** that tracks a month's planned and actual
spending.

**Purpose.** To give one simple tool for two everyday money questions:
*"Can I afford this trip?"* and *"Where did my money go this month?"*

**Problem it solves.** Planning a trip in Pakistan usually means guessing
costs in your head — transport, hotel rooms, food, activities — and
finding out too late that the trip does not fit the budget. Monthly
spending is just as hard to track without a tool that separates what you
*planned* to spend from what you *actually* spent. Smart Life Planner
calculates the full estimated trip cost from real destination data, gives
an honest feasibility verdict, suggests cheaper alternatives when the
trip is over budget, and keeps monthly budgets, categories and expenses
in one place with PDF reports.

**Main objectives.**

1. Calculate a complete, transparent trip cost (transport, accommodation,
   food, activities, miscellaneous, 5% emergency allowance) from
   destination data — no hidden or hardcoded totals.
2. Judge feasibility honestly: Within Budget, Exactly Within Budget,
   or Over Budget — and calculate cheaper alternatives live when the
   trip does not fit.
3. Let the user change any trip input, preview the recalculated plan,
   and confirm or cancel the change.
4. Manage monthly budgets (Home & Kitchen / Personal Finance) with
   planned vs. actual expenses, savings and overspending detection.
5. Persist everything in JSON and generate professional PDF reports
   with a developer footer and page numbers on every page.
6. Prove it all with an automated pytest suite (342 tests, all passing).

> **Note on costs:** all trip costs are **estimates** based on the rates
> in `data/destinations.json`. They are not guaranteed market prices;
> actual costs vary by season, availability and provider.

---

## B. Topic Key Points

- **Pakistan Trip Planning** — 10 destinations across Mountains,
  Historical Places and Lakes & Nature, with per-person and per-room
  cost data.
- **Monthly Budget Management** — Home & Kitchen and Personal Finance
  budgets with planned categories and actual expenses.
- **Budget Optimization** — when a trip is over budget, five kinds of
  alternatives are calculated live from the real cost model (bigger
  budget, fewer travellers, shorter trip, another destination, cheaper
  preferences), ranked best-first.
- **Expense Tracking** — add, update and delete expenses; category-wise
  totals; overspending detection; savings and savings percentage.
- **JSON Data Persistence** — trips, budgets and the report index are
  stored in `data/`; missing, empty or corrupt files load as safe
  defaults instead of crashing the app.
- **Object-Oriented Programming** — models (`Destination`, `TripPlan`,
  `MonthlyBudget`, `Expense`), services, and inheritance
  (`HomeKitchenBudget` / `PersonalFinanceBudget` extend `MonthlyBudget`).
- **Python Collections** — `Counter`, `defaultdict`, `deque` and
  `namedtuple` used meaningfully in `services/budget_manager.py`
  (plus a `set` for destination de-duplication in `DataManager`).
- **Exception Handling** — validators raise `ValueError` with
  user-facing messages; the menu re-prompts instead of crashing.
- **Automated Testing** — 342 pytest tests across 8 files, including
  boundary cases (zero nights, exact budget, one rupee over/under).
- **PDF Report Generation** — reportlab A4 reports for trips and
  monthly budgets, with unique filenames and a developer footer with
  page numbers on every page.

---

## C. Features

### <img src="docs/icons/mountain.svg" width="22" height="22" alt=""> Module A — Pakistan Trip Planner

- **Destination database** (`data/destinations.json`): 10 destinations
  with estimated transport, accommodation, food, activities and
  miscellaneous costs, plus room capacity.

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

- **User input:** budget, travellers (1–20), destination category
  (Mountains / Historical Places / Lakes & Nature / Any), destination,
  departure city, days (1–30), nights (0–days), travel category and
  transport / accommodation preference (Budget / Standard / Premium).
- **Automatic calculation:** transport (with preference multipliers
  1.0 / 1.5 / 2.5), rooms (`ceil(travellers / room capacity)`, at least
  1), accommodation (multipliers 1.0 / 1.6 / 2.8), food, activities,
  miscellaneous, 5% emergency allowance, total and per-person cost.
- **Zero-night trips** cost zero accommodation, and the itinerary says
  so ("Day trip — return the same evening").
- **Feasibility:** Within Budget / Exactly Within Budget / Over Budget,
  with remaining budget or shortage shown.
- **Intelligent alternatives** when over budget — calculated live, never
  hardcoded: increase the budget, fewer travellers, shorter trip, another
  destination, cheaper transport/accommodation. The user can apply one
  through the same preview/confirm step.
- **Dynamic modification:** change budget, travellers, destination,
  days, nights, preferences or departure city; the whole plan is
  recalculated and shown as a preview; confirm applies it, cancel
  leaves the plan unchanged.
- **Day-wise itinerary** with activities suited to the destination's
  category.
- **Save and retrieve:** only confirmed plans are saved
  (`data/trips.json`); previous confirmed trips and previous PDF reports
  can be viewed from the main menu.

### <img src="docs/icons/wallet.svg" width="22" height="22" alt=""> Module B — Monthly Budget Manager

- **Monthly budgets** for a month (`YYYY-MM`) and a type:
  Home & Kitchen or Personal Finance. The same month/type pair cannot
  be created twice.
- **11 default categories per type** (for example Grocery, Electricity,
  Rent for Home & Kitchen; Shopping, Education, Entertainment for
  Personal Finance) plus **custom categories**.
- **Planned vs. actual:** set a planned amount per category; the planned
  total can never exceed the budget total.
- **Expense CRUD:** add, update and delete expenses. Adding an expense
  to an unknown category auto-adds that category (planned 0).
- **Totals and summaries:** total planned, total actual, remaining
  balance, unallocated amount, savings and savings percentage.
- **Overspending detection:** categories where actual spending passed
  the planned amount are flagged in the summary and in the PDF.
  Overspending is detected, never blocked.
- **Previous records:** open any saved monthly budget; list previous
  PDF reports from the main menu.

### <img src="docs/icons/check-circle.svg" width="22" height="22" alt=""> General

- Menu-driven CLI: 1 Trip Planner · 2 Budget Manager ·
  3 Previous Reports · 4 Developer Information · 5 Exit.
- Input validation everywhere — invalid input re-prompts with a clear
  message instead of crashing.
- PDF reports with developer footer and page numbers on every page,
  and unique filenames that never overwrite an existing report.

---

## D. Technologies Used

| Technology | Version / detail | Used for |
| --- | --- | --- |
| Python | 3.10+ (developed and tested on Python 3.12.3) | The whole application |
| reportlab | 4+ (tested with 5.1.2) | PDF report generation |
| pytest | 8+ (tested with 9.2.0) | Automated testing |
| JSON (stdlib) | — | Data persistence (`data/`) |
| Python collections (stdlib) | `Counter`, `defaultdict`, `deque`, `namedtuple` | Budget totals, grouping, activity log, summaries |
| Git & GitHub | — | Version control and hosting |

No web framework, no database server, no other dependencies.
`requirements.txt` contains only `pytest` and `reportlab`.

---

## E. Project Architecture

```
python-smart-life-planner/
├── main.py                 # CLI menu, prompts, display
├── requirements.txt        # pytest, reportlab
├── README.md
├── requirment.md           # project requirements
├── config/
│   └── developer.json      # developer info (name, GitHub, email, version)
├── models/                 # Destination, TripPlan, MonthlyBudget, Expense
├── services/               # TripPlanner, TripCalculator, FeasibilityChecker,
│                           # TripOptimizer, BudgetManager, ReportGenerator
├── utils/                  # validators, calculations, data_manager
├── pdf/
│   └── pdf_generator.py    # reportlab PDF reports
├── data/                   # destinations.json, trips.json, budgets.json, reports.json
├── reports/                # generated PDFs (created at runtime)
├── docs/
│   ├── uml/                # 6 SVG diagrams
│   ├── screenshots/        # PDF report + web UI screenshots
│   ├── icons/              # 9 SVG line icons used in this README
│   ├── sample-reports/     # sample trip + budget PDFs
│   └── project-documentation.md
├── web/                    # HTML project preview (index.html, style.css, script.js)
│   └── app/                # working web UI (index.html, style.css, app.js)
└── tests/                  # 342 pytest tests in 8 files
```

### Module responsibilities

| Module | Responsibility |
| --- | --- |
| `main.py` | Menu and prompts only: `main()`, `trip_flow()`, `budget_flow()`, `view_reports()`, `developer_information()`, the `ask_*()` input helpers, `print_breakdown()`, `print_itinerary()`. No cost logic lives here. |
| `models/destination.py` | `Destination`: one place and its estimated costs; `from_dict()` / `to_dict()`. |
| `models/trip.py` | `TripPlan`: one trip (choices, breakdown, feasibility, itinerary, status `draft`/`confirmed`); derived properties `total_cost`, `cost_per_person`, `remaining_budget`. |
| `models/budget.py` | `MonthlyBudget` + subclasses `HomeKitchenBudget` / `PersonalFinanceBudget` (only the default categories differ). All totals are derived, never stored. |
| `models/expense.py` | `Expense`: one actual spending record. |
| `services/trip_planner.py` | `TripPlanner`: list/find destinations, `create_plan()`, `recalculate()`, `preview_changes()` (builds a new plan, original untouched), `confirm_changes()` / `cancel_changes()`, `confirm_plan()`, `generate_itinerary()`. |
| `services/trip_calculator.py` | `TripCalculator.calculate()`: the full cost breakdown, multipliers and the 5% emergency allowance. |
| `services/feasibility_checker.py` | `FeasibilityChecker.check()` / `remaining()` / `shortage()`. |
| `services/trip_optimizer.py` | `TripOptimizer.suggest_alternatives()` and the five single-kind methods; ranking is same destination first, then more travellers, then more days, then lower total. |
| `services/budget_manager.py` | `BudgetManager`: budgets, categories, expenses, `monthly_summary()` (`MonthlySummary` namedtuple), `Counter` totals, `defaultdict` grouping, `deque(maxlen=20)` activity log. |
| `services/report_generator.py` | `ReportGenerator`: report ids (`SLP-TRIP-20261128-268F`), `trip_report_data()` / `budget_report_data()`, the reports index. |
| `utils/data_manager.py` | `DataManager`: the **only** class that touches `data/` — load/save JSON, missing/empty/corrupt files load as defaults, bad destination records are skipped. |
| `utils/validators.py` | All input validation (`validate_travellers`, `validate_days`, `validate_nights`, `validate_month`, `validate_amount`, `validate_choice`, …). |
| `utils/calculations.py` | Pure helpers: `rooms_needed()`, `emergency_allowance()`, `format_pkr()`, `percentage()`. |
| `pdf/pdf_generator.py` | `PDFGenerator`: renders report-data dicts into A4 PDFs; footer with developer credit and page number on every page; unique filenames. Never imports models or services. |
| `config/developer.json` | Developer details (app name, developer, email, GitHub username, version) — read by the app and the PDF footer. |

Data flows one way: menu → services → models/utils → JSON files / PDFs.
Full detail: [`docs/project-documentation.md`](docs/project-documentation.md).

---

## F. UML Diagrams

All diagrams describe the **actual implemented code** — real class
names, methods and flows. Standalone SVG versions are in
[`docs/uml/`](docs/uml/).

### Use Case Diagram

```mermaid
flowchart LR
    User((User))
    subgraph SLP["Smart Life Planner"]
        UC1([Plan a Trip])
        UC2([Calculate Trip Cost])
        UC3([Check Budget Feasibility])
        UC4([Get Cheaper Alternatives])
        UC5([Modify Trip Plan])
        UC6([Confirm & Save Trip])
        UC7([Generate Trip PDF Report])
        UC8([Create Monthly Budget])
        UC9([Manage Expense Categories])
        UC10([Add / Update / Delete Expense])
        UC11([View Budget Summary])
        UC12([Generate Budget PDF Report])
        UC13([View Previous Reports])
        UC14([View Developer Information])
    end
    User --> UC1
    User --> UC2
    User --> UC3
    User --> UC4
    User --> UC5
    User --> UC6
    User --> UC7
    User --> UC8
    User --> UC9
    User --> UC10
    User --> UC11
    User --> UC12
    User --> UC13
    User --> UC14
```

### Class Diagram

```mermaid
classDiagram
    class Destination {
        +str name
        +str region
        +str category
        +float transport_cost_per_person
        +float accommodation_cost_per_room_per_night
        +float food_cost_per_person_per_day
        +float activities_cost_per_person
        +float misc_cost_per_person
        +int room_capacity
        +from_dict(data)
        +to_dict()
    }
    class TripPlan {
        +str destination_name
        +str departure_city
        +int travellers
        +int days
        +int nights
        +float budget
        +str travel_category
        +str transport_preference
        +str accommodation_preference
        +str status
        +dict cost_breakdown
        +str feasibility
        +list itinerary
        +total_cost
        +cost_per_person
        +remaining_budget
        +from_dict(data)
        +to_dict()
    }
    class MonthlyBudget {
        +str budget_id
        +str month
        +str budget_type
        +float total_amount
        +dict categories_planned
        +list expenses
        +new(month, type, total)
        +from_dict(data)
        +to_dict()
        +total_planned()
        +total_actual()
        +remaining_balance()
        +savings()
        +savings_percentage()
        +category_summary()
        +overspending_categories()
    }
    class HomeKitchenBudget {
        +list DEFAULT_CATEGORIES
    }
    class PersonalFinanceBudget {
        +list DEFAULT_CATEGORIES
    }
    class Expense {
        +str expense_id
        +str category
        +str description
        +float amount
        +str date
        +new(category, description, amount)
        +from_dict(data)
        +to_dict()
    }
    class TripCalculator {
        +calculate(destination, travellers, days, nights, ...)
    }
    class FeasibilityChecker {
        +check(total_cost, budget)
        +remaining(total_cost, budget)
        +shortage(total_cost, budget)
    }
    class TripOptimizer {
        +suggest_alternatives(...)
        +suggest_budget_increase(...)
        +suggest_fewer_travellers(...)
        +suggest_shorter_trip(...)
        +suggest_other_destinations(...)
        +suggest_cheaper_preferences(...)
    }
    class TripPlanner {
        +create_plan(...)
        +recalculate(plan)
        +preview_changes(plan, changes)
        +confirm_changes(plan, preview)
        +cancel_changes(preview)
        +confirm_plan(plan)
        +generate_itinerary(plan)
    }
    class BudgetManager {
        +create_budget(month, type, total)
        +add_expense(...)
        +update_expense(...)
        +delete_expense(...)
        +monthly_summary(budget)
    }
    class DataManager {
        +load_json(path, default)
        +save_json(path, data)
        +load_destinations()
        +load_trips()
        +save_trips(trips)
        +load_budgets()
        +save_budgets(budgets)
    }
    class ReportGenerator {
        +new_report_id(kind)
        +trip_report_data(plan)
        +budget_report_data(budget, summary)
        +record_report(meta)
    }
    class PDFGenerator {
        +generate_trip_pdf(report_data)
        +generate_budget_pdf(report_data)
    }
    MonthlyBudget <|-- HomeKitchenBudget
    MonthlyBudget <|-- PersonalFinanceBudget
    TripPlan --> Destination : references
    MonthlyBudget *-- Expense : contains
    TripPlanner --> TripCalculator : uses
    TripPlanner --> FeasibilityChecker : uses
    TripPlanner --> TripOptimizer : uses
    TripPlanner --> DataManager : uses
    TripPlanner --> TripPlan : creates
    BudgetManager --> MonthlyBudget : manages
    BudgetManager --> DataManager : uses
    ReportGenerator --> DataManager : uses
```

### Activity Diagram — Trip Planning

```mermaid
flowchart TD
    A([Start — Main menu → 1. Trip Planner]) --> B[Enter budget and travellers]
    B --> C[Choose category → pick destination]
    C --> D[Enter departure city, days, nights, preferences]
    D --> E[TripPlanner.create_plan]
    E --> F[TripCalculator.calculate → breakdown]
    F --> G[FeasibilityChecker.check → verdict]
    G --> H[Show breakdown + itinerary]
    H --> I[Trip options menu]
    I --> J{Choice?}
    J -->|1 Modify| K[preview_changes → confirm / cancel]
    J -->|4 Alternatives| L[TripOptimizer.suggest_alternatives]
    J -->|5 Confirm & save| M[confirm_plan → data/trips.json]
    J -->|6 Back| N([End — plan not saved])
    K --> I
    L --> I
    M --> O[Offer PDF → generate_trip_pdf]
    O --> P([End])
```

### Activity Diagram — Monthly Budget Management

```mermaid
flowchart TD
    A([Start — Main menu → 2. Budget Manager]) --> B[Create new budget]
    A --> E[Open existing budget]
    B --> C[month, type, total amount]
    E --> D[Budget menu — 12 options]
    C --> D
    D --> F[Manage categories]
    D --> G[Manage expenses]
    D --> H[View summary]
    D --> I[Monthly financial report]
    D --> J[Generate PDF]
    F --> D
    G --> D
    H --> D
    I --> D
    J --> D
    D --> K([Back to main menu])
```

### Sequence Diagram — Trip Cost Calculation

```mermaid
sequenceDiagram
    actor User
    participant M as main.py
    participant TP as TripPlanner
    participant TC as TripCalculator
    participant FC as FeasibilityChecker
    participant TO as TripOptimizer
    participant DM as DataManager
    participant RG as ReportGenerator
    participant PG as PDFGenerator
    User->>M: 1. Pakistan Trip Planner
    M->>TP: create_plan(...)
    TP->>TC: calculate(...)
    TC-->>TP: return breakdown
    TP->>FC: check(total, budget)
    FC-->>TP: return Within / Exactly / Over Budget
    TP->>TP: generate_itinerary()
    TP-->>M: return TripPlan (draft)
    alt Over Budget
        M->>TO: suggest_alternatives(...)
        TO-->>M: return alternatives
    end
    M->>TP: confirm_plan(plan)
    TP->>DM: save_trips(trips)
    DM-->>TP: return saved
    M->>RG: trip_report_data(plan)
    RG-->>M: return report_data
    M->>PG: generate_trip_pdf(report_data)
    PG-->>M: return PDF path
```

### SVG versions

- [System architecture](docs/uml/system-architecture.svg)
- [Trip planning workflow](docs/uml/trip-planning-workflow.svg)
- [Budget management workflow](docs/uml/budget-management-workflow.svg)
- [UML use case diagram](docs/uml/uml-use-case.svg)
- [UML class diagram](docs/uml/uml-class.svg)
- [Trip calculation sequence diagram](docs/uml/trip-calculation-sequence.svg)

---

## G. Installation Guide

### Requirements

- Python **3.10 or newer** (developed and tested on Python 3.12.3).
- Git.
- No other setup — destination data ships in `data/destinations.json`.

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

### Run the tests

```bash
pytest -v
```

> **Note:** `data/trips.json`, `data/budgets.json` and `data/reports.json`
> start empty (`[]`) and are git-ignored, so your own trips and budgets
> are never committed. Generated PDFs go to `reports/` (also ignored).

---

## H. Application Screenshots and SVG Images

### Web UI — Trip Planner (working UI preview)

![Smart Life Planner web UI — Trip Planner](docs/screenshots/ui-trip-planner.png)

*Trip Planner in the working web UI — all 10 destinations, Hunza selected, PKR 203,700 estimated total (4 travellers, 5 days, 4 nights, Standard).*

![Smart Life Planner web UI — Trip Planner on mobile](docs/screenshots/ui-trip-planner-mobile.png)

*The same Trip Planner on a mobile screen.*

**Try the working UI live:** [awaishasan.github.io/python-smart-life-planner/web/app/](https://awaishasan.github.io/python-smart-life-planner/web/app/) — the full app (Trip Planner, Budget Manager, Previous Reports, Developer Info) running in the browser. Trips and budgets are saved in your browser's local storage; costs are the same estimates as the Python app.

### System architecture

![System architecture](docs/uml/system-architecture.svg)

### Trip planning workflow

![Trip planning workflow](docs/uml/trip-planning-workflow.svg)

### Budget management workflow

![Budget management workflow](docs/uml/budget-management-workflow.svg)

### UML use case diagram

![UML use case diagram](docs/uml/uml-use-case.svg)

### UML class diagram

![UML class diagram](docs/uml/uml-class.svg)

### Trip calculation sequence diagram

![Trip calculation sequence diagram](docs/uml/trip-calculation-sequence.svg)

### PDF report screenshots (real output)

![Trip PDF report, first page](docs/screenshots/trip_report-1.png)

*Trip PDF report — first page (Hunza trip).*

![Budget PDF report, first page](docs/screenshots/budget_report-1.png)

*Monthly budget PDF report — first page.*

### Sample PDF reports (full files)

- [SmartLifePlanner_Trip_Hunza_Sample.pdf](docs/sample-reports/SmartLifePlanner_Trip_Hunza_Sample.pdf) — trip report for the Hunza demo (PKR 203,700, Within Budget).
- [SmartLifePlanner_Budget_2026-11_Sample.pdf](docs/sample-reports/SmartLifePlanner_Budget_2026-11_Sample.pdf) — monthly report for the 2026-11 Home & Kitchen demo (total PKR 150,000, actual PKR 20,500, savings PKR 129,500).

Both were generated by the application's own PDF generator from the demo data in section I.

### SVG icons

Small line icons used in this README live in [`docs/icons/`](docs/icons/): <img src="docs/icons/mountain.svg" width="20" height="20" alt="Trip"> trip, <img src="docs/icons/wallet.svg" width="20" height="20" alt="Budget"> budget, <img src="docs/icons/file-text.svg" width="20" height="20" alt="Reports"> reports, <img src="docs/icons/file-pdf.svg" width="20" height="20" alt="PDF"> PDF, <img src="docs/icons/check-circle.svg" width="20" height="20" alt="Tests"> tests, <img src="docs/icons/terminal.svg" width="20" height="20" alt="Install"> installation, <img src="docs/icons/layers.svg" width="20" height="20" alt="Architecture"> architecture, <img src="docs/icons/user.svg" width="20" height="20" alt="Developer"> developer, <img src="docs/icons/image.svg" width="20" height="20" alt="Screenshots"> screenshots.

---

## I. Application Output / Previous Output

Real outputs captured on **28 November 2026** by running
`python main.py`. File paths shown are from the machine where the demo
was run; on your machine they will point at your own project folder.

### Main menu

```
==============================================================
                      Smart Life Planner
  Plan trips across Pakistan and manage your monthly budget.
==============================================================

--- Main Menu ---
  1. Pakistan Trip Planner
  2. Monthly Budget Manager
  3. View Previous Reports
  4. Developer Information
  5. Exit
Your choice:
```

### Trip planning input — invalid input is caught and re-prompted

```
Enter your budget (PKR):   !! budget must be greater than zero, got -5000.0.
Enter your budget (PKR):   !! budget must be a number, got 'abc'.
Enter your budget (PKR):
```

### Trip cost breakdown — Hunza, 4 travellers, 5 days, 4 nights, all Standard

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
  Budget: PKR 100,000
  SHORTAGE: PKR 103,700 over budget
  Feasibility: Over Budget
  Note: all costs are estimates, not guaranteed prices.
```

### Budget feasibility result and alternative recommendations

With a PKR 100,000 budget the same trip is **Over Budget**, and the
optimiser suggests three fitting alternatives:

```
--- Cheaper alternatives (all fit the budget) ---
  1. [increase_budget] Increase budget to PKR 203,700 (add PKR 103,700) - total PKR 203,700, remaining PKR 0
  2. [change_destination] Visit Murree instead of Hunza - total PKR 81,060 - total PKR 81,060, remaining PKR 18,940
  3. [change_destination] Visit Nathiagali instead of Hunza - total PKR 94,290 - total PKR 94,290, remaining PKR 5,710
```

Changing the budget to PKR 250,000 and previewing gives a
**Within Budget** plan — and cancelling leaves the plan unchanged:

```
--- Preview of the changed plan ---
  Budget: PKR 250,000
  Remaining budget: PKR 46,300
  Feasibility: Within Budget
Confirm these changes? (y/n): Changes cancelled. The plan is unchanged.
```

(The preview shows the full breakdown, identical to the one above
except for the budget, remaining amount and feasibility.)

With a PKR 300,000 budget the same trip is **Within Budget**
(remaining PKR 96,300) and can be confirmed:

```
Plan confirmed and saved. Status: confirmed.
Generate the PDF trip report? (y/n): PDF saved: /home/hatch/workspace/goals/smart-life-planner-final-project/files/smart-life-planner/python-smart-life-planner/reports/SmartLifePlanner_Trip_SLP-TRIP-20261128-268F.pdf
```

### Day-wise itinerary (same Hunza trip)

```
--- Day-wise Itinerary: Hunza (5 days, 4 nights) ---
Day 1: Departure from Islamabad - arrival in Hunza
  - Depart from Islamabad in the morning
  - Travel to Hunza (Gilgit-Baltistan)
  - Arrive in Hunza and settle in
  - Check in to the hotel
  - Evening leisure - explore the nearby area
Day 2: Explore Hunza - Day 2
  - Visit scenic viewpoints and enjoy the mountain views
  - Go for a guided hike on nearby trails
  - Explore the local bazaar and shop for handicrafts
  - Experience the culture and food of Gilgit-Baltistan
Day 3: Explore Hunza - Day 3
  - Visit scenic viewpoints and enjoy the mountain views
  - Go for a guided hike on nearby trails
  - Explore the local bazaar and shop for handicrafts
  - Experience the culture and food of Gilgit-Baltistan
Day 4: Explore Hunza - Day 4
  - Visit scenic viewpoints and enjoy the mountain views
  - Go for a guided hike on nearby trails
  - Explore the local bazaar and shop for handicrafts
  - Experience the culture and food of Gilgit-Baltistan
Day 5: Return to Islamabad
  - Check out from the hotel
  - Last sightseeing around Hunza
  - Return journey to Islamabad
```

### Monthly budget summary and expense output

Home & Kitchen budget for 2026-11, total PKR 150,000; Grocery planned
PKR 40,000; expenses: Electricity PKR 15,000, Grocery PKR 5,500.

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

### PDF generation confirmation

```
PDF saved: /home/hatch/workspace/goals/smart-life-planner-final-project/files/smart-life-planner/python-smart-life-planner/reports/SmartLifePlanner_Budget_SLP-BUDGET-20261128-AA4D.pdf
```

### Previous reports and developer information

```
==============================================================
Previous Reports
==============================================================
  1. [trip] Pakistan Trip Plan - Hunza
      Report ID: SLP-TRIP-20261128-268F | File: SmartLifePlanner_Trip_SLP-TRIP-20261128-268F.pdf | Created: 2026-11-28T06:10:59

==============================================================
Developer Information
==============================================================
  App:       Smart Life Planner v1.0.0
  Developer: Awais Hassan
  GitHub:    Awaishasan
  Email:     muhammadawaishassan1@gmail.com
```

---

## J. Test Cases Along With Results

Test command (from the project root, with the virtual environment
activated):

```bash
pytest -v
```

**Actual result — run on 28 November 2026, Python 3.12.3:**

| | |
| --- | --- |
| Total tests | **342** |
| Passed | **342** |
| Failed | **0** |
| Skipped | **0** |
| Time | 0.91 s |

### Test-case table

Every row maps to real test functions in `tests/`. Status is the
result of the actual pytest run above — nothing here is claimed
without being executed.

| Test ID | Test Scenario | Expected Result | Actual Result | Status |
| --- | --- | --- | --- | --- |
| T01 | Valid trip input | `create_plan()` returns a draft plan with cost breakdown, feasibility verdict and itinerary | Draft plan created; breakdown, feasibility and itinerary all present (`test_create_plan_computes_breakdown_feasibility_itinerary`) | ✅ Passed |
| T02 | Invalid destination | Unknown destination is rejected (no plan, clear error) | `find_destination("Atlantis")` returns `None`; `recalculate()` raises `ValueError` (`test_find_destination_unknown_returns_none`, `test_recalculate_invalid_destination_raises`) | ✅ Passed |
| T03 | Negative budget | Negative budget is rejected | `validate_positive_number(-5000)` raises `ValueError`; the CLI re-prompts: `!! budget must be greater than zero, got -5000.0.` (`test_validate_positive_number_invalid`) | ✅ Passed |
| T04 | Zero travellers | Zero travellers is rejected | `validate_travellers(0)` raises `ValueError` (`test_validate_travellers_invalid`, `test_create_plan_invalid_travellers_raises`) | ✅ Passed |
| T05 | Zero nights | Accommodation is PKR 0 and the itinerary has no overnight wording | Accommodation `0.0` for 0 nights; itinerary says "Day trip — return the same evening" (`test_zero_nights_gives_zero_accommodation`, `test_itinerary_zero_nights_has_no_overnight_wording`) | ✅ Passed |
| T06 | Exact budget match | Total equal to budget is "Exactly Within Budget" | `check(100000, 100000)` returns `"Exactly Within Budget"` (`test_exactly_within_budget`) | ✅ Passed |
| T07 | Over-budget trip | Total above budget is "Over Budget" with the shortage shown | Hunza 4 travellers, 5 days, 4 nights = PKR 203,700 vs PKR 100,000 budget → `"Over Budget"`, shortage PKR 103,700 (`test_over_budget`, `test_create_plan_over_budget_feasibility`) | ✅ Passed |
| T08 | Trip optimization | Fitting alternatives are suggested, ranked best-first | Alternatives: increase budget to PKR 203,700; Murree PKR 81,060; Nathiagali PKR 94,290 (`test_suggest_alternatives_nathiagali_case_contents`, `test_increase_budget_for_hunza`) | ✅ Passed |
| T09 | Dynamic trip modification | Changing an input recalculates the whole plan; confirming applies it | Preview with budget PKR 250,000 recalculates to Within Budget, remaining PKR 46,300; `confirm_changes()` applies the preview (`test_preview_changes_recalculates_total`, `test_confirm_changes_applies_preview_values`) | ✅ Passed |
| T10 | Cancelled modification | Cancelling leaves the plan unchanged | `cancel_changes()` returns `None` and the original plan is untouched (`test_cancel_changes_returns_none_and_plan_unchanged`) | ✅ Passed |
| T11 | JSON save and load | Trips and budgets round-trip through JSON unchanged | Save then load returns equal records (`test_trips_save_load_roundtrip`, `test_budgets_save_load_roundtrip`, `test_save_json_roundtrip_and_creates_parent_dirs`) | ✅ Passed |
| T12 | Expense addition | Adding an expense records it and updates totals | Expense recorded; total actual increases by the amount (`test_add_expense_returns_expense_and_updates_totals`) | ✅ Passed |
| T13 | Expense update | Updating changes only the given fields | Amount/description/category update correctly (`test_update_expense_changes_amount_and_description`, `test_update_expense_can_change_category`) | ✅ Passed |
| T14 | Expense deletion | Deleting removes the expense; deleting again reports not found | First delete returns `True`, second returns `False` (`test_delete_expense_true_then_false`) | ✅ Passed |
| T15 | Overspending detection | A category over its plan is flagged | Electricity (planned PKR 0, actual PKR 15,000) appears in `overspending_categories()` (`test_overspending_categories`) | ✅ Passed |
| T16 | Monthly savings calculation | Savings and savings % are computed from totals | Savings PKR 129,500 (86.3%) for the 2026-11 example (`test_totals_savings_and_percentage_math`, `test_monthly_summary_values`) | ✅ Passed |
| T17 | PDF generation | Trip and budget PDFs are created with unique names and a footer on every page | PDF files created; second generation gets a unique filename; footer text present on every page (`test_generate_trip_pdf_creates_file`, `test_generate_budget_pdf_creates_file`, `test_trip_pdf_footer_on_every_page`, `test_budget_pdf_footer_on_every_page`) | ✅ Passed |
| T18 | Invalid input handling | Non-numeric and out-of-range input is rejected with a clear message | `'abc'` as a budget gives `!! budget must be a number`; invalid month/choice raise `ValueError` (`test_parse_float_input_invalid`, `test_validate_month_invalid`, `test_validate_choice_invalid`) | ✅ Passed |

### Tests per file

| File | Test functions | Covers |
| --- | --- | --- |
| `tests/test_trip_planner.py` | 27 | Plan creation, preview/confirm/cancel, itinerary, confirmed-plan storage |
| `tests/test_trip_calculator.py` | 22 | Exact cost values, multipliers, zero nights, rooms, invalid inputs |
| `tests/test_feasibility_checker.py` | 10 | Within / Exactly / Over Budget, remaining, shortage, boundaries |
| `tests/test_trip_optimizer.py` | 18 | All five alternative kinds, ranking, no-fit cases |
| `tests/test_budget_manager.py` | 45 | Budget CRUD, categories, expenses, totals, savings, overspending, collections use |
| `tests/test_validators.py` | 26 | Every validator, valid and invalid values |
| `tests/test_data_manager.py` | 28 | JSON round-trips, missing/empty/corrupt files, bad records |
| `tests/test_pdf_generator.py` | 19 | PDF creation, unique filenames, footer on every page, content checks |

The counts above are test functions per file. Several tests are
parametrized, so one function covers many cases and the suite runs
**342 cases in total**.

---

## K. PDF Reports

| Report | When it is generated | File | Contents |
| --- | --- | --- | --- |
| Trip report | After a trip plan is confirmed, if the user says yes | `reports/SmartLifePlanner_Trip_SLP-TRIP-<date>-<code>.pdf` | Trip details, cost breakdown, budget summary (remaining / shortage, feasibility), day-wise itinerary, estimate disclaimer |
| Budget report | Budget menu, option 11 | `reports/SmartLifePlanner_Budget_SLP-BUDGET-<date>-<code>.pdf` | Budget overview, category-wise planned/actual/difference table, summary (totals, remaining, savings, savings %, unallocated), overspending list |

- **Storage location:** `reports/` in the project folder (created at
  runtime; git-ignored, so reports are never committed).
- **Report ids** look like `SLP-TRIP-20261128-268F` (kind, date, random
  code) and are recorded in `data/reports.json`, which powers main-menu
  option 3, Previous Reports.
- **Unique filenames:** generating the same report twice never
  overwrites the first file (the second gets `-2`, `-3`, …).
- **Footer on every page:** `Developed by Awais Hassan | GitHub:
  Awaishasan | muhammadawaishassan1@gmail.com` on the left,
  `Page N` on the right.
- **Screenshots:** [`docs/screenshots/trip_report-1.png`](docs/screenshots/trip_report-1.png)
  and [`docs/screenshots/budget_report-1.png`](docs/screenshots/budget_report-1.png)
  are the first pages of reports generated by the application.
- **Sample reports (full PDFs):** [`docs/sample-reports/SmartLifePlanner_Trip_Hunza_Sample.pdf`](docs/sample-reports/SmartLifePlanner_Trip_Hunza_Sample.pdf)
  and [`docs/sample-reports/SmartLifePlanner_Budget_2026-11_Sample.pdf`](docs/sample-reports/SmartLifePlanner_Budget_2026-11_Sample.pdf) — generated by the application from the section I demo data.

---

## L. HTML Preview

A static project preview page lives in [`web/`](web/):

- `web/index.html` — introduction, features, tech stack, architecture,
  diagrams, screenshots, real application outputs, installation,
  developer information and the GitHub repository link.
- `web/style.css` — responsive, mobile-friendly styling.
- `web/script.js` — output tabs, copy buttons for install commands,
  mobile navigation toggle.

**Local preview:**

```bash
python -m http.server 8000
# then open http://localhost:8000/web/index.html
```

(Or open `web/index.html` directly in a browser.)

### GitHub Pages — live URL (verified 28 Nov 2026)

**Live preview:** [awaishasan.github.io/python-smart-life-planner/web/](https://awaishasan.github.io/python-smart-life-planner/web/)

Deployed from branch `main`, folder `/ (root)`, via Settings → Pages
(Deploy from a branch). The page was opened and confirmed loading with
its diagrams and screenshots on 28 Nov 2026.

### Working web UI — live link (verified 28 Nov 2026)

**Live UI:** [awaishasan.github.io/python-smart-life-planner/web/app/](https://awaishasan.github.io/python-smart-life-planner/web/app/)

The full app as a static web page in [`web/app/`](web/app/)
(`index.html`, `style.css`, `app.js` — plain HTML/CSS/JS, no build
step, no external assets). Same destinations, formulas, alternatives,
itinerary and budget rules as the Python app — verified against the
Python code over 1,000 cost cases with zero differences. Trips,
budgets and reports are saved in the browser's local storage. The
page was opened on 28 Nov 2026 and confirmed showing the Hunza demo
(total PKR 203,700, Within Budget).

---

## M. Developer Information

- **Developer:** Awais Hassan
- **GitHub:** [github.com/Awaishasan](https://github.com/Awaishasan)
- **Email:** [muhammadawaishassan1@gmail.com](mailto:muhammadawaishassan1@gmail.com)
- **Project repository:** [github.com/Awaishasan/python-smart-life-planner](https://github.com/Awaishasan/python-smart-life-planner)
- **HTML live preview (GitHub Pages):** [awaishasan.github.io/python-smart-life-planner/web/](https://awaishasan.github.io/python-smart-life-planner/web/)
- **Working web UI (GitHub Pages):** [awaishasan.github.io/python-smart-life-planner/web/app/](https://awaishasan.github.io/python-smart-life-planner/web/app/)

Developer details are kept in [`config/developer.json`](config/developer.json)
and appear in the footer of every generated PDF report and under
main-menu option 4, Developer Information.

---

## N. Future Improvements

Realistic next steps — **none of these are implemented yet**:

- Live price data for destinations instead of the static rates in
  `data/destinations.json`.
- Multi-currency support (costs are PKR only today).
- Trip history search and filters (by destination, month, budget).
- Recurring monthly budgets (copy last month's plan into a new month).
- Charts in the PDF reports (category spending bars, trip cost split).
- CSV / Excel export for budgets and trips.
- A web interface built on the existing services (the `web/` folder
  currently holds only a static preview page).
- Reminders for upcoming trips and monthly budget reviews.
- Backup / export of all data as a single archive.

---

## O. License

This project is shared **without a license**. That means all rights are
reserved by default: you may view the code, but reuse, modification and
redistribution require the author's permission. A license will be added
only if the author chooses one.

---

*Smart Life Planner v1.0.0 — Developed by Awais Hassan |
GitHub: [Awaishasan](https://github.com/Awaishasan) |
muhammadawaishassan1@gmail.com*
