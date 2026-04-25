"""Material DB, Ashby selection, MDS, unit conversion."""
from __future__ import annotations
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_FRONTEND = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_FRONTEND)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st
import pandas as pd

from core.material_selection_advanced import (
    MATERIAL_DB, select_materials, generate_mds,
)
from core.units import convert

st.title("Material Database & Selection")

tab1, tab2, tab3, tab4 = st.tabs(
    ["Browse DB", "Ashby Selection", "Material Data Sheet", "Unit Conversion"]
)

# ── Browse DB ─────────────────────────────────────────────────────────────
with tab1:
    st.subheader(f"Full alloy database ({len(MATERIAL_DB)} entries)")
    families = sorted({a.family for a in MATERIAL_DB.values()})
    sel_family = st.multiselect("Filter by family", families, default=[])
    search = st.text_input("Search by UNS or name", "")

    rows = []
    for uns, a in MATERIAL_DB.items():
        if sel_family and a.family not in sel_family:
            continue
        if search:
            q = search.lower()
            if q not in uns.lower() and q not in a.name.lower():
                continue
        rows.append({
            "UNS": uns, "Name": a.name, "Family": a.family,
            "Yield_MPa": a.yield_mpa, "Tensile_MPa": a.tensile_mpa,
            "Elong_%": a.elongation_pct, "Density_kg/m3": a.density_kg_m3,
            "E_GPa": a.elastic_modulus_gpa,
            "ThermCond_W/mK": a.thermal_conductivity_w_mk,
            "Tmax_C": a.max_service_temp_c,
            "Corr": a.corrosion_rating, "Cost": a.relative_cost,
            "Weld": a.weldability, "Applications": a.typical_applications,
        })
    df = pd.DataFrame(rows)
    st.caption(f"Showing {len(df)} of {len(MATERIAL_DB)}")
    st.dataframe(df, use_container_width=True, height=500)

# ── Ashby selection ───────────────────────────────────────────────────────
with tab2:
    st.subheader("Multi-criteria material selection")
    c1, c2, c3 = st.columns(3)
    with c1:
        min_yield = st.number_input("Min yield (MPa)", value=200.0, step=10.0)
        max_density = st.number_input("Max density (kg/m³)", value=99999.0)
    with c2:
        max_cost = st.number_input("Max relative cost", value=50.0)
        max_temp = st.number_input("Min max-service-temp (°C)", value=20.0)
    with c3:
        corrosion_min = st.selectbox(
            "Min corrosion rating",
            ["D", "C", "B", "A", "A+", "A++"], index=0,
        )
        sort_by = st.selectbox(
            "Sort by",
            ["specific_strength", "yield_mpa", "cost", "max_temp"],
            index=0,
        )
    limit = st.slider("Limit", 1, 100, 20)
    if st.button("Run selection"):
        r = select_materials(
            min_yield_mpa=min_yield, max_density=max_density,
            max_cost=max_cost, max_temp_c=max_temp,
            corrosion_min=corrosion_min, sort_by=sort_by, limit=limit,
        )
        st.success(f"{r.total_candidates} matches (showing top {len(r.alloys)})")
        out = [{
            "UNS": a.uns, "Name": a.name, "Family": a.family,
            "Yield_MPa": a.yield_mpa, "Tensile_MPa": a.tensile_mpa,
            "Density": a.density_kg_m3, "Tmax_C": a.max_service_temp_c,
            "Corr": a.corrosion_rating, "Cost": a.relative_cost,
            "Weld": a.weldability,
        } for a in r.alloys]
        st.dataframe(pd.DataFrame(out), use_container_width=True)

# ── MDS ───────────────────────────────────────────────────────────────────
with tab3:
    st.subheader("Generate Material Data Sheet")
    uns = st.text_input("UNS number", "S31603")
    if st.button("Generate MDS"):
        try:
            m = generate_mds(uns)
            st.markdown(f"### {m.name}  ({m.uns})")
            st.caption(f"Family: {m.family}")
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Mechanical**")
                st.json(m.mechanical)
                st.markdown("**Physical**")
                st.json(m.physical)
            with c2:
                st.markdown("**Thermal**")
                st.json(m.thermal)
                st.markdown("**Corrosion**")
                st.json(m.corrosion)
                st.markdown("**Fabrication**")
                st.json(m.fabrication)
            st.markdown("**Typical applications**")
            st.write(m.applications)
            if m.standards:
                st.markdown("**Standards**")
                st.write(", ".join(m.standards))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Unit conversion ───────────────────────────────────────────────────────
with tab4:
    st.subheader("Unit conversion")
    c1, c2, c3 = st.columns(3)
    with c1:
        val = st.number_input("Value", value=100.0)
    with c2:
        fu = st.text_input("From", "MPa")
    with c3:
        tu = st.text_input("To", "psi")
    if st.button("Convert"):
        try:
            out = convert(val, fu, tu)
            st.success(f"{val} {fu} = **{out:.6g} {tu}**")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))
    with st.expander("Example unit strings"):
        st.code(
            "MPa, psi, ksi, bar, kPa, Pa\n"
            "mm, in, m, ft\n"
            "C, F, K\n"
            "MPa*sqrt(m), ksi*sqrt(in)\n"
            "N, lbf, kgf\n"
            "kg/m3, lb/ft3"
        )
