"""MTC parsing & standards compliance check."""
from __future__ import annotations
import os
import sys
import json
from dataclasses import asdict

_HERE = os.path.dirname(os.path.abspath(__file__))
_FRONTEND = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_FRONTEND)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st

from core.mtc import MTCParser, MTCComplianceRunner, MTCRecord
from standards.index import STANDARDS_LIBRARY
import standards.phase2  # noqa: F401  ensure phase 2 standards loaded

st.title("MTC Compliance (Mill Test Certificate)")

tabs = st.tabs(["Manual entry", "JSON paste", "Standards library"])

# ── Manual entry ─────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Enter MTC fields")
    c1, c2, c3 = st.columns(3)
    with c1:
        mat = st.text_input("Material name", "A516-70")
        heat = st.text_input("Heat number", "H123456")
    with c2:
        std_key = st.selectbox("Standard key", sorted(STANDARDS_LIBRARY.keys()))
        thk = st.number_input("Thickness (mm)", value=25.0)
    with c3:
        ys = st.number_input("Yield (MPa)", value=290.0)
        uts = st.number_input("UTS (MPa)", value=510.0)

    c4, c5, c6 = st.columns(3)
    with c4:
        elong = st.number_input("Elongation (%)", value=22.0)
    with c5:
        hv = st.number_input("Hardness (HV)", value=180.0)
    with c6:
        charpy = st.number_input("Charpy (J)", value=40.0)

    st.markdown("**Composition (wt%)** — leave 0 to skip an element")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        C = st.number_input("C", value=0.18, key="mtc_C")
        Mn = st.number_input("Mn", value=1.20, key="mtc_Mn")
    with c2:
        Si = st.number_input("Si", value=0.30, key="mtc_Si")
        P = st.number_input("P", value=0.020, key="mtc_P")
    with c3:
        S = st.number_input("S", value=0.010, key="mtc_S")
        Cr = st.number_input("Cr", value=0.10, key="mtc_Cr")
    with c4:
        Ni = st.number_input("Ni", value=0.10, key="mtc_Ni")
        Mo = st.number_input("Mo", value=0.05, key="mtc_Mo")

    if st.button("Run compliance check"):
        try:
            comp = {k: v for k, v in {
                "C": C, "Mn": Mn, "Si": Si, "P": P, "S": S,
                "Cr": Cr, "Ni": Ni, "Mo": Mo,
            }.items() if v > 0}
            rec = MTCRecord(
                material_name=mat, heat_number=heat, standard_key=std_key,
                yield_mpa=ys, tensile_mpa=uts, elongation_pct=elong,
                hardness_hv=hv, charpy_j=charpy,
                composition=comp, thickness_mm=thk,
            )
            runner = MTCComplianceRunner(STANDARDS_LIBRARY)
            r = runner.check(rec)
            if r.passed:
                st.success(f"PASSED — heat {r.heat_number} meets {r.standard_key}")
            else:
                st.error(f"FAILED — heat {r.heat_number} vs {r.standard_key}")
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── JSON paste ───────────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Paste MTC JSON")
    sample = json.dumps({
        "material_name": "A516-70",
        "heat_number": "H123456",
        "standard_key": "ASTM_A516_GR70",
        "yield_mpa": 290,
        "tensile_mpa": 510,
        "elongation_pct": 22,
        "hardness_hv": 180,
        "charpy_j": 40,
        "thickness_mm": 25,
        "composition": {"C": 0.18, "Mn": 1.2, "Si": 0.3},
    }, indent=2)
    raw = st.text_area("MTC JSON", sample, height=300)
    if st.button("Parse + check"):
        try:
            data = json.loads(raw)
            rec = MTCParser().parse_dict(data)
            r = MTCComplianceRunner(STANDARDS_LIBRARY).check(rec)
            if r.passed:
                st.success("PASSED")
            else:
                st.error("FAILED")
            st.json(asdict(r))
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Standards library ────────────────────────────────────────────────────
with tabs[2]:
    import pandas as pd
    st.subheader(f"Standards library ({len(STANDARDS_LIBRARY)})")
    rows = []
    for k, sr in STANDARDS_LIBRARY.items():
        d = {"Key": k}
        for f in ("min_yield_mpa", "min_tensile_mpa", "max_tensile_mpa",
                  "min_elongation_pct", "max_hardness_hv"):
            d[f] = getattr(sr, f, None)
        rows.append(d)
    st.dataframe(pd.DataFrame(rows), use_container_width=True, height=500)
