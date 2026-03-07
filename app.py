from __future__ import annotations

import json
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from src.calculations.calendar_utils import month_range, weekly_range
from src.calculations.scenario_engine import run_scenario
from src.models import ChildcareAssignment, LeaveAssignment, Scenario
from src.ui_helpers import load_all_config, monthly_results_df, scenario_from_jsonable, scenario_to_jsonable

st.set_page_config(page_title="Dutch Family Leave Planner", layout="wide")

cfg = load_all_config()


def preset_scenario(name: str) -> Scenario:
    settings = {
        "father_gross_annual": cfg["defaults"]["father"]["gross_annual_income"],
        "mother_gross_annual": cfg["defaults"]["mother"]["gross_annual_income"],
        "mortgage_interest_deduction": cfg["defaults"]["housing"]["annual_mortgage_interest_deduction"],
        "woz_value": cfg["defaults"]["housing"]["woz_value"],
        "tax_partner_mode": True,
        "school_region": cfg["defaults"]["family"]["school_region"],
        "bso_mode": "schoolweken",
        "manual_first_child": None,
    }
    months = month_range("2026-09", "2027-12")
    childcare = []
    for m in months:
        if name == "Full-time Baseline":
            childcare.append(ChildcareAssignment(month=m, child1_bso_days=4, child2_daycare_days=4, friday_sitter_hours=0.0))
        elif name == "Mother Weekly Parental Leave Sweet Spot":
            childcare.append(ChildcareAssignment(month=m, child1_bso_days=3, child2_daycare_days=3, friday_sitter_hours=3.0))
        elif name == "Mother Permanent 4-Day Contract":
            settings["mother_gross_annual"] *= 0.8
            childcare.append(ChildcareAssignment(month=m, child1_bso_days=3, child2_daycare_days=3, friday_sitter_hours=3.0))
        else:
            settings["father_gross_annual"] *= 0.8
            childcare.append(ChildcareAssignment(month=m, child1_bso_days=3, child2_daycare_days=3, friday_sitter_hours=3.0))

    leaves = [LeaveAssignment(week_start=w) for w in weekly_range(date(2026, 9, 1), date(2027, 12, 31))]
    if name == "Mother Weekly Parental Leave Sweet Spot":
        for l in leaves:
            l.mother_type = "CAO Paid Parental Leave"
            l.mother_pct = 20.0
    return Scenario(name=name, settings=settings, leave_assignments=leaves, childcare_assignments=childcare)


if "scenarios" not in st.session_state:
    st.session_state.scenarios = {
        n: preset_scenario(n)
        for n in [
            "Full-time Baseline",
            "Mother Weekly Parental Leave Sweet Spot",
            "Mother Permanent 4-Day Contract",
            "Father Permanent 4-Day Contract",
        ]
    }
    st.session_state.active = "Full-time Baseline"

st.title("Dutch Family Leave, Childcare & Cashflow Planner (2026-2027)")

with st.sidebar:
    st.header("Scenario")
    active = st.selectbox("Active scenario", list(st.session_state.scenarios.keys()), index=list(st.session_state.scenarios.keys()).index(st.session_state.active))
    st.session_state.active = active
    sc = st.session_state.scenarios[active]

    sc.settings["father_gross_annual"] = st.number_input("Father annual gross", value=float(sc.settings["father_gross_annual"]))
    sc.settings["mother_gross_annual"] = st.number_input("Mother annual gross", value=float(sc.settings["mother_gross_annual"]))
    sc.settings["mortgage_interest_deduction"] = st.number_input("Annual mortgage interest deduction", value=float(sc.settings["mortgage_interest_deduction"]))

    uploaded = st.file_uploader("Load scenario JSON", type=["json"])
    if uploaded:
        loaded = scenario_from_jsonable(json.loads(uploaded.read().decode("utf-8")))
        st.session_state.scenarios[loaded.name] = loaded
        st.success(f"Loaded {loaded.name}")

    st.download_button("Save scenario JSON", data=json.dumps(scenario_to_jsonable(sc), indent=2), file_name=f"{sc.name}.json")
    if st.button("Clone scenario"):
        clone = scenario_from_jsonable(scenario_to_jsonable(sc))
        clone.name = f"{sc.name} (copy)"
        st.session_state.scenarios[clone.name] = clone

result = run_scenario(sc, cfg)
monthly_df = monthly_results_df(result["monthly"])

if "2027" not in cfg["tax_tables"]:
    st.warning("2027 tax table missing; using 2026 fallback. Override in Assumptions tab.")


tabs = st.tabs([
    "Family & Baseline Settings",
    "Leave Planner",
    "Childcare Planner",
    "Calendar & Coverage",
    "Monthly Cash Flow",
    "Annual Tax Summary",
    "Scenario Compare",
    "Assumptions & Data Tables",
])

with tabs[0]:
    st.subheader("Core household settings")
    st.json(sc.settings)

with tabs[1]:
    st.subheader("Weekly leave grid")
    leave_df = pd.DataFrame([
        {
            "week_start": l.week_start,
            "father_type": l.father_type,
            "father_pct": l.father_pct,
            "mother_type": l.mother_type,
            "mother_pct": l.mother_pct,
        }
        for l in sc.leave_assignments
    ])
    edited = st.data_editor(leave_df, use_container_width=True, num_rows="fixed")
    sc.leave_assignments = [
        LeaveAssignment(
            week_start=pd.to_datetime(row.week_start).date(),
            father_type=row.father_type,
            father_pct=float(row.father_pct),
            mother_type=row.mother_type,
            mother_pct=float(row.mother_pct),
        )
        for row in edited.itertuples(index=False)
    ]

    bal = result["leave_balances"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Father PTO remaining", f"{bal.father_pto_days_remaining:.1f}")
    c2.metric("Mother PTO remaining", f"{bal.mother_pto_days_remaining:.1f}")
    c3.metric("Mother CAO parental hours", f"{bal.mother_cao_parental_hours_remaining:.1f}")
    for w in bal.warnings:
        st.warning(w)

with tabs[2]:
    st.subheader("Monthly childcare planning")
    cc_df = pd.DataFrame([x.__dict__ for x in sc.childcare_assignments])
    cced = st.data_editor(cc_df, use_container_width=True)
    sc.childcare_assignments = [ChildcareAssignment(**row._asdict()) for row in cced.itertuples(index=False)]
    sc.settings["bso_mode"] = st.selectbox("BSO package mode", ["schoolweken", "complete"], index=0 if sc.settings["bso_mode"] == "schoolweken" else 1)

with tabs[3]:
    st.subheader("Coverage timeline")
    alerts_df = pd.DataFrame([a.__dict__ for a in result["coverage_alerts"]])
    st.dataframe(alerts_df, use_container_width=True)
    heat = monthly_df[["month", "childcare_net", "babysitter_spend"]].copy()
    heat["month_num"] = range(len(heat))
    fig = px.bar(heat, x="month", y=["childcare_net", "babysitter_spend"], title="Monthly care spend")
    st.plotly_chart(fig, use_container_width=True)

with tabs[4]:
    st.subheader("Monthly cash flow")
    st.dataframe(monthly_df, use_container_width=True)

with tabs[5]:
    st.subheader("Annual tax settlement estimate")
    st.dataframe(pd.DataFrame([x.__dict__ for x in result["annual_tax"]]), use_container_width=True)

with tabs[6]:
    st.subheader("Compare scenarios")
    compare_names = st.multiselect("Select up to 4 scenarios", list(st.session_state.scenarios.keys()), default=list(st.session_state.scenarios.keys())[:2], max_selections=4)
    rows = []
    for n in compare_names:
        rr = run_scenario(st.session_state.scenarios[n], cfg)
        rows.append(
            {
                "scenario": n,
                "annual_net_income": round(rr["totals"]["net_income"], 2),
                "annual_net_childcare": round(rr["totals"]["net_childcare"], 2),
                "remaining_budget": round(rr["totals"]["remaining_budget"], 2),
                "coverage_gaps": len([a for a in rr["coverage_alerts"] if a.level == "error"]),
                "tax_refund_estimate": round(sum(x.refund_or_due for x in rr["annual_tax"]), 2),
            }
        )
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

with tabs[7]:
    st.subheader("Editable assumptions")
    st.caption("Update YAML files to persist changes.")
    st.write("Tax tables")
    st.json(cfg["tax_tables"])
    st.write("KOT tables")
    st.json(cfg["kot_tables"])
    st.write("Provider defaults")
    st.json(cfg["provider_defaults"])
