"""Fitness-For-Service — BS 7910 / API 579."""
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

from core.fitness_for_service import (
    fad_assessment, fad_level1_kr, fad_level2_kr,
    leak_before_break, weld_residual_stress,
)

st.title("Fitness-For-Service (BS 7910 / API 579)")

tabs = st.tabs([
    "FAD assessment", "FAD Level-1 curve", "Leak-before-break",
    "Weld residual stress",
])

# ── FAD assessment ───────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("FAD assessment")
    c1, c2, c3 = st.columns(3)
    with c1:
        a = st.number_input("Crack size (mm)", value=5.0)
        sig = st.number_input("Applied stress (MPa)", value=200.0)
    with c2:
        Kic = st.number_input("K_Ic (MPa√m)", value=80.0)
        ys = st.number_input("Yield (MPa)", value=350.0)
        uts = st.number_input("UTS (MPa)", value=510.0)
    with c3:
        geom = st.selectbox("Geometry", ["edge_crack", "through_crack", "surface_crack"])
        lvl = st.selectbox("Level", [1, 2])
        sigR = st.number_input("Weld residual (MPa)", value=0.0)
    if st.button("Run FAD"):
        try:
            r = fad_assessment(a, sig, Kic, ys, uts, geom, int(lvl), sigR)
            if r.passed:
                st.success(f"PASS — margin {r.margin*100:.1f}%")
            else:
                st.error(f"FAIL — margin {r.margin*100:.1f}%")
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── FAD Level-1 curve ────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("FAD Level-1 curve sampling")
    Lr = st.slider("Lr", 0.0, 1.2, 0.5, step=0.05)
    st.metric("Kr_lim (Level 1)", f"{fad_level1_kr(Lr):.4f}")
    c1, c2 = st.columns(2)
    with c1:
        ys2 = st.number_input("Yield (MPa)", value=350.0, key="l2_y")
    with c2:
        uts2 = st.number_input("UTS (MPa)", value=510.0, key="l2_u")
    st.metric("Kr_lim (Level 2)", f"{fad_level2_kr(Lr, ys2, uts2):.4f}")

# ── LBB ──────────────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Leak-before-break")
    c1, c2, c3 = st.columns(3)
    with c1:
        t = st.number_input("Wall thickness (mm)", value=12.0, key="lbb_t")
        od = st.number_input("Pipe OD (mm)", value=323.9, key="lbb_od")
    with c2:
        Kic2 = st.number_input("K_Ic (MPa√m)", value=80.0, key="lbb_k")
        ys3 = st.number_input("Yield (MPa)", value=350.0, key="lbb_y")
    with c3:
        Pd = st.number_input("Design pressure (MPa)", value=10.0, key="lbb_p")
    if st.button("Run LBB"):
        try:
            r = leak_before_break(t, od, Kic2, ys3, Pd)
            if r.leak_before_break:
                st.success("LBB demonstrated")
            else:
                st.error("LBB NOT demonstrated")
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Weld residual stress ─────────────────────────────────────────────────
with tabs[3]:
    st.subheader("Weld residual stress (BS 7910 Annex Q)")
    c1, c2, c3 = st.columns(3)
    with c1:
        ys4 = st.number_input("Yield (MPa)", value=350.0, key="wr_y")
    with c2:
        wt = st.selectbox("Weld type", ["butt", "fillet"])
    with c3:
        pwht = st.checkbox("PWHT applied?", value=False)
    if st.button("Compute residual stress"):
        try:
            r = weld_residual_stress(ys4, wt, pwht)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
