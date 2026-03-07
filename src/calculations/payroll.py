from __future__ import annotations

from typing import Dict, List

from src.calculations.leave import assignment_to_pay_factor
from src.calculations.tax import annual_income_tax
from src.models import LeaveAssignment


def monthly_gross_from_annual(annual: float) -> float:
    return annual / 12.0


def monthly_parent_pay(
    annual_salary: float,
    parent_key: str,
    month: str,
    year_cfg: Dict,
    defaults: Dict,
    leave_assignments: List[LeaveAssignment],
) -> Dict[str, float]:
    base = monthly_gross_from_annual(annual_salary)
    year = int(month.split("-")[0])
    month_ix = int(month.split("-")[1])
    avg_weekly = annual_salary / 52.0
    daily_wage = avg_weekly / 5.0

    factors = []
    for a in leave_assignments:
        if a.week_start.year != year or a.week_start.month != month_ix:
            continue
        leave_type = a.father_type if parent_key == "father" else a.mother_type
        leave_pct = a.father_pct if parent_key == "father" else a.mother_pct
        factors.append(assignment_to_pay_factor(parent_key, leave_type, leave_pct, defaults, daily_wage))
    factor = sum(factors) / len(factors) if factors else 1.0

    gross = base * factor
    holiday = 0.0
    bonus = 0.0
    if month_ix == 5:
        holiday = base * defaults["defaults"][parent_key].get("holiday_allowance_pct", 8.0) / 100.0
    if month_ix == 12 and defaults["defaults"][parent_key].get("year_end_bonus_enabled", False):
        bonus = base * defaults["defaults"][parent_key].get("year_end_bonus_pct", 0.0) / 100.0

    annual_equiv = (gross + holiday + bonus) * 12 / (1 + (1 if month_ix == 5 else 0) + (1 if month_ix == 12 and bonus else 0))
    annual_tax = annual_income_tax(annual_equiv, year_cfg, has_iack=(parent_key == "mother"))["net_tax"]
    withholding = annual_tax / 12.0
    net = gross + holiday + bonus - withholding

    return {
        "gross": gross,
        "holiday": holiday,
        "bonus": bonus,
        "withholding": withholding,
        "net": net,
        "factor": factor,
    }
