from __future__ import annotations

from typing import Dict, Tuple

from src.calculations.calendar_utils import month_contains_holiday_days


def kot_percentage(combined_income: float, table: Dict) -> Tuple[float, float]:
    steps = sorted(table["income_steps"], key=lambda x: x["income_up_to"])
    chosen = steps[-1]
    for s in steps:
        if combined_income <= s["income_up_to"]:
            chosen = s
            break
    return chosen["first_child_pct"], chosen["second_child_pct"]


def compute_monthly_childcare_cost(
    month: str,
    combined_income: float,
    daycare_days: int,
    bso_days: int,
    friday_sitter_hours: float,
    tables: Dict,
    providers: Dict,
    holiday_ranges: list,
    bso_mode: str = "schoolweken",
    manual_first_child: str | None = None,
) -> Dict[str, float]:
    year = month.split("-")[0]
    kot = tables[year] if year in tables else tables["2026"]
    daycare_hours = daycare_days * providers["daycare_hours_per_day"] * 4.33

    bso_school_pkg = providers["bso_schoolweek_packages"].get(str(bso_days), 0.0)
    wednesday = 1 if bso_days >= 3 else 0
    bso_school_pkg += providers["bso_wednesday_packages"].get(str(wednesday), 0.0)
    holiday_days = month_contains_holiday_days(month, holiday_ranges)
    holiday_factor = holiday_days / 30.0
    bso_holiday_extra = 0.0 if bso_mode == "complete" else holiday_factor * bso_days * 8 * providers["bso_holiday_hourly_rate"]

    daycare_gross = daycare_hours * providers["daycare_hourly_rate"]
    bso_gross = bso_school_pkg + bso_holiday_extra

    daycare_reimb_hours = min(daycare_hours, kot["monthly_hour_cap"])
    bso_hours = bso_days * 3.5 * 4.33 + (0 if bso_mode == "complete" else holiday_factor * bso_days * 8)
    bso_reimb_hours = min(bso_hours, kot["monthly_hour_cap"])

    first_pct, second_pct = kot_percentage(combined_income, kot)

    first_is_daycare = daycare_reimb_hours >= bso_reimb_hours
    if manual_first_child == "daycare":
        first_is_daycare = True
    elif manual_first_child == "bso":
        first_is_daycare = False

    day_pct = first_pct if first_is_daycare else second_pct
    bso_pct = second_pct if first_is_daycare else first_pct

    day_allowance = daycare_reimb_hours * min(providers["daycare_hourly_rate"], kot["max_hourly_daycare"]) * day_pct / 100.0
    bso_allowance = bso_reimb_hours * min(11.0, kot["max_hourly_bso"]) * bso_pct / 100.0

    babysitter = friday_sitter_hours * 4.33 * providers["babysitter_hourly_rate"]
    gross = daycare_gross + bso_gross
    allowance = day_allowance + bso_allowance
    net = max(0.0, gross - allowance)

    return {
        "daycare_gross": daycare_gross,
        "bso_gross": bso_gross,
        "gross_total": gross,
        "allowance_total": allowance,
        "net_total": net,
        "babysitter_total": babysitter,
        "first_child": "daycare" if first_is_daycare else "bso",
        "daycare_hours": daycare_hours,
        "bso_hours": bso_hours,
    }
