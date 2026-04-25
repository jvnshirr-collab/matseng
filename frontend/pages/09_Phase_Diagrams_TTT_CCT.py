"""Phase diagrams, TTT/CCT, DBTT, Schaeffler, tempering."""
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

from core.phase_diagrams import (
    query_phase_diagram, schaeffler_prediction,
    BINARY_SYSTEMS, TERNARY_SYSTEMS,
)
from core.ttt_cct import (
    TTT_DATA, CCT_DATA, DBTT_DATABASE,
    calc_ms, calc_ae1, calc_ae3, calc_bainite_start, calc_jominy_hardness,
    tempering_hardness, predict_microstructure,
)

st.title("Phase Diagrams, TTT/CCT, DBTT")

tabs = st.tabs([
    "Binary phase region", "Ternary phase region",
    "Schaeffler (weld)", "TTT atlas", "CCT atlas",
    "DBTT database", "Ms / Ae1 / Ae3 / Bs",
    "Jominy hardness", "Tempering (Hollomon-Jaffe)", "Microstructure from cooling rate",
])

# ── Binary ───────────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader(f"Binary phase region ({len([s for s in BINARY_SYSTEMS if s not in TERNARY_SYSTEMS])} systems)")
    binaries = sorted(s for s in BINARY_SYSTEMS.keys() if s not in TERNARY_SYSTEMS)
    sys_ = st.selectbox("System", binaries, key="bp_sys")
    c1, c2 = st.columns(2)
    with c1:
        comp = st.number_input("Composition (wt% of 2nd element)", value=0.4)
    with c2:
        T = st.number_input("Temperature (°C)", value=800.0)
    if st.button("Query", key="bp_btn"):
        try:
            r = query_phase_diagram(sys_, comp, T)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Ternary ──────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader(f"Ternary phase region ({len(TERNARY_SYSTEMS)} systems)")
    sys_ = st.selectbox("Ternary system", sorted(TERNARY_SYSTEMS), key="tp_sys")
    c1, c2, c3 = st.columns(3)
    with c1:
        a = st.number_input("Composition a (wt%)", value=18.0)
    with c2:
        b = st.number_input("Composition b (wt%)", value=8.0)
    with c3:
        T = st.number_input("Temperature (°C)", value=800.0, key="tp_T")
    if st.button("Query", key="tp_btn"):
        try:
            r = query_phase_diagram(sys_, (a, b), T)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Schaeffler ───────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Schaeffler / WRC-1992 weld microstructure")
    c1, c2, c3 = st.columns(3)
    with c1:
        Cr = st.number_input("Cr (wt%)", value=18.0)
        Ni = st.number_input("Ni (wt%)", value=8.0)
        Mo = st.number_input("Mo (wt%)", value=2.0)
    with c2:
        Mn = st.number_input("Mn (wt%)", value=1.5)
        Si = st.number_input("Si (wt%)", value=0.5)
        Nb = st.number_input("Nb (wt%)", value=0.0)
    with c3:
        C = st.number_input("C (wt%)", value=0.05)
        N = st.number_input("N (wt%)", value=0.06)
    if st.button("Predict", key="sch_btn"):
        try:
            r = schaeffler_prediction(Cr, Ni, Mo, Mn, Si, Nb, C, N)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── TTT ──────────────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader(f"TTT atlas ({len(TTT_DATA)} steels)")
    grade = st.selectbox("Steel grade (UNS)", sorted(TTT_DATA.keys()))
    d = TTT_DATA[grade]
    st.markdown(f"**{d.steel_name}** — UNS {d.steel_uns}")
    st.write({
        "austenitize_temp_c": d.austenitize_temp_c,
        "grain_size_astm": d.grain_size_astm,
        "Ae1_c": d.Ae1_c, "Ae3_c": d.Ae3_c,
        "Ms_c": d.Ms_c, "M50_c": d.M50_c, "M90_c": d.M90_c,
        "source": d.source,
    })
    for nose in d.noses:
        with st.expander(f"{nose.phase} — nose @ {nose.nose_temp_c}°C, {nose.nose_time_s:.1f}s"):
            st.markdown("**Start curve**")
            st.dataframe(pd.DataFrame(nose.start_curve, columns=["T_c", "t_s"]))
            st.markdown("**Finish curve**")
            st.dataframe(pd.DataFrame(nose.finish_curve, columns=["T_c", "t_s"]))

# ── CCT ──────────────────────────────────────────────────────────────────
with tabs[4]:
    st.subheader(f"CCT atlas ({len(CCT_DATA)} steels)")
    rows = []
    for k, d in CCT_DATA.items():
        rows.append({
            "UNS": k, "Name": d.steel_name,
            "Austenitize °C": d.austenitize_temp_c,
            "Crit rate (M) °C/s": d.critical_cooling_rate_martensite_c_s,
            "Crit rate (B) °C/s": d.critical_cooling_rate_bainite_c_s,
            "HRC(M)": d.hardness_at_critical_rates.get("martensite"),
            "HRC(B)": d.hardness_at_critical_rates.get("bainite"),
            "Source": d.source,
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

# ── DBTT ─────────────────────────────────────────────────────────────────
with tabs[5]:
    st.subheader(f"DBTT database ({len(DBTT_DATABASE)} materials)")
    rows = [{
        "Material": d.material,
        "DBTT 20J (°C)": d.dbtt_15ftlb_c,
        "DBTT 47J (°C)": d.dbtt_35ftlb_c,
        "Upper shelf (J)": d.upper_shelf_j,
        "Lower shelf (J)": d.lower_shelf_j,
        "Standard": d.test_standard,
        "Notes": d.notes,
    } for d in DBTT_DATABASE]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, height=500)

# ── Ms / Ae / Bs ─────────────────────────────────────────────────────────
with tabs[6]:
    st.subheader("Ms / Ae1 / Ae3 / Bs from composition")
    c1, c2 = st.columns(2)
    with c1:
        C = st.number_input("C wt%", value=0.40, key="t_C")
        Mn = st.number_input("Mn wt%", value=0.75, key="t_Mn")
        Ni = st.number_input("Ni wt%", value=0.0, key="t_Ni")
    with c2:
        Cr = st.number_input("Cr wt%", value=1.0, key="t_Cr")
        Mo = st.number_input("Mo wt%", value=0.25, key="t_Mo")
        Si = st.number_input("Si wt%", value=0.3, key="t_Si")
    if st.button("Compute temps"):
        try:
            st.json({
                "Ms_c":  calc_ms(C, Mn, Ni, Cr, Mo),
                "Ae1_c": calc_ae1(C, Mn, Ni, Cr, Mo, Si),
                "Ae3_c": calc_ae3(C, Mn, Ni, Cr, Mo, Si),
                "Bs_c":  calc_bainite_start(C, Mn, Ni, Cr, Mo),
            })
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Jominy ───────────────────────────────────────────────────────────────
with tabs[7]:
    st.subheader("Jominy hardness (hardenability)")
    c1, c2, c3 = st.columns(3)
    with c1:
        d = st.number_input("Distance from quench end (mm)", value=10.0)
        C = st.number_input("C wt%", value=0.40, key="j_C")
    with c2:
        Mn = st.number_input("Mn wt%", value=0.75, key="j_Mn")
        Ni = st.number_input("Ni wt%", value=0.0, key="j_Ni")
    with c3:
        Cr = st.number_input("Cr wt%", value=1.0, key="j_Cr")
        Mo = st.number_input("Mo wt%", value=0.25, key="j_Mo")
    if st.button("Compute HRC"):
        try:
            hrc = calc_jominy_hardness(d, C, Mn, Ni, Cr, Mo)
            st.success(f"HRC ≈ {hrc}")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Tempering ────────────────────────────────────────────────────────────
with tabs[8]:
    st.subheader("Tempering (Hollomon-Jaffe)")
    c1, c2, c3 = st.columns(3)
    with c1:
        hrc0 = st.number_input("As-quenched HRC", value=60.0)
    with c2:
        Tt = st.number_input("Tempering T (°C)", value=500.0)
    with c3:
        th = st.number_input("Time (hr)", value=2.0)
    C = st.number_input("C wt%", value=0.40, key="tmp_C")
    if st.button("Compute tempered HRC"):
        try:
            hrc = tempering_hardness(hrc0, Tt, th, C)
            st.success(f"Tempered HRC ≈ {hrc}")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Microstructure from cooling rate ─────────────────────────────────────
with tabs[9]:
    st.subheader("Predict microstructure from cooling rate")
    c1, c2 = st.columns(2)
    with c1:
        rate = st.number_input("Cooling rate (°C/s)", value=50.0)
    with c2:
        uns = st.text_input("UNS (CCT grade or free text)", "G43400")
    if st.button("Predict"):
        try:
            r = predict_microstructure(rate, uns)
            st.success(r)
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
