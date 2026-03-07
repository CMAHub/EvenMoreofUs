from src.calculations.childcare import compute_monthly_childcare_cost
from src.ui_helpers import load_yaml


def test_kot_first_child_auto_by_hours():
    tables = load_yaml("data/kot_tables_2026_2027.yaml")
    providers = load_yaml("data/provider_defaults.yaml")
    holidays = load_yaml("data/school_holidays_nl_2026_2027.yaml")["Zuid"]
    out = compute_monthly_childcare_cost("2026-11", 190000, daycare_days=4, bso_days=3, friday_sitter_hours=0, tables=tables, providers=providers, holiday_ranges=holidays)
    assert out["first_child"] == "daycare"


def test_provider_rate_impact():
    tables = load_yaml("data/kot_tables_2026_2027.yaml")
    providers = load_yaml("data/provider_defaults.yaml")
    holidays = load_yaml("data/school_holidays_nl_2026_2027.yaml")["Zuid"]
    out = compute_monthly_childcare_cost("2026-11", 190000, daycare_days=4, bso_days=4, friday_sitter_hours=3, tables=tables, providers=providers, holiday_ranges=holidays)
    assert out["gross_total"] > out["allowance_total"]
    assert out["babysitter_total"] > 0
