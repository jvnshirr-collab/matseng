"""Corrosion & process damage — Nelson, McConomy, NAC, CUI, erosion, inhibitor."""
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
    check_nelson_curve, NELSON_CURVES,
    mcconomy_sulfidation_rate, _MCCONOMY_BASE,
    naphthenic_acid_corrosion, cui_risk_assessment,
    erosion_velocity_api14e, erosion_rate_dnv_o501,
    inhibitor_selection,
)
from core.corrosion_rate import (
    faraday_corrosion_rate, calculate_pren, galvanic_compatibility,
    corrosion_allowance, PREN_DB, GALVANIC_SERIES,
)

st.title("Corrosion & Process Damage")

tabs = st.tabs([
    "Nelson (HTHA)", "McConomy sulfidation", "Naphthenic acid",
    "CUI risk", "Erosion API 14E", "Erosion DNV O501",
    "Inhibitor selection", "Faraday rate", "PREN",
    "Galvanic compatibility", "Corrosion allowance",
])

# ── Nelson ───────────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("API 941 Nelson curves (HTHA)")
    c1, c2, c3 = st.columns(3)
    with c1:
        mat = st.selectbox("Material", sorted(NELSON_CURVES.keys()))
    with c2:
        T = st.number_input("Temperature (°C)", value=350.0)
    with c3:
        P = st.number_input("H2 partial pressure (bar)", value=50.0)
    if st.button("Check Nelson"):
        try:
            r = check_nelson_curve(mat, T, P)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── McConomy ─────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("McConomy sulfidation")
    c1, c2, c3 = st.columns(3)
    with c1:
        mat = st.selectbox("Material", sorted(_MCCONOMY_BASE.keys()), key="mc_mat")
    with c2:
        T = st.number_input("Temperature (°C)", value=400.0, key="mc_T")
    with c3:
        S = st.number_input("Sulfur (wt%)", value=1.0, key="mc_S")
    if st.button("Compute rate", key="mc_btn"):
        try:
            r = mcconomy_sulfidation_rate(mat, T, S)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── NAC ──────────────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Naphthenic acid corrosion")
    c1, c2, c3 = st.columns(3)
    with c1:
        tan = st.number_input("TAN (mgKOH/g)", value=3.0)
        T = st.number_input("Temperature (°C)", value=280.0, key="n_T")
    with c2:
        v = st.number_input("Velocity (m/s)", value=2.0)
        S = st.number_input("Sulfur (wt%)", value=0.5, key="n_S")
    with c3:
        mat = st.text_input("Material", "Carbon_Steel")
    if st.button("Compute NAC"):
        try:
            r = naphthenic_acid_corrosion(tan, T, v, S, mat)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── CUI ──────────────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("CUI risk (API 583 / NACE SP0198)")
    c1, c2, c3 = st.columns(3)
    with c1:
        T = st.number_input("Temperature (°C)", value=120.0, key="cui_T")
        mat = st.text_input("Material", "carbon_steel", key="cui_mat")
    with c2:
        ins = st.selectbox("Insulation", [
            "mineral_wool", "calcium_silicate", "cellular_glass", "foamglass",
            "perlite", "aerogel",
        ])
        coat = st.selectbox("Coating condition", ["good", "fair", "poor"], index=1)
    with c3:
        yrs = st.number_input("Years in service", value=8.0)
    if st.button("Assess CUI"):
        try:
            r = cui_risk_assessment(T, mat, ins, coat, yrs)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── API 14E ──────────────────────────────────────────────────────────────
with tabs[4]:
    st.subheader("Erosion velocity (API RP 14E)")
    c1, c2, c3 = st.columns(3)
    with c1:
        rho = st.number_input("Density (kg/m³)", value=900.0)
    with c2:
        v = st.number_input("Flow velocity (m/s)", value=10.0, key="e14_v")
    with c3:
        C = st.number_input("C factor (100=cont, 125=intermittent)", value=100.0)
        SF = st.number_input("Service factor (1.0 clean, 0.7 sandy)", value=1.0)
    if st.button("Check velocity"):
        try:
            r = erosion_velocity_api14e(rho, v, C, SF)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── DNV O501 ─────────────────────────────────────────────────────────────
with tabs[5]:
    st.subheader("DNV RP O501 sand erosion")
    c1, c2, c3 = st.columns(3)
    with c1:
        v = st.number_input("Velocity (m/s)", value=10.0, key="dnv_v")
        dp = st.number_input("Particle dia (mm)", value=0.3)
        rp = st.number_input("Particle density (kg/m³)", value=2650.0)
    with c2:
        rf = st.number_input("Fluid density (kg/m³)", value=900.0)
        mu = st.number_input("Fluid viscosity (Pa·s)", value=0.001, format="%.4f")
        Dp = st.number_input("Pipe dia (mm)", value=100.0)
    with c3:
        geom = st.selectbox("Geometry", [
            "elbow_90", "elbow_45", "tee", "straight", "reducer", "valve_globe"
        ])
        HV = st.number_input("Material hardness HV", value=200.0)
        sand = st.number_input("Sand rate (kg/s)", value=0.001, format="%.5f")
    if st.button("Compute erosion"):
        try:
            r = erosion_rate_dnv_o501(v, dp, rp, rf, mu, Dp, geom, HV, sand)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Inhibitor ────────────────────────────────────────────────────────────
with tabs[6]:
    st.subheader("Inhibitor selection")
    c1, c2, c3 = st.columns(3)
    with c1:
        fl = st.selectbox("Fluid type", ["oil", "gas", "produced_water", "sweet_gas", "sour_gas"])
        T = st.number_input("Temperature (°C)", value=80.0, key="inh_T")
        P = st.number_input("Pressure (bar)", value=50.0, key="inh_P")
    with c2:
        co2 = st.number_input("CO2 (%)", value=2.0)
        h2s = st.number_input("H2S (ppm)", value=10.0)
        cl = st.number_input("Chlorides (ppm)", value=5000.0)
    with c3:
        v = st.number_input("Velocity (m/s)", value=2.0, key="inh_v")
        mat = st.text_input("Material", "carbon_steel", key="inh_mat")
        o2 = st.number_input("Oxygen (ppb)", value=5.0)
    if st.button("Recommend inhibitor"):
        try:
            r = inhibitor_selection(fl, T, P, co2, h2s, cl, v, mat, o2)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Faraday ──────────────────────────────────────────────────────────────
with tabs[7]:
    st.subheader("Faraday corrosion rate")
    c1, c2, c3 = st.columns(3)
    with c1:
        i = st.number_input("Current density (A/m²)", value=0.1, format="%.4f")
    with c2:
        EW = st.number_input("Equiv weight (g/equiv)", value=27.92)
    with c3:
        rho = st.number_input("Density (g/cm³)", value=7.87)
    metal = st.text_input("Metal label", "Fe")
    if st.button("Compute"):
        try:
            r = faraday_corrosion_rate(i, EW, rho, metal)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── PREN ─────────────────────────────────────────────────────────────────
with tabs[8]:
    st.subheader("Pitting Resistance Equivalent Number")
    uns = st.selectbox("UNS", sorted(PREN_DB.keys()))
    if st.button("Lookup PREN"):
        try:
            r = calculate_pren(uns)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
    with st.expander("Full PREN table"):
        st.dataframe(pd.DataFrame([{"UNS": k, "PREN": v} for k, v in PREN_DB.items()]),
                     use_container_width=True)

# ── Galvanic ─────────────────────────────────────────────────────────────
with tabs[9]:
    st.subheader("Galvanic compatibility")
    c1, c2 = st.columns(2)
    with c1:
        a = st.selectbox("UNS A", sorted(GALVANIC_SERIES.keys()))
    with c2:
        b = st.selectbox("UNS B", sorted(GALVANIC_SERIES.keys()), index=1)
    if st.button("Assess pair"):
        try:
            r = galvanic_compatibility(a, b)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Corrosion allowance ──────────────────────────────────────────────────
with tabs[10]:
    st.subheader("Corrosion allowance sizing")
    c1, c2, c3 = st.columns(3)
    with c1:
        rate = st.number_input("Rate (mm/yr)", value=0.1)
    with c2:
        life = st.number_input("Design life (yr)", value=20.0)
    with c3:
        SF = st.number_input("Safety factor", value=1.5)
    if st.button("Compute CA"):
        ca = corrosion_allowance(rate, life, SF)
        st.success(f"Corrosion allowance = {ca} mm")
