"""Inspection / RBI — NDE selection, remaining life, corrosion trending, RBI."""
from __future__ import annotations
import os
import sys
from dataclasses import asdict

_HERE = os.path.dirname(os.path.abspath(__file__))
_FRONTEND = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_FRONTEND)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st
import pandas as pd

from core.inspection import (
    select_nde_method, remaining_life, corrosion_trend, NDE_METHODS,
)
from core.bayesian_inspection import (
    POD_CURVES, DefectDistribution, RemainingLifeModel,
    GFF_TABLE, RBIAssessment, optimize_inspection_interval,
)

st.title("Inspection & RBI (API 510 / 570 / 580 / 581)")

tabs = st.tabs([
    "NDE method selection", "NDE methods library",
    "Remaining life", "Corrosion trending",
    "POD curves", "Bayesian remaining life",
    "RBI assessment", "GFF table", "Optimize inspection interval",
])

# ── NDE selection ────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Select NDE method")
    c1, c2, c3 = st.columns(3)
    with c1:
        damage = st.selectbox("Damage type", [
            "crack", "corrosion", "pitting", "erosion", "wall_thinning",
            "lamination", "porosity", "lack_of_fusion", "surface_defect",
            "active_crack", "leak",
        ])
    with c2:
        mat = st.selectbox("Material type", ["ferromagnetic", "non_ferromagnetic", "all"])
    with c3:
        access = st.selectbox("Access", ["external", "internal", "both"])
    if st.button("Recommend NDE"):
        try:
            r = select_nde_method(damage, mat, access)
            st.write(f"**Reason:** {r.reason}")
            st.markdown("### Primary")
            st.json(asdict(r.primary))
            if r.secondary:
                st.markdown("### Secondary")
                st.json(asdict(r.secondary))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── NDE methods library ──────────────────────────────────────────────────
with tabs[1]:
    st.subheader(f"NDE methods library ({len(NDE_METHODS)})")
    rows = [{
        "Code": m.code, "Name": m.name,
        "Detects": ", ".join(m.detects),
        "Materials": ", ".join(m.materials),
        "Access": m.surface_access,
        "Min detectable (mm)": m.min_detectable_mm,
        "Relative cost": m.relative_cost,
        "Notes": m.notes,
    } for m in NDE_METHODS.values()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

# ── Remaining life ───────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Remaining life (API 510 / 570)")
    c1, c2, c3 = st.columns(3)
    with c1:
        t_cur = st.number_input("Current thickness (mm)", value=12.0)
    with c2:
        t_min = st.number_input("Min allowable thickness (mm)", value=6.0)
    with c3:
        rate = st.number_input("Corrosion rate (mm/yr)", value=0.15)
    if st.button("Compute remaining life"):
        try:
            r = remaining_life(t_cur, t_min, rate)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Corrosion trending ───────────────────────────────────────────────────
with tabs[3]:
    st.subheader("Corrosion rate trending from UT readings")
    st.caption("Enter (year, thickness_mm) readings; sorted by year automatically.")
    df_init = pd.DataFrame({
        "Year": [2018, 2020, 2022, 2024, 2026],
        "Thickness_mm": [12.0, 11.7, 11.4, 11.0, 10.6],
    })
    edited = st.data_editor(df_init, num_rows="dynamic", use_container_width=True)
    if st.button("Compute trend"):
        try:
            readings = [
                (float(row["Year"]), float(row["Thickness_mm"]))
                for _, row in edited.iterrows()
                if pd.notna(row["Year"]) and pd.notna(row["Thickness_mm"])
            ]
            r = corrosion_trend(readings)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── POD curves ───────────────────────────────────────────────────────────
with tabs[4]:
    st.subheader("Probability of Detection curves")
    rows = [{
        "Key": k, "Method": p.method,
        "a50 (mm)": p.a50, "a90 (mm)": p.a90, "Model": p.model,
    } for k, p in POD_CURVES.items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        key = st.selectbox("POD curve", sorted(POD_CURVES.keys()))
    with c2:
        a = st.number_input("Crack size a (mm)", value=2.0, min_value=0.001)
    if st.button("Compute POD"):
        try:
            pod = POD_CURVES[key].pod(a)
            st.metric("POD", f"{pod*100:.1f} %")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Bayesian remaining life ──────────────────────────────────────────────
with tabs[5]:
    st.subheader("Bayesian remaining-life model")
    c1, c2, c3 = st.columns(3)
    with c1:
        wall = st.number_input("Wall thickness (mm)", value=12.0, key="brl_w")
        min_w = st.number_input("Min allowable (mm)", value=6.0, key="brl_mw")
    with c2:
        rate_mean = st.number_input("Rate mean (mm/yr)", value=0.15, key="brl_rm")
        rate_std = st.number_input("Rate std (mm/yr)", value=0.05, key="brl_rs")
    with c3:
        method = st.selectbox("Last NDE method", sorted(POD_CURVES.keys()), key="brl_m")
        found = st.checkbox("Defect found?", value=False, key="brl_f")
        size_mm = st.number_input("Found size (mm, if any)", value=0.0, key="brl_sz")
    if st.button("Compute distribution"):
        try:
            prior = DefectDistribution(mean_mm=rate_mean, std_mm=rate_std)
            mdl = RemainingLifeModel(
                wall_thickness_mm=wall, min_allowable_mm=min_w,
                corrosion_rate_prior=prior,
            )
            mdl.update_with_inspection(
                method=method, found=found,
                size_mm=size_mm if size_mm > 0 else None,
            )
            st.markdown("### Remaining life distribution")
            st.json(mdl.remaining_life_distribution())
            st.markdown("### Optimal next inspection")
            st.json(mdl.optimal_next_inspection())
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── RBI assessment ───────────────────────────────────────────────────────
with tabs[6]:
    st.subheader("RBI assessment (API 580 / 581)")
    c1, c2, c3 = st.columns(3)
    with c1:
        tag = st.text_input("Equipment tag", "V-101")
        mech = st.selectbox("Failure mechanism", [
            "general_corrosion", "pitting", "SCC", "erosion", "HIC",
        ])
        eqtype = st.selectbox("Equipment type", sorted(GFF_TABLE.keys()))
    with c2:
        df_val = st.number_input("Damage factor", value=10.0, min_value=0.0)
        mfact = st.number_input("Management factor", value=1.0,
                                min_value=0.1, max_value=1.0)
        cof_cat = st.selectbox("Consequence category", ["A", "B", "C", "D"])
    with c3:
        fluid = st.selectbox("Fluid category", [
            "toxic", "flammable_gas", "flammable_liquid", "non_flammable",
        ])
        rrate = st.number_input("Release rate (kg/s)", value=1.0, min_value=0.0)
    if st.button("Run RBI"):
        try:
            rbi = RBIAssessment(
                equipment_tag=tag, failure_mechanism=mech,
                consequence_category=cof_cat,
                damage_factor=df_val, management_factor=mfact,
                fluid_category=fluid, release_rate_kg_s=rrate,
                equipment_type=eqtype,
            )
            lik, con = rbi.risk_matrix_position()
            st.json({
                "PoF (events/yr)": rbi.pof(),
                "CoF financial ($)": rbi.cof_financial(),
                "Risk score ($/yr)": rbi.risk_score(),
                "Likelihood": lik,
                "Consequence": con,
                "Inspection priority": rbi.inspection_priority(),
            })
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── GFF table ────────────────────────────────────────────────────────────
with tabs[7]:
    st.subheader("Generic Failure Frequencies (API 581 Table 3.1)")
    rows = [{"Equipment type": k, "GFF (events/yr)": v}
            for k, v in GFF_TABLE.items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

# ── Optimize inspection interval ─────────────────────────────────────────
with tabs[8]:
    st.subheader("Optimize inspection interval (Monte Carlo)")
    c1, c2, c3 = st.columns(3)
    with c1:
        wall = st.number_input("Wall (mm)", value=12.0, key="oi_w")
        min_w = st.number_input("Min allowable (mm)", value=6.0, key="oi_mw")
    with c2:
        rm = st.number_input("Rate mean (mm/yr)", value=0.15, key="oi_rm")
        rs = st.number_input("Rate std (mm/yr)", value=0.05, key="oi_rs")
    with c3:
        method = st.selectbox("NDE method", sorted(POD_CURVES.keys()), key="oi_m")
        target = st.number_input("Target PoF", value=0.01,
                                 min_value=0.0001, max_value=0.5, key="oi_tp")
        horizon = st.number_input("Horizon (yr)", value=20, step=1, key="oi_h")
    n_samp = st.slider("MC samples", 500, 20000, 5000, step=500)
    if st.button("Optimize"):
        try:
            r = optimize_inspection_interval(
                wall_mm=wall, min_wall_mm=min_w,
                corrosion_rate_mean=rm, corrosion_rate_std=rs,
                nde_method=method, target_pof=target,
                planning_horizon_years=int(horizon), n_samples=n_samp,
            )
            st.json({k: v for k, v in r.items() if k != "schedule"})
            if r.get("schedule"):
                st.markdown("### Schedule")
                st.dataframe(pd.DataFrame(r["schedule"]), use_container_width=True)
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
