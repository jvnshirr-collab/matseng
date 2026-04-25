"""Failure analysis — API 571 modes, FMEA, fractography."""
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

from core.failure_analysis import (
    FAILURE_MODE_DB, identify_failure_modes,
    generate_fmea, fractography_report,
)

st.title("Failure Analysis (API 571)")

tabs = st.tabs([
    "Identify failure modes", "Failure mode DB",
    "Generate FMEA", "Fractography",
])

# ── Identify ─────────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Identify failure modes from symptoms")
    syms_text = st.text_area(
        "Symptoms / observations (comma-separated)",
        "branching cracks, chloride, stress corrosion",
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        uns = st.text_input("Material UNS", "S31603")
    with c2:
        T = st.number_input("Temperature (°C)", value=120.0)
    with c3:
        minc = st.slider("Min confidence", 0.0, 1.0, 0.3, step=0.05)
    if st.button("Identify modes"):
        try:
            syms = [s.strip() for s in syms_text.split(",") if s.strip()]
            results = identify_failure_modes(syms, uns, T, minc)
            st.caption(f"{len(results)} matches")
            for r in results:
                with st.expander(
                    f"{r.confidence:.2f} — {r.mode.code}: {r.mode.name}"
                ):
                    st.write(f"**Mechanism:** {r.mode.mechanism}")
                    st.write(f"**API 571 ref:** {r.mode.api_571_ref}")
                    st.write(
                        f"**Temp range (°C):** "
                        f"{r.mode.temperature_range_c[0]}–{r.mode.temperature_range_c[1]}"
                    )
                    st.write(
                        "**Susceptible materials:** "
                        + ", ".join(r.mode.susceptible_materials)
                    )
                    st.write("**Matching symptoms:** " + ", ".join(r.matching_symptoms))
                    st.write("**Prevention:**")
                    for p in r.mode.prevention:
                        st.write(f"- {p}")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── DB ───────────────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader(f"API 571 failure mode database ({len(FAILURE_MODE_DB)})")
    rows = [{
        "Code": m.code, "Name": m.name,
        "Mechanism": m.mechanism,
        "Temp range °C": f"{m.temperature_range_c[0]}–{m.temperature_range_c[1]}",
        "Susceptible UNS": ", ".join(m.susceptible_materials),
        "Indicators": ", ".join(m.indicators),
        "Prevention": "; ".join(m.prevention),
        "API 571 ref": m.api_571_ref,
    } for m in FAILURE_MODE_DB.values()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, height=500)

# ── FMEA ─────────────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Generate FMEA")
    c1, c2, c3 = st.columns(3)
    with c1:
        tag = st.text_input("Equipment tag", "V-201", key="fmea_tag")
        svc = st.text_input("Service", "general", key="fmea_svc")
    with c2:
        uns = st.text_input("Material UNS", "K02501", key="fmea_uns")
        T = st.number_input("Temperature (°C)", value=100.0, key="fmea_T")
    with c3:
        sour = st.checkbox("Sour service?", value=False, key="fmea_sour")
    if st.button("Generate FMEA"):
        try:
            r = generate_fmea(tag, svc, uns, T, sour)
            st.markdown(
                f"**{r.equipment_tag}** — service: {r.service} — "
                f"max RPN: **{r.max_rpn}** — "
                f"critical items: **{len(r.critical_items)}**"
            )
            rows = [asdict(it) for it in r.items]
            st.dataframe(pd.DataFrame(rows), use_container_width=True)
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Fractography ─────────────────────────────────────────────────────────
with tabs[3]:
    st.subheader("Fractography report")
    c1, c2 = st.columns(2)
    with c1:
        surf = st.selectbox("Fracture surface",
                            ["flat", "slanted", "cup-and-cone", "fibrous", "crystalline"])
    with c2:
        feats = st.multiselect("Observed features", [
            "beach marks", "striations", "intergranular", "transgranular",
            "dimples", "ductile", "cleavage", "brittle", "river patterns",
            "chevron marks", "secondary cracks", "corrosion products",
        ])
    if st.button("Generate fractography report"):
        try:
            r = fractography_report(surf, feats)
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
