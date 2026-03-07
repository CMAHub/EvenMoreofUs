from src.calculations.tax import annual_income_tax, annual_settlement
from src.ui_helpers import load_yaml


def test_2026_tax_calculation_positive():
    cfg = load_yaml("data/tax_tables_2026_2027.yaml")["2026"]
    out = annual_income_tax(70000, cfg)
    assert out["gross_tax"] > out["net_tax"] > 0


def test_annual_settlement_refund_field_exists():
    cfg = load_yaml("data/tax_tables_2026_2027.yaml")["2026"]
    out = annual_settlement(80000, 50000, cfg, mortgage_interest=11284, woz_value=640000, withholding_total=50000, tax_partner_mode=True)
    assert "refund_or_due" in out
