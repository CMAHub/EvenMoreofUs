from __future__ import annotations

from typing import Dict


def progressive_tax(income: float, brackets: list[dict]) -> float:
    due = 0.0
    prev_cap = 0.0
    for b in brackets:
        cap = b["up_to"]
        rate = b["rate"]
        if cap <= 0:
            due += max(0.0, income - prev_cap) * rate
            return due
        taxable = max(0.0, min(income, cap) - prev_cap)
        due += taxable * rate
        prev_cap = cap
        if income <= cap:
            return due
    return due


def credit_with_phaseout(income: float, max_credit: float, start: float, rate: float) -> float:
    if income <= start:
        return max_credit
    return max(0.0, max_credit - (income - start) * rate)


def annual_income_tax(income: float, year_cfg: Dict, has_iack: bool = False) -> Dict[str, float]:
    gross_tax = progressive_tax(income, year_cfg["brackets"])
    general = credit_with_phaseout(
        income,
        year_cfg["general_credit_max"],
        year_cfg["general_credit_phaseout_start"],
        year_cfg["general_credit_phaseout_rate"],
    )
    labor = credit_with_phaseout(
        income,
        year_cfg["labor_credit_max"],
        year_cfg["labor_credit_phaseout_start"],
        year_cfg["labor_credit_phaseout_rate"],
    )
    iack = year_cfg.get("iack_amount", 0.0) if (has_iack and year_cfg.get("iack_enabled", False)) else 0.0
    net_tax = max(0.0, gross_tax - general - labor - iack)
    return {
        "gross_tax": gross_tax,
        "general_credit": general,
        "labor_credit": labor,
        "iack": iack,
        "net_tax": net_tax,
    }


def annual_settlement(
    father_taxable: float,
    mother_taxable: float,
    tax_cfg: Dict,
    mortgage_interest: float,
    woz_value: float,
    withholding_total: float,
    tax_partner_mode: bool,
) -> Dict[str, float]:
    ewf = woz_value * tax_cfg["eigenwoningforfait_pct"] / 100.0
    shared_adjustment = ewf - mortgage_interest

    if tax_partner_mode:
        father_adj = shared_adjustment / 2
        mother_adj = shared_adjustment / 2
    else:
        father_adj = shared_adjustment
        mother_adj = 0.0

    father_final = max(0.0, father_taxable + father_adj)
    mother_final = max(0.0, mother_taxable + mother_adj)

    father_tax = annual_income_tax(father_final, tax_cfg, has_iack=False)["net_tax"]
    mother_tax = annual_income_tax(mother_final, tax_cfg, has_iack=True)["net_tax"]
    annual_due = father_tax + mother_tax
    return {
        "father_taxable": father_final,
        "mother_taxable": mother_final,
        "eigenwoningforfait": ewf,
        "annual_tax_due": annual_due,
        "refund_or_due": withholding_total - annual_due,
    }
