from datetime import date

from src.calculations.calendar_utils import weekly_range
from src.calculations.scenario_engine import run_scenario
from src.models import ChildcareAssignment, LeaveAssignment, Scenario
from src.ui_helpers import load_all_config


def _build(name, f_mult=1.0, m_mult=1.0, days=4, m_leave=False):
    cfg = load_all_config()
    settings = {
        "father_gross_annual": cfg["defaults"]["father"]["gross_annual_income"] * f_mult,
        "mother_gross_annual": cfg["defaults"]["mother"]["gross_annual_income"] * m_mult,
        "mortgage_interest_deduction": cfg["defaults"]["housing"]["annual_mortgage_interest_deduction"],
        "woz_value": cfg["defaults"]["housing"]["woz_value"],
        "tax_partner_mode": True,
        "school_region": "Zuid",
        "bso_mode": "schoolweken",
    }
    cc = [ChildcareAssignment(month=f"{y}-{m:02d}", child1_bso_days=days, child2_daycare_days=days, friday_sitter_hours=0.0) for y in [2026, 2027] for m in range(9 if y == 2026 else 1, 13)]
    leaves = [LeaveAssignment(week_start=w) for w in weekly_range(date(2026, 9, 1), date(2027, 12, 31))]
    if m_leave:
        for l in leaves:
            l.mother_type = "CAO Paid Parental Leave"
            l.mother_pct = 20
    return Scenario(name=name, settings=settings, leave_assignments=leaves, childcare_assignments=cc), cfg


def test_holiday_calendar_mapping_and_coverage_alert():
    sc, cfg = _build("baseline")
    out = run_scenario(sc, cfg)
    assert any("holiday" in a.message.lower() for a in out["coverage_alerts"])


def test_regression_childcare_levels_and_financial_ordering():
    baseline, cfg = _build("baseline", days=4)
    sweet, _ = _build("sweet", days=3, m_leave=True)
    mother4, _ = _build("mother4", m_mult=0.8, days=3)
    father4, _ = _build("father4", f_mult=0.8, days=3)

    b = run_scenario(baseline, cfg)
    s = run_scenario(sweet, cfg)
    m = run_scenario(mother4, cfg)
    f = run_scenario(father4, cfg)

    b_avg = sum(x.childcare_net for x in b["monthly"]) / len(b["monthly"])
    s_avg = sum(x.childcare_net for x in s["monthly"]) / len(s["monthly"])

    assert abs(b_avg - 2328) < 500
    assert abs(s_avg - 1706) < 500
    assert s["totals"]["remaining_budget"] > b["totals"]["remaining_budget"]
    assert m["totals"]["remaining_budget"] > f["totals"]["remaining_budget"]
