"""Heat exchangers — TEMA sizing, fouling lookup, tube expansion."""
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

from core.process_equipment import (
    tema_heat_exchanger, tube_expansion_ratio, TEMA_FOULING,
)

st.title("Heat Exchangers (TEMA)")

tabs = st.tabs(["TEMA sizing", "Tube expansion", "Fouling factors"])

# ── TEMA sizing ──────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("TEMA shell-and-tube sizing")
    c1, c2, c3 = st.columns(3)
    with c1:
        Q = st.number_input("Heat duty (kW)", value=1000.0)
        Thi = st.number_input("T hot in (°C)", value=120.0)
        Tho = st.number_input("T hot out (°C)", value=60.0)
        Tci = st.number_input("T cold in (°C)", value=25.0)
        Tco = st.number_input("T cold out (°C)", value=50.0)
    with c2:
        tod = st.number_input("Tube OD (mm)", value=25.4)
        tt = st.number_input("Tube thickness (mm)", value=2.11)
        tL = st.number_input("Tube length (m)", value=4.88)
        np_ = st.number_input("Tube passes", value=2, step=1)
        sid = st.number_input("Shell ID (mm)", value=600.0)
        pitch = st.number_input("Tube pitch (mm)", value=31.75)
    with c3:
        shell_svc = st.selectbox("Shell side service",
                                 sorted(TEMA_FOULING.keys()),
                                 index=sorted(TEMA_FOULING.keys()).index("cooling_water_tower"))
        tube_svc = st.selectbox("Tube side service",
                                sorted(TEMA_FOULING.keys()),
                                index=sorted(TEMA_FOULING.keys()).index("steam_non_oil_bearing"))
        U = st.number_input("U estimated (W/m²K)", value=600.0)
        Pd = st.number_input("Shell design P (MPa)", value=1.0)
        S = st.number_input("Tubesheet allowable (MPa)", value=138.0)
        F = st.number_input("Tubesheet factor F", value=1.0)
    if st.button("Size exchanger"):
        try:
            r = tema_heat_exchanger(
                Q, Thi, Tho, Tci, Tco,
                tube_od_mm=tod, tube_thickness_mm=tt, tube_length_m=tL,
                n_tube_passes=int(np_), shell_id_mm=sid,
                shell_side_service=shell_svc, tube_side_service=tube_svc,
                U_estimated_w_m2k=U,
                design_pressure_shell_mpa=Pd,
                allowable_stress_tubesheet_mpa=S,
                tubesheet_material_factor_F=F,
                tube_pitch_mm=pitch,
            )
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Tube expansion ───────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Tube-to-tubesheet expansion (TEMA RGP-T-3.3)")
    c1, c2, c3 = st.columns(3)
    with c1:
        di = st.number_input("Tube ID original (mm)", value=19.0)
    with c2:
        de = st.number_input("Tube ID expanded (mm)", value=20.2)
    with c3:
        tw = st.number_input("Tube wall thickness (mm)", value=2.1)
    hole = st.number_input("Tubesheet hole dia (mm, 0 = skip)", value=0.0)
    if st.button("Compute ER"):
        try:
            r = tube_expansion_ratio(di, de, tw, hole)
            st.json(r)
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Fouling ──────────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("TEMA fouling resistance (m²·K/W)")
    rows = [{"Service": k, "Rf (m²·K/W)": v} for k, v in TEMA_FOULING.items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
