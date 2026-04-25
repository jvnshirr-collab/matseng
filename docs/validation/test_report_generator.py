"""
Test / validation script for core.report_generator
===================================================
Run from the project root:

    python docs/validation/test_report_generator.py

Expected outcome: docs/validation/sample_calc_report.pdf is created.
"""
import sys
import os

# Allow running from project root or from the docs/validation directory
_here = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.abspath(os.path.join(_here, "..", ".."))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from core.report_generator import CalcSection, ReportMetadata, generate_report  # noqa: E402

metadata = ReportMetadata(
    project_name="Offshore Production Separator",
    equipment_tag="V-1001",
    document_number="CALC-001",
    revision="B",
    prepared_by="J. Engineer",
    standard="ASME VIII Div 1",
    purpose="Minimum wall thickness per UG-27",
)

sections = [
    CalcSection(
        title="Cylindrical Shell - Minimum Wall Thickness",
        clause_ref="ASME VIII Div 1, UG-27(c)(1)",
        inputs=[
            ("P",  "15.0", "MPa"),
            ("R",  "500",  "mm"),
            ("S",  "138",  "MPa"),
            ("E",  "1.0",  "-"),
            ("CA", "3.0",  "mm"),
        ],
        outputs=[
            ("t_min",   "57.6", "mm"),
            ("t_nom",   "60.0", "mm"),
            ("t_avail", "60.0", "mm"),
        ],
        formulas=[
            "t = P*R / (S*E - 0.6*P)  [UG-27(c)(1)]",
            "t_nom = t_min + CA",
        ],
        notes=[
            "Joint efficiency E=1.0 for full radiography",
            "Corrosion allowance per P&ID-001",
        ],
        pass_fail="PASS",
        safety_factor=1.04,
    ),
    CalcSection(
        title="Hydrostatic Test Pressure",
        clause_ref="ASME VIII Div 1, UG-99(b)",
        inputs=[
            ("P_design",  "15.0", "MPa"),
            ("S_test",    "138",  "MPa"),
            ("S_design",  "138",  "MPa"),
        ],
        outputs=[
            ("P_hydro_min", "22.5", "MPa"),
            ("P_hydro_rec", "24.0", "MPa"),
        ],
        formulas=[
            "P_hydro = 1.3 x P_design x (S_test/S_design)  [UG-99(b)]",
        ],
        notes=[
            "Test to be performed with water at >= ambient temperature",
        ],
        pass_fail=None,
    ),
]

output_file = os.path.join(_here, "sample_calc_report.pdf")
path = generate_report(metadata, sections, output_file)
print(f"Report generated: {path}")

# Basic sanity check: file must exist and be non-trivial
assert os.path.exists(path), "ERROR: PDF file was not created."
size_kb = os.path.getsize(path) / 1024
assert size_kb > 5, f"ERROR: PDF is suspiciously small ({size_kb:.1f} KB)."
print(f"File size: {size_kb:.1f} KB  [OK]")
print("All checks passed.")
