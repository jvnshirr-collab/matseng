"""Fracture mechanics and Fitness-For-Service (BS 7910 / API 579)."""
from __future__ import annotations
import os
import sys
import math
from dataclasses import asdict

_HERE = os.path.dirname(os.path.abspath(__file__))
_FRONTEND = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_FRONTEND)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st

from core.fracture import stress_intensity, critical_crack_size, ctod_from_K
from core.fitness_for_service import (
    fad_assessment, leak_before_break, weld_residual_stress,
)
from core.fatigue import paris_crack_growth

st.title("Fracture & Fitness-For-Service")

tabs = st.tabs([
    "K_I stress intensity", "Critical crack", "CTOD",
    "FAD (BS 7910)", "Leak-before-break", "Weld residual stress",
    "Paris crack growth",
])

GEOM = ["through_crack", "edge_crack", "surface_crack"]

# ── K_I ──────────────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Mode I stress intensity K_I")
    c1, c2, c3 = st.columns(3)
    with c1:
        sig = st.number_input("Stress (MPa)", value=200.0, key="ki_sig")
    with c2:
        a = st.number_input("Crack size (mm)", value=5.0, key="ki_a")
    with c3:
        geom = st.selectbox("Geometry", GEOM, key="ki_g")
    W = st.number_input("Width (mm, 0 = infinite)", value=0.0, key="ki_W")
    if st.button("Compute K_I"):
        try:
            r = stress_intensity(sig, a, geom, W if W > 0 else None)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Critical crack ───────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Critical crack size from K_Ic")
    c1, c2, c3 = st.columns(3)
    with c1:
        Kic = st.number_input("K_Ic (MPa√m)", value=60.0)
    with c2:
        sig = st.number_input("Applied stress (MPa)", value=200.0, key="cc_sig")
    with c3:
        geom = st.selectbox("Geometry", GEOM, key="cc_g")
    SF = st.number_input("Safety factor", value=2.0)
    if st.button("Compute a_c"):
        try:
            r = critical_crack_size(Kic, sig, geom, SF)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── CTOD ─────────────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("CTOD from K")
    c1, c2, c3 = st.columns(3)
    with c1:
        K = st.number_input("K_I (MPa√m)", value=50.0)
    with c2:
        Y = st.number_input("Yield (MPa)", value=350.0, key="ct_Y")
    with c3:
        E = st.number_input("E (GPa)", value=200.0, key="ct_E")
    if st.button("Compute CTOD"):
        try:
            r = ctod_from_K(K, Y, E)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── FAD ──────────────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("FAD assessment (BS 7910)")
    c1, c2, c3 = st.columns(3)
    with c1:
        a = st.number_input("Crack size (mm)", value=5.0, key="fad_a")
        sig = st.number_input("Applied stress (MPa)", value=200.0, key="fad_sig")
        Kic = st.number_input("K_Ic (MPa√m)", value=60.0, key="fad_Kic")
    with c2:
        Y = st.number_input("Yield (MPa)", value=350.0, key="fad_Y")
        U = st.number_input("Tensile (MPa)", value=500.0, key="fad_U")
        RS = st.number_input("Weld residual (MPa)", value=0.0, key="fad_RS")
    with c3:
        geom = st.selectbox("Geometry", GEOM, index=1, key="fad_g")
        level = st.selectbox("FAD level", [1, 2], index=0, key="fad_L")
    if st.button("Run FAD"):
        try:
            r = fad_assessment(a, sig, Kic, Y, U, geom, int(level), RS)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── LBB ──────────────────────────────────────────────────────────────────
with tabs[4]:
    st.subheader("Leak-before-break")
    c1, c2, c3 = st.columns(3)
    with c1:
        t = st.number_input("Wall thickness (mm)", value=15.0, key="lbb_t")
        OD = st.number_input("Pipe OD (mm)", value=500.0, key="lbb_OD")
    with c2:
        Kic = st.number_input("K_Ic (MPa√m)", value=80.0, key="lbb_K")
        Y = st.number_input("Yield (MPa)", value=350.0, key="lbb_Y")
    with c3:
        P = st.number_input("Design P (MPa)", value=5.0, key="lbb_P")
    if st.button("Assess LBB"):
        try:
            r = leak_before_break(t, OD, Kic, Y, P)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Weld residual stress ─────────────────────────────────────────────────
with tabs[5]:
    st.subheader("Weld residual stress (BS 7910 Annex Q)")
    c1, c2, c3 = st.columns(3)
    with c1:
        Y = st.number_input("Yield (MPa)", value=350.0, key="rs_Y")
    with c2:
        wt = st.selectbox("Weld type", ["butt", "fillet", "other"])
    with c3:
        pwht = st.checkbox("PWHT applied", value=False)
    if st.button("Compute RS"):
        try:
            r = weld_residual_stress(Y, wt, pwht)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Paris crack growth ───────────────────────────────────────────────────
with tabs[6]:
    st.subheader("Paris law crack growth")
    st.caption("ΔK(a) = Y · Δσ · √(π · a/1000) (a in mm).")
    c1, c2, c3 = st.columns(3)
    with c1:
        a0 = st.number_input("Initial crack a0 (mm)", value=1.0)
        af = st.number_input("Final crack af (mm)", value=10.0)
    with c2:
        dsig = st.number_input("Δσ stress range (MPa)", value=150.0)
        Y = st.number_input("Y geometry factor", value=1.12)
    with c3:
        C = st.number_input("C (Paris constant)", value=6.9e-12, format="%.2e")
        m = st.number_input("m (Paris exponent)", value=3.0)
        step = st.number_input("Step da (mm)", value=0.01)
    if st.button("Integrate"):
        try:
            def dk_func(a_mm):
                return Y * dsig * math.sqrt(math.pi * a_mm / 1000.0)
            r = paris_crack_growth(a0, af, dk_func, C, m, step)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
