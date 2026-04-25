"""Engineering report PDF generation + unit/hardness conversions."""
from __future__ import annotations
import os
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_FRONTEND = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_FRONTEND)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st

from core.units import convert, hv_to_hrc, hrc_to_hv, hb_to_hrc

st.title("Reports & Units")

tabs = st.tabs([
    "Generate calc PDF (PV)", "Unit conversion",
    "Hardness conversion (HV/HRC/HB)",
])

# ── PDF report ───────────────────────────────────────────────────────────
with tabs[0]:
    st.subheader("Generate engineering calculation PDF")
    st.caption("Auto-generates an A4 PDF report from a UG-27 cylindrical shell.")
    c1, c2 = st.columns(2)
    with c1:
        proj = st.text_input("Project name", "Demo Project")
        tag = st.text_input("Equipment tag", "V-101")
        docno = st.text_input("Document no", "CALC-V101-001")
        rev = st.text_input("Revision", "A")
    with c2:
        prep = st.text_input("Prepared by", "Engineer")
        chk = st.text_input("Checked by", "")
        appr = st.text_input("Approved by", "")
        std = st.text_input("Standard", "ASME VIII Div 1")

    c1, c2, c3 = st.columns(3)
    with c1:
        P = st.number_input("Design pressure (MPa)", value=2.0, key="rep_P")
    with c2:
        R = st.number_input("Inside radius (mm)", value=500.0, key="rep_R")
    with c3:
        S = st.number_input("Allowable stress (MPa)", value=138.0, key="rep_S")
    E = st.number_input("Joint efficiency E", value=1.0,
                       min_value=0.1, max_value=1.0, key="rep_E")

    if st.button("Generate PDF"):
        try:
            from core.asme_viii import cylindrical_shell
            from core.report_generator import (
                ReportMetadata, report_from_pv_result,
            )
            res = cylindrical_shell(P, R, S, E)
            meta = ReportMetadata(
                project_name=proj, equipment_tag=tag,
                document_number=docno, revision=rev,
                prepared_by=prep, checked_by=chk, approved_by=appr,
                standard=std,
                purpose="UG-27 Cylindrical shell minimum thickness",
            )
            tmp = tempfile.NamedTemporaryFile(
                delete=False, suffix=".pdf", prefix="calc_")
            path = tmp.name
            tmp.close()
            from dataclasses import asdict
            d = asdict(res) if hasattr(res, "__dataclass_fields__") else dict(res)
            report_from_pv_result(d, meta, path)
            with open(path, "rb") as f:
                st.download_button(
                    "Download PDF", f.read(),
                    file_name=f"{docno}_Rev{rev}.pdf",
                    mime="application/pdf",
                )
            st.success(f"PDF generated at {path}")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Unit conversion ──────────────────────────────────────────────────────
with tabs[1]:
    st.subheader("Unit conversion")
    units_supported = [
        "MPa", "ksi", "psi", "bar", "kPa", "Pa",
        "C", "F", "K",
        "mm", "in", "m", "ft",
        "kg/m3", "lb/in3", "g/cm3",
        "J", "ft-lb", "in-lb",
        "MPa.m0.5", "ksi.in0.5",
    ]
    c1, c2, c3 = st.columns(3)
    with c1:
        v = st.number_input("Value", value=100.0)
    with c2:
        fu = st.selectbox("From", units_supported, index=0)
    with c3:
        tu = st.selectbox("To", units_supported, index=1)
    if st.button("Convert"):
        try:
            out = convert(v, fu, tu)
            st.metric(f"{v} {fu} → {tu}", f"{out:.6g}")
        except Exception as exc:  # noqa: BLE001
            st.error(str(exc))

# ── Hardness ─────────────────────────────────────────────────────────────
with tabs[2]:
    st.subheader("Hardness conversion (ASTM E140)")
    c1, c2, c3 = st.columns(3)
    with c1:
        hv = st.number_input("HV → HRC", value=300.0)
        if st.button("HV → HRC"):
            try:
                st.metric("HRC", f"{hv_to_hrc(hv):.1f}")
            except Exception as exc:  # noqa: BLE001
                st.error(str(exc))
    with c2:
        hrc = st.number_input("HRC → HV", value=30.0)
        if st.button("HRC → HV"):
            try:
                st.metric("HV", f"{hrc_to_hv(hrc):.0f}")
            except Exception as exc:  # noqa: BLE001
                st.error(str(exc))
    with c3:
        hb = st.number_input("HB → HRC", value=300.0)
        if st.button("HB → HRC"):
            try:
                st.metric("HRC", f"{hb_to_hrc(hb):.1f}")
            except Exception as exc:  # noqa: BLE001
                st.error(str(exc))
