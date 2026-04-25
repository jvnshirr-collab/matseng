"""Piping (B31.3) and vessel supports (Zick, ASCE 7 wind & seismic)."""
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

from core.piping import (
    pipe_wall_thickness, stress_intensification_factor, thermal_expansion,
    NPS_SCHEDULES,
)
from core.vessel_supports import (
    zick_saddle_analysis, wind_load_asce7, seismic_load_asce7,
)

st.title("Piping (B31.3) & Vessel Supports")

tabs = st.tabs([
    "Pipe wall (B31.3)", "SIF (App D)", "Thermal expansion",
    "NPS schedule table", "Zick saddle", "Wind (ASCE 7)", "Seismic (ASCE 7)",
])

# ── Pipe wall ────────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("B31.3 §304.1.2 — Wall thickness")
    c1, c2, c3 = st.columns(3)
    with c1:
        P = st.number_input("Design pressure (MPa)", value=5.0, key="pw_P")
        OD = st.number_input("OD (mm)", value=168.3, key="pw_OD")
    with c2:
        S = st.number_input("Allowable stress (MPa)", value=138.0, key="pw_S")
        Q = st.number_input("Quality factor E", value=1.0, min_value=0.0, max_value=1.0, key="pw_Q")
    with c3:
        CA = st.number_input("Corrosion allowance (mm)", value=1.5, key="pw_CA")
        MT = st.number_input("Mill tolerance (%)", value=12.5, key="pw_MT")
        tn = st.number_input("Nominal t (mm, 0 = skip)", value=0.0, key="pw_tn")
    if st.button("Compute", key="pw_btn"):
        try:
            r = pipe_wall_thickness(P, OD, S, Q, CA, MT, tn if tn > 0 else None)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── SIF ──────────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Stress Intensification Factor (B31.3 App D)")
    c1, c2, c3 = st.columns(3)
    with c1:
        OD = st.number_input("OD (mm)", value=168.3, key="sif_OD")
    with c2:
        t = st.number_input("Wall (mm)", value=7.11, key="sif_t")
    with c3:
        br = st.number_input("Bend radius (mm, 0 = N/A)", value=250.0, key="sif_br")
    ft = st.selectbox("Fitting type", ["butt_weld_elbow", "elbow", "tee", "other"], key="sif_ft")
    if st.button("Compute", key="sif_btn"):
        try:
            r = stress_intensification_factor(OD, t, br if br > 0 else None, ft)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Thermal expansion ────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Thermal expansion / constrained stress")
    c1, c2, c3 = st.columns(3)
    with c1:
        L = st.number_input("Length (mm)", value=10000.0, key="te_L")
        dT = st.number_input("ΔT (°C)", value=150.0, key="te_dT")
    with c2:
        alpha = st.number_input("α (1/°C)", value=12e-6, format="%.2e", key="te_a")
        Emod = st.number_input("E (GPa)", value=200.0, key="te_E")
    with c3:
        A = st.number_input("Cross-section area (mm²)", value=1000.0, key="te_A")
        fixed = st.checkbox("Fixed ends", value=True, key="te_fix")
    if st.button("Compute", key="te_btn"):
        try:
            r = thermal_expansion(L, dT, alpha, Emod, A, fixed)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── NPS table ────────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("NPS / Schedule table")
    rows = []
    for nps, scheds in NPS_SCHEDULES.items():
        for sch, (od, t) in scheds.items():
            rows.append({"NPS": nps, "Schedule": sch, "OD_mm": od, "Wall_mm": t})
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

# ── Zick ─────────────────────────────────────────────────────────────────
with tabs[4]:
    st.subheader("Zick horizontal saddle analysis")
    c1, c2, c3 = st.columns(3)
    with c1:
        W = st.number_input("Vessel weight (N)", value=500000.0, key="z_W")
        OD = st.number_input("Shell OD (mm)", value=2000.0, key="z_OD")
        t = st.number_input("Shell thickness (mm)", value=16.0, key="z_t")
    with c2:
        L = st.number_input("T-T length (mm)", value=8000.0, key="z_L")
        theta = st.number_input("Saddle angle (°)", value=120.0, key="z_th")
        A = st.number_input("A dist tangent→saddle (mm, 0 = auto)", value=0.0, key="z_A")
    with c3:
        H = st.number_input("Head depth (mm, 0 = auto)", value=0.0, key="z_H")
        S = st.number_input("Allowable stress (MPa)", value=138.0, key="z_S")
        ring = st.checkbox("Ring stiffener", value=False, key="z_ring")
    if st.button("Compute", key="z_btn"):
        try:
            r = zick_saddle_analysis(W, OD, t, L, theta, A, H, S, ring)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Wind ─────────────────────────────────────────────────────────────────
with tabs[5]:
    st.subheader("Wind load (ASCE 7)")
    c1, c2, c3 = st.columns(3)
    with c1:
        H = st.number_input("Vessel height (m)", value=20.0, key="w_H")
        OD = st.number_input("Vessel OD (mm)", value=2000.0, key="w_OD")
        W = st.number_input("Vessel weight (N)", value=500000.0, key="w_W")
    with c2:
        V = st.number_input("Wind speed (km/h)", value=160.0, key="w_V")
        exp = st.selectbox("Exposure", ["A", "B", "C", "D"], index=2, key="w_exp")
        I = st.number_input("Importance factor", value=1.15, key="w_I")
    with c3:
        ts = st.number_input("Skirt thickness (mm)", value=12.0, key="w_ts")
        Ds = st.number_input("Skirt OD (mm, 0 = vessel OD)", value=0.0, key="w_Ds")
        nb = st.number_input("Anchor bolts", value=8, step=1, key="w_nb")
        S = st.number_input("Allowable stress (MPa)", value=138.0, key="w_S")
    if st.button("Compute", key="w_btn"):
        try:
            r = wind_load_asce7(H, OD, W, V, exp, I, ts, Ds, int(nb), S)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Seismic ──────────────────────────────────────────────────────────────
with tabs[6]:
    st.subheader("Seismic (ASCE 7 ELF)")
    c1, c2, c3 = st.columns(3)
    with c1:
        W = st.number_input("Vessel weight (N)", value=500000.0, key="sv_W")
        H = st.number_input("Vessel height (m)", value=20.0, key="sv_H")
        OD = st.number_input("Vessel OD (mm)", value=2000.0, key="sv_OD")
    with c2:
        SDS = st.number_input("SDS (g)", value=0.5, key="sv_SDS")
        SD1 = st.number_input("SD1 (g)", value=0.3, key="sv_SD1")
        Ie = st.number_input("Importance Ie", value=1.25, key="sv_Ie")
    with c3:
        R = st.number_input("R factor", value=3.0, key="sv_R")
        ts = st.number_input("Skirt thickness (mm)", value=12.0, key="sv_ts")
        Ds = st.number_input("Skirt OD (mm, 0 = vessel OD)", value=0.0, key="sv_Ds")
        S = st.number_input("Allowable stress (MPa)", value=138.0, key="sv_S")
    if st.button("Compute", key="sv_btn"):
        try:
            r = seismic_load_asce7(W, H, OD, SDS, SD1, Ie, R, ts, Ds, S)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
