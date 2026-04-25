"""Creep — Larson-Miller, Monkman-Grant, Robinson, API 530."""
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

from core.creep import LM_CURVES, monkman_grant, robinson_life_fraction
from core.process_equipment import api530_tube_design, _HEATER_TUBE_DATA

st.title("Creep")

tabs = st.tabs([
    "Larson-Miller rupture", "Browse LM curves (45)",
    "Monkman-Grant", "Robinson damage", "API 530 heater tube",
])

# ── LM rupture ───────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Rupture life from Larson-Miller")
    c1, c2, c3 = st.columns(3)
    with c1:
        alloy = st.selectbox("Alloy", sorted(LM_CURVES.keys()))
    with c2:
        S = st.number_input("Stress (MPa)", value=80.0)
    with c3:
        T = st.number_input("Temperature (°C)", value=550.0)
    if st.button("Compute rupture"):
        try:
            r = LM_CURVES[alloy].rupture_life(S, T)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Browse LM ────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader(f"Larson-Miller curves ({len(LM_CURVES)})")
    rows = []
    for k, c in LM_CURVES.items():
        rows.append({
            "Key": k, "Name": c.name, "C_LMP": c.C,
            "N_points": len(c._pts),
            "Stress_range_MPa": f"{min(p[0] for p in c._pts):.0f}–{max(p[0] for p in c._pts):.0f}",
            "LMP_range": f"{min(p[1] for p in c._pts):.0f}–{max(p[1] for p in c._pts):.0f}",
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, height=500)

# ── Monkman-Grant ────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Monkman-Grant rupture prediction")
    c1, c2, c3 = st.columns(3)
    with c1:
        eps = st.number_input("Min creep rate (1/hr)", value=1e-6, format="%.2e")
    with c2:
        C = st.number_input("C_MG", value=0.14)
    with c3:
        m = st.number_input("m_MG", value=1.0)
    if st.button("Compute"):
        try:
            r = monkman_grant(eps, C, m)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Robinson ─────────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("Robinson life-fraction rule")
    default = pd.DataFrame([
        {"hours": 10000, "rupture_hours": 100000},
        {"hours": 5000, "rupture_hours": 30000},
    ])
    ed = st.data_editor(default, num_rows="dynamic", use_container_width=True)
    if st.button("Compute damage"):
        try:
            blocks = [{"hours": float(r["hours"]),
                       "rupture_hours": float(r["rupture_hours"])}
                      for _, r in ed.iterrows()]
            r = robinson_life_fraction(blocks)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── API 530 heater tube ──────────────────────────────────────────────────
with tabs[4]:
    st.subheader("API 530 fired heater tube thickness")
    c1, c2, c3 = st.columns(3)
    with c1:
        mat = st.selectbox("Material", sorted(_HEATER_TUBE_DATA.keys()))
    with c2:
        OD = st.number_input("Tube OD (mm)", value=114.3)
        CA = st.number_input("Corrosion allowance (mm)", value=3.0)
    with c3:
        Td = st.number_input("Design temp (°C)", value=500.0)
        Pd = st.number_input("Design pressure (MPa)", value=2.0)
    if st.button("Compute tube"):
        try:
            r = api530_tube_design(mat, OD, Td, Pd, CA)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
