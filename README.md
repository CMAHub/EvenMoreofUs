# Dutch Family Leave & Childcare Planner (2026-2027)

A production-style local Streamlit app to model Dutch family leave, childcare, KOT, payroll cash flow, coverage risks, and annual tax settlement across 2026-2027.

## What it does
- Builds weekly leave assignments for both parents.
- Simulates monthly payroll with leave impacts, holiday allowance, and year-end bonus.
- Models daycare, BSO (schoolweken vs complete), holiday effects, and babysitter fallback.
- Computes monthly kinderopvangtoeslag (KOT) with first-child auto assignment based on highest opvanguren.
- Estimates annual tax settlement including mortgage interest deduction and eigenwoningforfait.
- Flags childcare coverage gaps and school-holiday risk.
- Compares up to 4 scenarios side-by-side.

## Install
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
streamlit run app.py
```

## Project structure
- `app.py` Streamlit UI and scenario workflow.
- `src/models.py` typed dataclass models.
- `src/calculations/*` pure calculation modules (tax, payroll, leave, childcare, coverage, scenario engine).
- `config/defaults.yaml` household and policy defaults.
- `data/tax_tables_2026_2027.yaml` tax and UWV assumptions.
- `data/kot_tables_2026_2027.yaml` KOT percentages and max rates.
- `data/school_holidays_nl_2026_2027.yaml` region holiday ranges.
- `data/provider_defaults.yaml` daycare/BSO/sitter pricing.
- `tests/*` unit and scenario regression tests.

## Where to edit assumptions
- Tax brackets and credits: `data/tax_tables_2026_2027.yaml`
- KOT rates and percentages: `data/kot_tables_2026_2027.yaml`
- Providers and package prices: `data/provider_defaults.yaml`
- Family defaults and leave percentages: `config/defaults.yaml`

## Known simplifications
- Monthly payroll withholding is an estimate; annual settlement is the accuracy anchor.
- Holiday/week mapping uses practical local calendar logic and defaults for region Zuid.
- Certain CAO/legal edge conditions are parameterized but simplified for scenario planning.

## 2027 fallback behavior
If 2027 official values are not finalized, the app can use 2026-compatible defaults from local YAML and surfaces this in assumptions and warnings. Replace the 2027 entries when official tables are published.
