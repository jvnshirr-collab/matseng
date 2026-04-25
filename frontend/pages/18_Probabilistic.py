"""Probabilistic & uncertainty — Monte Carlo, FORM, RBI, MC propagation."""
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

from core.probabilistic import (
    StochasticVariable, monte_carlo_reliability, form_reliability,
    rbi_assessment, POD_CURVES,
)
from core.uncertainty import (
    UncertainParam, mc_pressure_vessel_thickness, mc_fad_assessment,
    mc_fatigue_life, mc_remaining_life,
)

st.title("Probabilistic / Reliability")

tabs = st.tabs([
    "MC reliability (g(X))", "FORM (Hasofer-Lind)",
    "RBI (simplified)", "POD curves",
    "MC PV thickness", "MC FAD", "MC fatigue life", "MC remaining life",
])

# ── MC reliability ───────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Monte Carlo reliability — limit state R - L")
    st.caption("Simple R−L margin with normal R and L. Failure when R < L.")
    c1, c2 = st.columns(2)
    with c1:
        Rmu = st.number_input("R mean", value=350.0)
        Rstd = st.number_input("R std", value=30.0)
    with c2:
        Lmu = st.number_input("L mean", value=200.0)
        Lstd = st.number_input("L std", value=20.0)
    n_sim = st.slider("Simulations", 1000, 200000, 50000, step=1000)
    if st.button("Run MC"):
        try:
            vars_ = [
                StochasticVariable("R", Rmu, Rstd),
                StochasticVariable("L", Lmu, Lstd),
            ]
            g = lambda v: v["R"] - v["L"]
            r = monte_carlo_reliability(vars_, g, n_sim)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── FORM ─────────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("FORM — first-order reliability")
    c1, c2 = st.columns(2)
    with c1:
        Rmu = st.number_input("R mean", value=350.0, key="form_Rm")
        Rstd = st.number_input("R std", value=30.0, key="form_Rs")
    with c2:
        Lmu = st.number_input("L mean", value=200.0, key="form_Lm")
        Lstd = st.number_input("L std", value=20.0, key="form_Ls")
    if st.button("Run FORM"):
        try:
            vars_ = [
                StochasticVariable("R", Rmu, Rstd),
                StochasticVariable("L", Lmu, Lstd),
            ]
            g = lambda v: v["R"] - v["L"]
            r = form_reliability(vars_, g)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── RBI simplified ───────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Simplified RBI (API 581)")
    c1, c2, c3 = st.columns(3)
    with c1:
        area = st.number_input("Consequence area (m²)", value=100.0)
        rate = st.number_input("Damage rate (mm/yr)", value=0.15)
    with c2:
        rl = st.number_input("Remaining life (yr)", value=12.0)
        tox = st.selectbox("Fluid toxicity", ["low", "high"])
    with c3:
        eff = st.selectbox("Inspection effectiveness",
                           ["highly_effective", "fairly_effective",
                            "marginally_effective", "ineffective"])
    if st.button("Run RBI"):
        try:
            r = rbi_assessment(area, rate, rl, tox, eff)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── POD curves ───────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("POD curves (probabilistic.POD_CURVES)")
    rows = [{
        "Key": k, "Method": p.method,
        "a50 (mm)": p.a_50, "a90 (mm)": p.a_90, "a90/95 (mm)": p.a_9095,
    } for k, p in POD_CURVES.items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
    c1, c2 = st.columns(2)
    with c1:
        key = st.selectbox("POD curve", sorted(POD_CURVES.keys()), key="pp_pod_k")
    with c2:
        a = st.number_input("Crack a (mm)", value=2.0, key="pp_pod_a")
    if st.button("Compute POD", key="pp_pod_btn"):
        st.metric("POD", f"{POD_CURVES[key].pod_at(a)*100:.1f} %")

# ── MC PV thickness ──────────────────────────────────────────────────────
with tabs[4]:
    st.subheader("Monte Carlo — UG-27 cylindrical thickness")
    c1, c2, c3 = st.columns(3)
    with c1:
        Pn = st.number_input("P nominal (MPa)", value=2.0)
        Pcov = st.number_input("P COV", value=0.05)
    with c2:
        Rn = st.number_input("R nominal (mm)", value=500.0)
        Rcov = st.number_input("R COV", value=0.02)
    with c3:
        Sn = st.number_input("S nominal (MPa)", value=138.0)
        Scov = st.number_input("S COV", value=0.05)
    E = st.number_input("Joint efficiency E", value=1.0, min_value=0.1, max_value=1.0)
    n = st.slider("Samples", 1000, 100000, 10000, step=1000, key="mcpv_n")
    fl = st.number_input("Failure limit (mm, optional)", value=0.0, key="mcpv_fl")
    if st.button("Run MC PV"):
        try:
            r = mc_pressure_vessel_thickness(
                UncertainParam(Pn, Pcov), UncertainParam(Rn, Rcov),
                UncertainParam(Sn, Scov), E, n,
                failure_limit_mm=fl if fl > 0 else None,
            )
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── MC FAD ───────────────────────────────────────────────────────────────
with tabs[5]:
    st.subheader("Monte Carlo FAD assessment")
    c1, c2 = st.columns(2)
    with c1:
        Kr = st.number_input("Kr nominal", value=0.6)
        Kr_cov = st.number_input("Kr COV", value=0.10)
    with c2:
        Lr = st.number_input("Lr nominal", value=0.5)
        Lr_cov = st.number_input("Lr COV", value=0.10)
    n2 = st.slider("Samples", 1000, 100000, 10000, step=1000, key="mcfad_n")
    if st.button("Run MC FAD"):
        try:
            r = mc_fad_assessment(Kr, Lr, Kr_cov, Lr_cov, n2)
            st.json(r)
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── MC fatigue life ──────────────────────────────────────────────────────
with tabs[6]:
    st.subheader("Monte Carlo fatigue life")
    from core.fatigue import SN_CURVES
    c1, c2, c3 = st.columns(3)
    with c1:
        sa = st.number_input("Stress amp nominal (MPa)", value=150.0)
    with c2:
        sa_cov = st.number_input("Stress amp COV", value=0.10)
    with c3:
        curve = st.selectbox("S-N curve", sorted(SN_CURVES.keys()))
    n3 = st.slider("Samples", 1000, 100000, 10000, step=1000, key="mcfat_n")
    if st.button("Run MC fatigue"):
        try:
            r = mc_fatigue_life(UncertainParam(sa, sa_cov), curve, n3)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── MC remaining life ────────────────────────────────────────────────────
with tabs[7]:
    st.subheader("Monte Carlo remaining life")
    c1, c2, c3 = st.columns(3)
    with c1:
        tn = st.number_input("Wall nominal (mm)", value=12.0, key="mcrl_t")
        tcov = st.number_input("Wall COV", value=0.05, key="mcrl_tc")
    with c2:
        rn = st.number_input("Rate nominal (mm/yr)", value=0.15, key="mcrl_r")
        rcov = st.number_input("Rate COV", value=0.30, key="mcrl_rc")
    with c3:
        tmin = st.number_input("Min thickness (mm)", value=6.0, key="mcrl_tm")
    n4 = st.slider("Samples", 1000, 100000, 10000, step=1000, key="mcrl_n")
    if st.button("Run MC remaining life"):
        try:
            r = mc_remaining_life(
                UncertainParam(tn, tcov), UncertainParam(rn, rcov),
                tmin, n4,
            )
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
