"""Welding — CE, preheat, heat input, HAZ HV, PWHT, fillers, WPS library."""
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

from core.welding import (
    carbon_equivalent, preheat_temperature, heat_input,
    haz_hardness, pwht_requirement,
)
from core.weld_procedures import (
    recommend_filler, FILLER_METALS, WPS_LIBRARY,
)

st.title("Welding")

tabs = st.tabs([
    "Carbon equivalent", "Preheat (EN 1011 / Ito-Bessyo)",
    "Heat input", "HAZ hardness", "PWHT requirement",
    "Filler recommendation", "Filler library", "WPS library",
])

# ── CE ───────────────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Carbon equivalent (IIW + Pcm)")
    c1, c2, c3 = st.columns(3)
    with c1:
        C = st.number_input("C (wt%)", value=0.18)
        Mn = st.number_input("Mn (wt%)", value=1.20)
        Si = st.number_input("Si (wt%)", value=0.30)
    with c2:
        Cr = st.number_input("Cr (wt%)", value=0.10)
        Mo = st.number_input("Mo (wt%)", value=0.05)
        V = st.number_input("V (wt%)", value=0.0)
    with c3:
        Ni = st.number_input("Ni (wt%)", value=0.10)
        Cu = st.number_input("Cu (wt%)", value=0.10)
        mat = st.text_input("Material label", "A516-70")
    if st.button("Compute CE"):
        try:
            r = carbon_equivalent(C, Mn, Si, Cr, Mo, V, Ni, Cu, mat)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Preheat ──────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Preheat temperature")
    c1, c2, c3 = st.columns(3)
    with c1:
        CE = st.number_input("CE_IIW", value=0.45)
    with c2:
        t = st.number_input("Thickness (mm)", value=25.0, key="pp_t")
    with c3:
        Hl = st.selectbox("Hydrogen level", ["low", "medium", "high"])
        meth = st.selectbox("Method", ["EN1011", "Ito-Bessyo"])
    if st.button("Compute preheat"):
        try:
            r = preheat_temperature(CE, t, Hl, meth)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Heat input ───────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Heat input Q = ηVI/v")
    c1, c2, c3 = st.columns(3)
    with c1:
        V = st.number_input("Voltage (V)", value=24.0)
    with c2:
        I = st.number_input("Current (A)", value=180.0)
    with c3:
        v = st.number_input("Travel speed (mm/s)", value=4.0)
        eta = st.number_input("Efficiency η", value=0.8, min_value=0.0, max_value=1.0)
    if st.button("Compute Q"):
        try:
            r = heat_input(V, I, v, eta)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── HAZ HV ───────────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("HAZ hardness (Yurioka)")
    c1, c2 = st.columns(2)
    with c1:
        CE = st.number_input("CE_IIW", value=0.45, key="hz_CE")
    with c2:
        C = st.number_input("C (wt%)", value=0.18, key="hz_C")
    if st.button("Compute HAZ HV"):
        try:
            r = haz_hardness(CE, C)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── PWHT requirement ─────────────────────────────────────────────────────
with tabs[4]:
    st.subheader("PWHT requirement (ASME VIII / NACE)")
    c1, c2, c3 = st.columns(3)
    with c1:
        t = st.number_input("Thickness (mm)", value=25.0, key="pw_t")
    with c2:
        CE = st.number_input("CE_IIW", value=0.45, key="pw_CE")
    with c3:
        svc = st.selectbox("Service", ["general", "sour", "lethal", "high_temp"])
    if st.button("Check PWHT"):
        try:
            r = pwht_requirement(t, CE, svc)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Filler recommendation ────────────────────────────────────────────────
with tabs[5]:
    st.subheader("Filler recommendation")
    c1, c2 = st.columns(2)
    with c1:
        uns = st.text_input("Base metal UNS", "S31603")
    with c2:
        proc = st.selectbox("Process", ["GTAW", "SMAW", "GMAW", "FCAW", "SAW", "any"])
    if st.button("Recommend filler"):
        try:
            r = recommend_filler(uns, proc)
            st.write(f"**{r.notes}**")
            for fm in r.recommended:
                with st.expander(f"{fm.aws_class} — {fm.name}"):
                    st.json(asdict(fm))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Filler library ───────────────────────────────────────────────────────
with tabs[6]:
    st.subheader(f"Filler library ({len(FILLER_METALS)})")
    rows = [{
        "AWS class": fm.aws_class, "Name": fm.name, "Process": fm.process,
        "P-no": fm.p_number, "F-no": fm.f_number, "A-no": fm.a_number,
        "UTS_min_MPa": fm.tensile_min_mpa,
        "Suitable for": ", ".join(fm.suitable_for), "Notes": fm.notes,
    } for fm in FILLER_METALS.values()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True)

# ── WPS library ──────────────────────────────────────────────────────────
with tabs[7]:
    st.subheader(f"WPS library ({len(WPS_LIBRARY)})")
    wps_id = st.selectbox("WPS", sorted(WPS_LIBRARY.keys()))
    w = WPS_LIBRARY[wps_id]
    st.json(asdict(w))
