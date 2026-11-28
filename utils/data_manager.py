"""JSON storage for Smart Life Planner.

DataManager is the only place that touches the data/ directory. It keeps
storage separate from logic: services work with model objects, and this
class converts to and from JSON. Missing, empty or corrupt files never
crash the app — they load as the given default instead.
"""

import json
from pathlib import Path

from models.budget import MonthlyBudget
from models.destination import Destination
from models.trip import TripPlan


class DataManager:
    """Load and save the app's JSON files under the project root."""

    def __init__(self, base_dir):
        self.base_dir = Path(base_dir)
        self.data_dir = self.base_dir / "data"
        self.reports_dir = self.base_dir / "reports"
        self.config_dir = self.base_dir / "config"

    # -- generic JSON -------------------------------------------------------
    def load_json(self, relative_path, default):
        """Load a JSON file; missing, empty or corrupt files give `default`."""
        path = self.base_dir / relative_path
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return default
        except OSError:
            return default
        if not text.strip():
            return default
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            return default
        return data if data is not None else default

    def save_json(self, relative_path, data):
        """Save data as indented JSON, creating parent folders as needed."""
        path = self.base_dir / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                        encoding="utf-8")
        return path

    def ensure_dir(self, relative_path):
        """Create a folder (and parents) if it does not exist; return it."""
        path = self.base_dir / relative_path
        path.mkdir(parents=True, exist_ok=True)
        return path

    # -- developer config ---------------------------------------------------
    def load_developer_config(self):
        """Developer details from config/developer.json (empty dict if bad)."""
        data = self.load_json("config/developer.json", {})
        return data if isinstance(data, dict) else {}

    # -- destinations ---------------------------------------------------------
    def load_destinations(self):
        """All destinations from data/destinations.json (skips bad records)."""
        raw = self.load_json("data/destinations.json", {})
        records = raw.get("destinations", []) if isinstance(raw, dict) else []
        destinations = []
        seen_names = set()
        for record in records:
            try:
                destination = Destination.from_dict(record)
            except (KeyError, TypeError, ValueError):
                continue  # one bad record must not lose all destinations
            # Skip duplicate names (same destination listed twice).
            if destination.name.lower() in seen_names:
                continue
            seen_names.add(destination.name.lower())
            destinations.append(destination)
        return destinations

    def emergency_allowance_pct(self):
        """Emergency allowance % from destinations.json (default 5.0)."""
        raw = self.load_json("data/destinations.json", {})
        try:
            return float(raw.get("emergency_allowance_pct", 5.0))
        except (AttributeError, TypeError, ValueError):
            return 5.0

    # -- trips ----------------------------------------------------------------
    def load_trips(self):
        """Confirmed trip plans from data/trips.json."""
        records = self.load_json("data/trips.json", [])
        trips = []
        for record in records if isinstance(records, list) else []:
            try:
                trips.append(TripPlan.from_dict(record))
            except (KeyError, TypeError, ValueError):
                continue
        return trips

    def save_trips(self, trips):
        """Save trip plans (TripPlan objects or plain dicts)."""
        records = [t.to_dict() if hasattr(t, "to_dict") else t for t in trips]
        return self.save_json("data/trips.json", records)

    # -- budgets ---------------------------------------------------------------
    def load_budgets(self):
        """Monthly budgets from data/budgets.json."""
        records = self.load_json("data/budgets.json", [])
        budgets = []
        for record in records if isinstance(records, list) else []:
            try:
                budgets.append(MonthlyBudget.from_dict(record))
            except (KeyError, TypeError, ValueError):
                continue
        return budgets

    def save_budgets(self, budgets):
        """Save monthly budgets (MonthlyBudget objects or plain dicts)."""
        records = [b.to_dict() if hasattr(b, "to_dict") else b for b in budgets]
        return self.save_json("data/budgets.json", records)

    # -- report references ------------------------------------------------------
    def load_reports(self):
        """Previous report references from data/reports.json."""
        records = self.load_json("data/reports.json", [])
        return records if isinstance(records, list) else []

    def save_reports(self, reports):
        """Save the report reference list."""
        return self.save_json("data/reports.json", list(reports))
