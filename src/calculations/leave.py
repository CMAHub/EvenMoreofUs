from __future__ import annotations

from dataclasses import asdict
from datetime import date
from typing import Dict, List

from src.models import LeaveAssignment, LeaveBalances


def init_leave_balances(config: Dict) -> LeaveBalances:
    mother_week_hours = config["defaults"]["mother"]["weekly_hours"]
    return LeaveBalances(
        father_pto_days_remaining=float(config["defaults"]["father"]["annual_pto_days"]),
        mother_pto_days_remaining=float(config["defaults"]["mother"]["annual_pto_days"]),
        father_birth_leave_weeks_remaining=1.0,
        father_partner_leave_weeks_remaining=5.0,
        father_paid_parental_weeks_remaining=9.0,
        mother_cao_parental_hours_remaining=26 * mother_week_hours,
        warnings=[],
    )


def apply_leave_week(bal: LeaveBalances, assignment: LeaveAssignment, workdays_per_week: int = 5) -> LeaveBalances:
    pct = max(0.0, min(1.0, assignment.father_pct / 100.0))
    if assignment.father_type == "PTO":
        bal.father_pto_days_remaining -= pct * workdays_per_week
    elif assignment.father_type == "Statutory Birth Leave":
        bal.father_birth_leave_weeks_remaining -= pct
    elif assignment.father_type == "Additional Partner Leave":
        bal.father_partner_leave_weeks_remaining -= pct
    elif assignment.father_type == "UWV Paid Parental Leave":
        bal.father_paid_parental_weeks_remaining -= pct

    mpct = max(0.0, min(1.0, assignment.mother_pct / 100.0))
    if assignment.mother_type == "PTO":
        bal.mother_pto_days_remaining -= mpct * workdays_per_week
    elif assignment.mother_type == "CAO Paid Parental Leave":
        bal.mother_cao_parental_hours_remaining -= mpct * 36.0

    for key in [
        "father_pto_days_remaining",
        "mother_pto_days_remaining",
        "father_birth_leave_weeks_remaining",
        "father_partner_leave_weeks_remaining",
        "father_paid_parental_weeks_remaining",
        "mother_cao_parental_hours_remaining",
    ]:
        if getattr(bal, key) < -1e-9:
            bal.warnings.append(f"Balance negative: {key}")
    return bal


def calculate_leave_balances(config: Dict, assignments: List[LeaveAssignment]) -> LeaveBalances:
    bal = init_leave_balances(config)
    for a in sorted(assignments, key=lambda x: x.week_start):
        bal = apply_leave_week(bal, a)
    return bal


def assignment_to_pay_factor(parent: str, leave_type: str, pct: float, cfg: Dict, daily_wage: float) -> float:
    p = max(0.0, min(1.0, pct / 100.0))
    if leave_type in ("None", "PTO", "Maternity Leave", "Statutory Birth Leave"):
        return 1.0
    if leave_type == "Unpaid Leave":
        return 1.0 - p
    uwv_cap = cfg["tax_tables"]["2026"]["uwv_max_daily_wage"]
    capped_ratio = min(daily_wage, uwv_cap) / daily_wage if daily_wage > 0 else 0.0
    if leave_type == "Additional Partner Leave":
        leave_pay = cfg["defaults"]["father"]["additional_partner_leave_payout_pct"] / 100.0 * capped_ratio
        return (1 - p) + p * leave_pay
    if leave_type == "UWV Paid Parental Leave":
        leave_pay = cfg["defaults"]["father"]["paid_parental_leave_payout_pct"] / 100.0 * capped_ratio
        return (1 - p) + p * leave_pay
    if leave_type == "CAO Paid Parental Leave":
        leave_pay = cfg["defaults"]["mother"]["cao_paid_parental_leave_pct"] / 100.0
        return (1 - p) + p * leave_pay
    return 1.0
