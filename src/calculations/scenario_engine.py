from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Dict, List

from src.calculations.calendar_utils import month_range
from src.calculations.childcare import compute_monthly_childcare_cost
from src.calculations.coverage import detect_coverage_gaps
from src.calculations.leave import calculate_leave_balances
from src.calculations.payroll import monthly_parent_pay
from src.calculations.tax import annual_settlement
from src.models import AnnualTaxResult, MonthlyFinancialResult, Scenario


def run_scenario(scenario: Scenario, cfg: Dict) -> Dict:
    months = month_range("2026-09", "2027-12")
    leave_assignments = scenario.leave_assignments
    childcare_assignments = {x.month: x for x in scenario.childcare_assignments}

    monthly: List[MonthlyFinancialResult] = []
    withholding_total = 0.0
    father_taxable = 0.0
    mother_taxable = 0.0
    childcare_map = {}

    for m in months:
        year = m.split("-")[0]
        tax_cfg = cfg["tax_tables"].get(year, cfg["tax_tables"]["2026"])
        parent_defaults = cfg
        fpay = monthly_parent_pay(
            scenario.settings["father_gross_annual"], "father", m, tax_cfg, parent_defaults, leave_assignments
        )
        mpay = monthly_parent_pay(
            scenario.settings["mother_gross_annual"], "mother", m, tax_cfg, parent_defaults, leave_assignments
        )
        withholding_total += fpay["withholding"] + mpay["withholding"]
        father_taxable += fpay["gross"] + fpay["holiday"] + fpay["bonus"]
        mother_taxable += mpay["gross"] + mpay["holiday"] + mpay["bonus"]

        cc_assign = childcare_assignments.get(m)
        if cc_assign:
            daycare_days = cc_assign.child2_daycare_days
            bso_days = cc_assign.child1_bso_days
            sitter_hours = cc_assign.friday_sitter_hours
        else:
            daycare_days = bso_days = 0
            sitter_hours = 0.0
        childcare_map[m] = {
            "daycare_days": daycare_days,
            "bso_days": bso_days,
            "bso_mode": scenario.settings.get("bso_mode", "schoolweken"),
        }

        cc = compute_monthly_childcare_cost(
            month=m,
            combined_income=scenario.settings["father_gross_annual"] + scenario.settings["mother_gross_annual"],
            daycare_days=daycare_days,
            bso_days=bso_days,
            friday_sitter_hours=sitter_hours,
            tables=cfg["kot_tables"],
            providers=cfg["provider_defaults"],
            holiday_ranges=cfg["school_holidays"][scenario.settings.get("school_region", "Zuid")],
            bso_mode=scenario.settings.get("bso_mode", "schoolweken"),
            manual_first_child=scenario.settings.get("manual_first_child"),
        )

        household_net = fpay["net"] + mpay["net"]
        monthly.append(
            MonthlyFinancialResult(
                month=m,
                father_gross=fpay["gross"],
                mother_gross=mpay["gross"],
                holiday_allowance=fpay["holiday"] + mpay["holiday"],
                year_end_bonus=fpay["bonus"] + mpay["bonus"],
                father_net=fpay["net"],
                mother_net=mpay["net"],
                household_net=household_net,
                childcare_gross=cc["gross_total"],
                childcare_allowance=cc["allowance_total"],
                childcare_net=cc["net_total"],
                babysitter_spend=cc["babysitter_total"],
                monthly_budget_remaining=household_net - cc["net_total"] - cc["babysitter_total"],
                notes=[f"KOT first-child treatment: {cc['first_child']}"],
            )
        )

    leave_balances = calculate_leave_balances(cfg, leave_assignments)
    alerts = detect_coverage_gaps(
        date(2026, 9, 1),
        date(2027, 12, 31),
        leave_assignments,
        childcare_map,
        cfg["school_holidays"][scenario.settings.get("school_region", "Zuid")],
    )

    annual_tax = []
    for year in [2026, 2027]:
        yc = cfg["tax_tables"].get(str(year), cfg["tax_tables"]["2026"])
        settle = annual_settlement(
            father_taxable / 2,
            mother_taxable / 2,
            yc,
            scenario.settings["mortgage_interest_deduction"],
            scenario.settings["woz_value"],
            withholding_total / 2,
            scenario.settings.get("tax_partner_mode", True),
        )
        annual_tax.append(
            AnnualTaxResult(
                year=year,
                taxable_father=settle["father_taxable"],
                taxable_mother=settle["mother_taxable"],
                mortgage_deduction=scenario.settings["mortgage_interest_deduction"],
                eigenwoningforfait=settle["eigenwoningforfait"],
                withholding=withholding_total / 2,
                annual_tax_due=settle["annual_tax_due"],
                refund_or_due=settle["refund_or_due"],
            )
        )

    totals = defaultdict(float)
    for r in monthly:
        totals["net_income"] += r.household_net
        totals["net_childcare"] += r.childcare_net
        totals["remaining_budget"] += r.monthly_budget_remaining

    return {
        "monthly": monthly,
        "leave_balances": leave_balances,
        "coverage_alerts": alerts,
        "annual_tax": annual_tax,
        "totals": dict(totals),
    }
