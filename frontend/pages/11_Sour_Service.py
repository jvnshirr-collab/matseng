"""Sour service qualification — NACE MR0175 / ISO 15156."""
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

from core.sour_service import (
    SourEnvironment, check_sour_service_carbon_steel, check_sour_service_cra,
    _CRA_LIMITS,
)

st.title("Sour Service (NACE MR0175 / ISO 15156)")

tabs = st.tabs(["Carbon steel check", "CRA check", "CRA limits table"])

# Shared environment inputs in each tab
def env_inputs(prefix: str) -> SourEnvironment:
    c1, c2, c3 = st.columns(3)
    with c1:
        h2s = st.number_input("H2S partial pressure (kPa)", value=10.0, key=f"{prefix}_h2s")
        Pt = st.number_input("Total pressure (bar)", value=100.0, key=f"{prefix}_Pt")
    with c2:
        T = st.number_input("Temperature (°C)", value=60.0, key=f"{prefix}_T")
        ph = st.number_input("pH", value=5.0, key=f"{prefix}_pH")
    with c3:
        cl = st.number_input("Chlorides (ppm)", value=10000.0, key=f"{prefix}_cl")
    return SourEnvironment(
        h2s_partial_pressure_kpa=h2s, total_pressure_bar=Pt,
        temperature_c=T, ph=ph, chlorides_ppm=cl,
    )

# ── Carbon steel ─────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("ISO 15156-2 carbon / low-alloy steel")
    c1, c2 = st.columns(2)
    with c1:
        uns = st.text_input("UNS", "K02600")
    with c2:
        hv = st.number_input("Hardness (HV)", value=200.0)
    env = env_inputs("cs")
    if st.button("Check CS sour"):
        try:
            r = check_sour_service_carbon_steel(uns, hv, env)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── CRA ──────────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("ISO 15156-3 corrosion resistant alloys")
    c1, c2 = st.columns(2)
    with c1:
        uns = st.selectbox("UNS (CRA)", sorted(_CRA_LIMITS.keys()))
    with c2:
        hv = st.number_input("Hardness (HV)", value=250.0, key="cra_hv")
    env = env_inputs("cra")
    if st.button("Check CRA sour"):
        try:
            r = check_sour_service_cra(uns, hv, env)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Limits table ─────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("ISO 15156-3 CRA environmental limits")
    rows = []
    for u, lim in _CRA_LIMITS.items():
        rows.append({
            "UNS": u,
            "Max T (°C)": lim["max_temp_c"],
            "Max Cl (ppm)": lim["max_chlorides_ppm"],
            "Max H2S pp (kPa)": lim["max_h2s_pp_kpa"],
            "Notes": lim["notes"],
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
