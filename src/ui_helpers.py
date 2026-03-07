from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from typing import Dict, List

from src.models import ChildcareAssignment, LeaveAssignment, Scenario


def load_yaml(path: str) -> Dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_all_config() -> Dict:
    defaults = load_yaml("config/defaults.yaml")
    return {
        **defaults,
        "tax_tables": load_yaml("data/tax_tables_2026_2027.yaml"),
        "kot_tables": load_yaml("data/kot_tables_2026_2027.yaml"),
        "school_holidays": load_yaml("data/school_holidays_nl_2026_2027.yaml"),
        "provider_defaults": load_yaml("data/provider_defaults.yaml"),
    }


def scenario_to_jsonable(s: Scenario) -> Dict:
    return {
        "name": s.name,
        "settings": s.settings,
        "leave_assignments": [{**asdict(a), "week_start": a.week_start.isoformat()} for a in s.leave_assignments],
        "childcare_assignments": [asdict(a) for a in s.childcare_assignments],
    }


def scenario_from_jsonable(d: Dict) -> Scenario:
    leaves = [LeaveAssignment(week_start=date.fromisoformat(x["week_start"]), father_type=x["father_type"], father_pct=x["father_pct"], mother_type=x["mother_type"], mother_pct=x["mother_pct"]) for x in d.get("leave_assignments", [])]
    cc = [ChildcareAssignment(**x) for x in d.get("childcare_assignments", [])]
    return Scenario(name=d["name"], settings=d["settings"], leave_assignments=leaves, childcare_assignments=cc)


def monthly_results_df(monthly_results: List):
    import pandas as pd

    return pd.DataFrame([asdict(x) for x in monthly_results])
