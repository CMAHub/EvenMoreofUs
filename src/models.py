from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional


@dataclass
class ParentConfig:
    name: str
    gross_annual_income: float
    annual_pto_days: float
    weekly_workdays: List[str]
    holiday_allowance_pct: float = 8.0
    year_end_bonus_enabled: bool = False
    year_end_bonus_pct: float = 0.0
    caopaid_parental_pct: float = 70.0


@dataclass
class ChildConfig:
    name: str
    birth_month: str
    school_start_month: Optional[str] = None
    due_date: Optional[str] = None


@dataclass
class TaxYearConfig:
    year: int
    brackets: List[Dict[str, float]]
    general_credit_max: float
    general_credit_phaseout_start: float
    general_credit_phaseout_rate: float
    labor_credit_max: float
    labor_credit_phaseout_start: float
    labor_credit_phaseout_rate: float
    iack_enabled: bool
    iack_amount: float
    uwv_max_daily_wage: float
    eigenwoningforfait_pct: float


@dataclass
class KOTYearConfig:
    year: int
    max_hourly_daycare: float
    max_hourly_bso: float
    monthly_hour_cap: int
    income_steps: List[Dict[str, float]]


@dataclass
class ProviderConfig:
    daycare_name: str
    daycare_hourly_rate: float
    daycare_hours_per_day: float
    bso_name: str
    bso_schoolweek_packages: Dict[str, float]
    bso_wednesday_packages: Dict[str, float]
    bso_holiday_hourly_rate: float
    babysitter_hourly_rate: float


@dataclass
class LeaveAssignment:
    week_start: date
    father_type: str = "None"
    father_pct: float = 0.0
    mother_type: str = "None"
    mother_pct: float = 0.0


@dataclass
class ChildcareAssignment:
    month: str
    child1_bso_days: int
    child2_daycare_days: int
    friday_sitter_hours: float = 0.0


@dataclass
class MonthlyFinancialResult:
    month: str
    father_gross: float
    mother_gross: float
    holiday_allowance: float
    year_end_bonus: float
    father_net: float
    mother_net: float
    household_net: float
    childcare_gross: float
    childcare_allowance: float
    childcare_net: float
    babysitter_spend: float
    monthly_budget_remaining: float
    notes: List[str] = field(default_factory=list)


@dataclass
class AnnualTaxResult:
    year: int
    taxable_father: float
    taxable_mother: float
    mortgage_deduction: float
    eigenwoningforfait: float
    withholding: float
    annual_tax_due: float
    refund_or_due: float


@dataclass
class LeaveBalances:
    father_pto_days_remaining: float
    mother_pto_days_remaining: float
    father_birth_leave_weeks_remaining: float
    father_partner_leave_weeks_remaining: float
    father_paid_parental_weeks_remaining: float
    mother_cao_parental_hours_remaining: float
    warnings: List[str] = field(default_factory=list)


@dataclass
class CoverageAlert:
    month: str
    level: str
    message: str


@dataclass
class Scenario:
    name: str
    settings: Dict
    leave_assignments: List[LeaveAssignment]
    childcare_assignments: List[ChildcareAssignment]
