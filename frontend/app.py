"""
MatSEng — Streamlit Frontend
Landing page. Streamlit auto-discovers `pages/` subfolder and builds the sidebar.
Run:
    cd matseng
    streamlit run frontend/app.py
"""
from __future__ import annotations
import os
import sys

# Make `core`, `standards`, etc. importable regardless of cwd.
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)          # matseng/
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st

st.set_page_config(
    page_title="MatSEng — Materials Engineering Platform",
    page_icon=None,
    layout="wide",
)

st.title("MatSEng — Materials Engineering Platform")
st.markdown(
    "Pick a module from the sidebar. Every core function of the platform is "
    "exposed as a form here."
)

# Live counts pulled from the datasets
try:
    from core.fatigue import SN_CURVES
    from core.creep import LM_CURVES
    from core.ttt_cct import TTT_DATA, CCT_DATA, DBTT_DATABASE
    from core.phase_diagrams import BINARY_SYSTEMS, TERNARY_SYSTEMS
    from core.rag_standards import STANDARDS_KB
    from core.material_selection_advanced import MATERIAL_DB

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Alloys", len(MATERIAL_DB))
    col2.metric("S-N curves", len(SN_CURVES))
    col3.metric("Creep curves", len(LM_CURVES))
    col4.metric("Standards chunks", len(STANDARDS_KB))

    col5, col6, col7, col8 = st.columns(4)
    col5.metric("Phase systems", len(BINARY_SYSTEMS))
    col6.metric("Ternary systems", len(TERNARY_SYSTEMS))
    col7.metric("TTT / CCT", f"{len(TTT_DATA)} / {len(CCT_DATA)}")
    col8.metric("DBTT data", len(DBTT_DATABASE))
except Exception as exc:  # noqa: BLE001
    st.error(f"Could not load datasets: {exc}")

st.divider()

st.subheader("Modules available")
st.markdown(
    """
- **Material DB & Selection** — 587-alloy DB, Ashby selection, MDS, unit conversion
- **Pressure Vessels (ASME VIII)** — shells, heads, nozzles, PWHT, UCS-66, UW-11
- **Flange Design (App 2)** — full stresses, bolt torque, gasket lookup
- **Piping & Vessel Supports** — B31.3, Zick saddle, ASCE 7 wind / seismic
- **Heat Exchangers** — TEMA sizing, fouling, tube expansion
- **Fracture & FFS** — FAD, Paris crack growth, API 579 LTA/pitting/creep
- **Fatigue** — 116 S-N curves, Miner, Goodman/Gerber/Soderberg
- **Creep** — 45 Larson-Miller, Monkman-Grant, Robinson, API 530
- **Phase Diagrams & TTT/CCT/DBTT** — 49 systems + Schaeffler
- **Corrosion & Process Damage** — Nelson, McConomy, naphthenic, CUI, erosion, inhibitor
- **Sour Service (NACE MR0175)** — CS + CRA qualification
- **Welding** — CE, preheat, HAZ HV, PWHT, filler
- **Standards RAG** — semantic search + Q&A across 403 clauses
- **Inspection & RBI** — remaining life, corrosion trend, NDE selection, POD
- **Failure Analysis** — mode ID, FMEA generator
"""
)

st.info("Use the sidebar to navigate. Every tool accepts inputs and shows results inline.")
