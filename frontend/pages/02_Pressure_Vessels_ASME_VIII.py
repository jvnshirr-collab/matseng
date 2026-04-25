"""Pressure Vessels — ASME VIII Division 1 calculators."""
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

from core.asme_viii import (
    cylindrical_shell, spherical_shell, ellipsoidal_head,
    nozzle_reinforcement, nozzle_reinforcement_full,
    hydro_test_pressure, external_pressure_cylinder, external_pressure_sphere,
    pwht_lookup, _PWHT_TABLE,
)

st.title("Pressure Vessels — ASME VIII Div 1")

tabs = st.tabs([
    "Cyl. shell (UG-27)", "Sph. shell (UG-27)", "Ellipsoidal head (UG-32)",
    "Ext. P cylinder (UG-28)", "Ext. P sphere (UG-28)",
    "Nozzle UG-37 (simple)", "Nozzle UG-37 (full)",
    "Hydro test (UG-99)", "PWHT (UCS-56)",
])

# ── Cylindrical shell ────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("UG-27(c): Cylindrical shell under internal pressure")
    c1, c2, c3 = st.columns(3)
    with c1:
        P = st.number_input("Design pressure (MPa)", value=2.0, key="cyl_P")
        R = st.number_input("Inside radius (mm)", value=500.0, key="cyl_R")
    with c2:
        S = st.number_input("Allowable stress (MPa)", value=138.0, key="cyl_S")
        E = st.number_input("Joint efficiency", value=1.0, min_value=0.0, max_value=1.0, key="cyl_E")
    with c3:
        CA = st.number_input("Corrosion allowance (mm)", value=3.0, key="cyl_CA")
        tn = st.number_input("Nominal thickness (mm, 0 = skip MAWP)", value=0.0, key="cyl_tn")
    if st.button("Compute", key="cyl_btn"):
        try:
            r = cylindrical_shell(P, R, S, E, CA, tn if tn > 0 else None)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Spherical shell ──────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("UG-27(d): Spherical shell under internal pressure")
    c1, c2, c3 = st.columns(3)
    with c1:
        P = st.number_input("Design pressure (MPa)", value=2.0, key="sph_P")
        R = st.number_input("Inside radius (mm)", value=500.0, key="sph_R")
    with c2:
        S = st.number_input("Allowable stress (MPa)", value=138.0, key="sph_S")
        E = st.number_input("Joint efficiency", value=1.0, min_value=0.0, max_value=1.0, key="sph_E")
    with c3:
        CA = st.number_input("Corrosion allowance (mm)", value=3.0, key="sph_CA")
    if st.button("Compute", key="sph_btn"):
        try:
            r = spherical_shell(P, R, S, E, CA)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Ellipsoidal head ─────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("UG-32(d): Ellipsoidal head")
    c1, c2, c3 = st.columns(3)
    with c1:
        P = st.number_input("Design pressure (MPa)", value=2.0, key="ell_P")
        D = st.number_input("Inside diameter (mm)", value=1000.0, key="ell_D")
    with c2:
        S = st.number_input("Allowable stress (MPa)", value=138.0, key="ell_S")
        E = st.number_input("Joint efficiency", value=1.0, min_value=0.0, max_value=1.0, key="ell_E")
    with c3:
        ratio = st.number_input("Major/minor ratio (2.0 = std)", value=2.0, key="ell_ratio")
        CA = st.number_input("Corrosion allowance (mm)", value=3.0, key="ell_CA")
    if st.button("Compute", key="ell_btn"):
        try:
            r = ellipsoidal_head(P, D, S, E, ratio, CA)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── External pressure cylinder ───────────────────────────────────────────
with tabs[3]:
    st.subheader("UG-28(c): External pressure cylinder")
    c1, c2, c3 = st.columns(3)
    with c1:
        P = st.number_input("External pressure (MPa)", value=0.1, key="ec_P")
        Do = st.number_input("Outside diameter (mm)", value=1000.0, key="ec_Do")
    with c2:
        L = st.number_input("Unsupported length (mm)", value=3000.0, key="ec_L")
        Emod = st.number_input("Elastic modulus (GPa)", value=200.0, key="ec_E")
    with c3:
        Sy = st.number_input("Yield strength (MPa)", value=250.0, key="ec_Sy")
        CA = st.number_input("Corrosion allowance (mm)", value=0.0, key="ec_CA")
    if st.button("Compute", key="ec_btn"):
        try:
            r = external_pressure_cylinder(P, Do, L, Emod, Sy, CA)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── External pressure sphere ─────────────────────────────────────────────
with tabs[4]:
    st.subheader("UG-28(d): External pressure sphere")
    c1, c2, c3 = st.columns(3)
    with c1:
        P = st.number_input("External pressure (MPa)", value=0.1, key="es_P")
    with c2:
        Ro = st.number_input("Outside radius (mm)", value=500.0, key="es_Ro")
        Emod = st.number_input("Elastic modulus (GPa)", value=200.0, key="es_E")
    with c3:
        Sy = st.number_input("Yield strength (MPa)", value=250.0, key="es_Sy")
        CA = st.number_input("Corrosion allowance (mm)", value=0.0, key="es_CA")
    if st.button("Compute", key="es_btn"):
        try:
            r = external_pressure_sphere(P, Ro, Emod, Sy, CA)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Nozzle simple ────────────────────────────────────────────────────────
with tabs[5]:
    st.subheader("UG-37 (simplified area check)")
    c1, c2, c3 = st.columns(3)
    with c1:
        t_shell = st.number_input("Shell thickness (mm)", value=12.0, key="nz_tshell")
        nz_od = st.number_input("Nozzle OD (mm)", value=150.0, key="nz_od")
    with c2:
        nz_t = st.number_input("Nozzle thickness (mm)", value=10.0, key="nz_t")
        P = st.number_input("Design pressure (MPa)", value=2.0, key="nz_P")
    with c3:
        S = st.number_input("Allowable stress (MPa)", value=138.0, key="nz_S")
        E = st.number_input("Joint efficiency", value=1.0, min_value=0.0, max_value=1.0, key="nz_E")
    if st.button("Compute", key="nz_btn"):
        try:
            r = nozzle_reinforcement(t_shell, nz_od, nz_t, P, S, E)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Nozzle full ──────────────────────────────────────────────────────────
with tabs[6]:
    st.subheader("UG-37 full area replacement (A1+A2+A3+A5)")
    c1, c2, c3 = st.columns(3)
    with c1:
        t_shell = st.number_input("Shell thickness (mm)", value=15.0, key="nzf_tshell")
        S_shell = st.number_input("Shell allowable (MPa)", value=138.0, key="nzf_Sshell")
        P = st.number_input("Design pressure (MPa)", value=2.0, key="nzf_P")
    with c2:
        nz_od = st.number_input("Nozzle OD (mm)", value=150.0, key="nzf_od")
        nz_t = st.number_input("Nozzle thickness (mm)", value=10.0, key="nzf_t")
        S_nz = st.number_input("Nozzle allowable (MPa)", value=138.0, key="nzf_Snz")
    with c3:
        E = st.number_input("Joint efficiency", value=1.0, min_value=0.0, max_value=1.0, key="nzf_E")
        inward = st.number_input("Inward projection (mm)", value=0.0, key="nzf_in")
        pad_t = st.number_input("Pad thickness (mm)", value=0.0, key="nzf_padt")
        pad_od = st.number_input("Pad OD (mm)", value=0.0, key="nzf_padod")
    if st.button("Compute", key="nzf_btn"):
        try:
            r = nozzle_reinforcement_full(
                t_shell, S_shell, nz_od, nz_t, S_nz, P, E, inward, pad_t, pad_od,
            )
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Hydro test ───────────────────────────────────────────────────────────
with tabs[7]:
    st.subheader("UG-99: Hydro / pneumatic test pressure")
    c1, c2 = st.columns(2)
    with c1:
        P = st.number_input("Design pressure / MAWP (MPa)", value=2.0, key="ht_P")
    with c2:
        tt = st.selectbox("Test type", ["hydrostatic", "pneumatic"], key="ht_type")
    if st.button("Compute", key="ht_btn"):
        try:
            r = hydro_test_pressure(P, test_type=tt)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── PWHT ─────────────────────────────────────────────────────────────────
with tabs[8]:
    st.subheader("UCS-56 / UW-40 PWHT lookup")
    c1, c2 = st.columns(2)
    with c1:
        p_no = st.selectbox("P-number", sorted(_PWHT_TABLE.keys()), key="pw_pno")
    with c2:
        t = st.number_input("Weld thickness (mm)", value=25.0, key="pw_t")
    if st.button("Lookup", key="pw_btn"):
        try:
            r = pwht_lookup(int(p_no), t)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
    with st.expander("P-number summary"):
        rows = []
        for pn, entries in _PWHT_TABLE.items():
            first = entries[0]
            rows.append({
                "P-number": pn,
                "Required (first tier)": first[1],
                "Temp range °C": f"{first[2]}-{first[3]}",
                "Notes": first[7],
            })
        import pandas as pd
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
