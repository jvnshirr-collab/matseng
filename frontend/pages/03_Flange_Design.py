"""Flange design — ASME VIII App 2, bolt torque, gasket lookup."""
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

from core.flange_design import (
    asme_app2_flange, bolt_torque, GASKET_DATA, NUT_FACTOR,
)

st.title("Flange Design (ASME VIII App 2)")

tabs = st.tabs(["Integral flange", "Bolt torque", "Gasket data", "Nut factors"])

# ── Integral flange ──────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("ASME Appendix 2 — Integral flange")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Geometry**")
        B = st.number_input("B bore (mm)", value=200.0)
        A = st.number_input("A flange OD (mm)", value=360.0)
        C = st.number_input("C bolt circle (mm)", value=295.0)
        t = st.number_input("t flange thickness (mm)", value=40.0)
        g0 = st.number_input("g0 hub small (mm)", value=12.0)
        g1 = st.number_input("g1 hub large (mm)", value=25.0)
        h = st.number_input("h hub length (mm)", value=50.0)
    with c2:
        st.markdown("**Gasket / Bolts**")
        gtype = st.selectbox("Gasket type", sorted(GASKET_DATA.keys()), index=0)
        g_od = st.number_input("Gasket OD (mm, 0 = default)", value=0.0)
        g_id = st.number_input("Gasket ID (mm, 0 = default)", value=0.0)
        n_bolts = st.number_input("n bolts", value=8, step=1)
        A_root = st.number_input("Bolt root area (mm²)", value=150.0)
        Sb = st.number_input("Sb bolt allow hot (MPa)", value=138.0)
        Sa = st.number_input("Sa bolt allow cold (MPa)", value=172.0)
    with c3:
        st.markdown("**Operating**")
        P = st.number_input("Design pressure (MPa)", value=2.0)
        Sf = st.number_input("Flange allow hot (MPa)", value=138.0)
        Sfc = st.number_input("Flange allow cold (MPa)", value=172.0)
    if st.button("Compute flange", key="flg_btn"):
        try:
            r = asme_app2_flange(
                B_mm=B, A_mm=A, C_mm=C, t_mm=t, g0_mm=g0, g1_mm=g1, h_hub_mm=h,
                gasket_type=gtype, gasket_od_mm=g_od, gasket_id_mm=g_id,
                n_bolts=int(n_bolts), bolt_root_area_mm2=A_root,
                Sb_allowable_hot_mpa=Sb, Sa_allowable_cold_mpa=Sa,
                design_pressure_mpa=P,
                allowable_stress_mpa=Sf, allowable_stress_cold_mpa=Sfc,
            )
            d = asdict(r)
            st.success(f"Bolts adequate: {r.bolts_adequate}  |  "
                       f"Hub OK op: {r.operating.hub_ok}  |  "
                       f"Hub OK seat: {r.seating.hub_ok}")
            st.json(d)
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Bolt torque ──────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Bolt torque (PCC-1 Km method)")
    c1, c2, c3 = st.columns(3)
    with c1:
        F = st.number_input("Target bolt load (N)", value=100000.0)
    with c2:
        d = st.number_input("Bolt diameter (mm)", value=25.0)
    with c3:
        friction = st.selectbox("Friction condition", sorted(NUT_FACTOR.keys()))
    if st.button("Compute torque"):
        try:
            r = bolt_torque(F, d, friction)
            st.json(r)
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Gasket data ──────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Gasket factors (ASME App 2 Table 2-5.1)")
    rows = [{"Gasket": k, "m factor": v[0], "y seating (MPa)": v[1]}
            for k, v in GASKET_DATA.items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

# ── Nut factors ──────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("Nut factor K by friction condition")
    rows = [{"Friction": k, "K": v} for k, v in NUT_FACTOR.items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
