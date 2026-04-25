"""Fatigue — S-N lookup, Miner, Goodman/Gerber/Soderberg, advanced criteria."""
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

from core.fatigue import (
    SN_CURVES, goodman_criterion, gerber_criterion, soderberg_criterion,
    miners_rule,
)
from core.advanced_fatigue import (
    sines_criterion, crossland_criterion, coffin_manson, swt_parameter,
    fit_charpy_dbtt, weibull_fit,
)

st.title("Fatigue")

tabs = st.tabs([
    "S-N cycles", "Browse S-N curves (116)",
    "Goodman/Gerber/Soderberg", "Miner damage",
    "Sines / Crossland (multiaxial)", "Coffin-Manson / SWT",
    "Charpy DBTT fit", "Weibull fit",
])

# ── S-N cycles ───────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Cycles to failure from S-N curve")
    curve_key = st.selectbox("S-N curve", sorted(SN_CURVES.keys()))
    sa = st.number_input("Stress amplitude (MPa)", value=200.0)
    if st.button("Compute cycles"):
        try:
            r = SN_CURVES[curve_key].cycles(sa)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Browse ───────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader(f"S-N curve library ({len(SN_CURVES)} curves)")
    rows = []
    for k, c in SN_CURVES.items():
        rows.append({
            "Key": k, "Name": c.name,
            "UTS_MPa": c.ultimate_strength_mpa,
            "Endurance_MPa": c.endurance_limit_mpa,
            "slope_b": c.slope_b,
            "ref_cycles": c.ref_cycles,
            "ref_stress_MPa": c.ref_stress_mpa,
        })
    search = st.text_input("Filter by name/key", "")
    df = pd.DataFrame(rows)
    if search:
        q = search.lower()
        df = df[df.apply(lambda r: q in str(r["Key"]).lower() or q in str(r["Name"]).lower(), axis=1)]
    st.dataframe(df, use_container_width=True, height=500)

# ── Goodman / Gerber / Soderberg ─────────────────────────────────────────
with tabs[2]:
    st.subheader("Mean-stress correction")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        sm = st.number_input("Mean stress (MPa)", value=100.0)
    with c2:
        sa = st.number_input("Alternating stress (MPa)", value=150.0, key="gg_sa")
    with c3:
        Su = st.number_input("UTS (MPa)", value=500.0)
    with c4:
        Sy = st.number_input("Yield (MPa)", value=350.0)
    if st.button("Compute all three"):
        try:
            g = goodman_criterion(sm, sa, Su, Sy)
            ge = gerber_criterion(sm, sa, Su)
            so = soderberg_criterion(sm, sa, Sy)
            st.json({"goodman": asdict(g), "gerber": asdict(ge), "soderberg": asdict(so)})
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Miner ────────────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("Miner cumulative damage")
    st.caption("Enter blocks: each row = stress amplitude + cycles applied + SN curve key.")
    default = pd.DataFrame([
        {"stress_mpa": 300, "cycles_applied": 1e4, "curve_key": "steel_smooth"},
        {"stress_mpa": 200, "cycles_applied": 1e5, "curve_key": "steel_smooth"},
    ])
    ed = st.data_editor(default, num_rows="dynamic", use_container_width=True)
    if st.button("Compute damage"):
        try:
            blocks = []
            for _, row in ed.iterrows():
                key = row["curve_key"]
                if key not in SN_CURVES:
                    raise ValueError(f"Unknown curve '{key}'")
                blocks.append({
                    "stress_mpa": float(row["stress_mpa"]),
                    "cycles_applied": float(row["cycles_applied"]),
                    "curve": SN_CURVES[key],
                })
            r = miners_rule(blocks)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Sines / Crossland ────────────────────────────────────────────────────
with tabs[4]:
    st.subheader("Multiaxial fatigue criteria")
    c1, c2, c3 = st.columns(3)
    with c1:
        sa1 = st.number_input("σa1 principal amplitude (MPa)", value=150.0, key="sc_a1")
        sa2 = st.number_input("σa2 principal amplitude (MPa)", value=100.0, key="sc_a2")
        sa3 = st.number_input("σa3 principal amplitude (MPa)", value=0.0, key="sc_a3")
    with c2:
        sm_hyd = st.number_input("σm hydrostatic (MPa, Sines)", value=50.0, key="sc_shyd")
        smax_hyd = st.number_input("σmax hydrostatic (MPa, Crossland)", value=100.0, key="sc_shmax")
    with c3:
        Y = st.number_input("Yield (MPa)", value=350.0, key="sc_Y")
        U = st.number_input("UTS (MPa)", value=500.0, key="sc_U")
    if st.button("Run multiaxial"):
        try:
            s = sines_criterion(sa1, sa2, sa3, sm_hyd, Y, U)
            c = crossland_criterion(sa1, sa2, sa3, smax_hyd, Y, U)
            st.json({"sines": asdict(s), "crossland": asdict(c)})
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Coffin-Manson / SWT ──────────────────────────────────────────────────
with tabs[5]:
    st.subheader("Strain-life fatigue")
    c1, c2, c3 = st.columns(3)
    with c1:
        eps_a = st.number_input("Strain amplitude", value=0.005, format="%.5f")
        E = st.number_input("E (GPa)", value=200.0, key="cm_E")
        Y = st.number_input("Yield (MPa)", value=350.0, key="cm_Y")
    with c2:
        sigmaf = st.number_input("σf' fatigue strength coeff (MPa)", value=1000.0)
        b = st.number_input("b exponent", value=-0.1)
    with c3:
        epsf = st.number_input("εf' fatigue ductility coeff", value=0.5)
        cexp = st.number_input("c exponent", value=-0.6)
    max_s = st.number_input("Max stress (for SWT, MPa)", value=500.0)
    if st.button("Compute"):
        try:
            cm = coffin_manson(eps_a, E, Y, sigmaf, b, epsf, cexp)
            sw = swt_parameter(max_s, eps_a, E, sigmaf, b, epsf, cexp)
            st.json({"coffin_manson": asdict(cm), "swt": asdict(sw)})
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Charpy DBTT ──────────────────────────────────────────────────────────
with tabs[6]:
    st.subheader("Charpy DBTT fit")
    st.caption("Enter (T °C, CVN J) pairs.")
    default = pd.DataFrame([
        {"T_C": -60, "CVN_J": 10},
        {"T_C": -40, "CVN_J": 25},
        {"T_C": -20, "CVN_J": 60},
        {"T_C":   0, "CVN_J": 110},
        {"T_C":  20, "CVN_J": 150},
    ])
    ed = st.data_editor(default, num_rows="dynamic", use_container_width=True)
    if st.button("Fit DBTT"):
        try:
            T = [float(r["T_C"]) for _, r in ed.iterrows()]
            E = [float(r["CVN_J"]) for _, r in ed.iterrows()]
            r = fit_charpy_dbtt(T, E)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Weibull ──────────────────────────────────────────────────────────────
with tabs[7]:
    st.subheader("Weibull fit on failure times")
    txt = st.text_area("Failure times (comma/newline separated)", "1200, 1500, 1800, 2200, 2700, 3400, 4200")
    censored = st.checkbox("Censored (right-censored data)", value=False)
    if st.button("Fit Weibull"):
        try:
            data = [float(x.strip()) for x in txt.replace("\n", ",").split(",") if x.strip()]
            r = weibull_fit(data, censored)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
