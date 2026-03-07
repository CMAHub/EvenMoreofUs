from datetime import date

from src.calculations.leave import calculate_leave_balances
from src.models import LeaveAssignment
from src.ui_helpers import load_yaml


def test_leave_balance_deduction():
    cfg = load_yaml("config/defaults.yaml")
    cfg["tax_tables"] = load_yaml("data/tax_tables_2026_2027.yaml")
    assignments = [
        LeaveAssignment(date(2026, 9, 7), father_type="PTO", father_pct=100, mother_type="CAO Paid Parental Leave", mother_pct=20),
        LeaveAssignment(date(2026, 9, 14), father_type="UWV Paid Parental Leave", father_pct=100),
    ]
    bal = calculate_leave_balances(cfg, assignments)
    assert bal.father_pto_days_remaining == 20
    assert bal.father_paid_parental_weeks_remaining == 8
    assert bal.mother_cao_parental_hours_remaining < 26 * 36
