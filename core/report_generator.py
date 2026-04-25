"""
Engineering Calculation Report Generator
=========================================
Produces professional A4 PDF calculation packages using ReportLab.

Usage
-----
    from core.report_generator import ReportMetadata, CalcSection, generate_report

    metadata = ReportMetadata(
        project_name="My Project",
        equipment_tag="V-101",
        document_number="CALC-001",
        standard="ASME VIII Div 1",
        purpose="Minimum wall thickness per UG-27",
    )
    sections = [CalcSection(...)]
    path = generate_report(metadata, sections, "output/calc.pdf")
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.flowables import Flowable

# ---------------------------------------------------------------------------
# Colour palette
# ---------------------------------------------------------------------------
C_HEADER_DARK = colors.HexColor("#003366")   # title block header
C_SECTION_HDR = colors.HexColor("#1a5276")   # section header band
C_PASS_GREEN  = colors.HexColor("#1e8449")
C_FAIL_RED    = colors.HexColor("#922b21")
C_INPUT_GRAY  = colors.HexColor("#7f8c8d")   # input table header
C_OUTPUT_BLUE = colors.HexColor("#1a5276")   # output table header
C_FORMULA_BG  = colors.HexColor("#f2f3f4")   # formula box background
C_NOTE_GRAY   = colors.HexColor("#626567")
C_WHITE       = colors.white
C_BLACK       = colors.black
C_LIGHT_GRAY  = colors.HexColor("#d5d8dc")
C_BORDER      = colors.HexColor("#1a5276")

# A4 dimensions
PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class ReportMetadata:
    """Header / title-block fields for the calculation report."""
    project_name: str
    equipment_tag: str
    document_number: str
    revision: str = "A"
    prepared_by: str = "MatSEng Auto-Calc"
    checked_by: str = ""
    approved_by: str = ""
    date: str = ""            # auto-filled with today if empty
    company: str = "MatSEng Platform v1.0"
    standard: str = ""        # e.g. "ASME VIII Div 1"
    purpose: str = ""         # e.g. "Minimum wall thickness calculation"

    def __post_init__(self) -> None:
        if not self.date:
            self.date = date.today().strftime("%d-%b-%Y").upper()


@dataclass
class CalcSection:
    """One calculation section (e.g. one ASME clause)."""
    title: str                             # e.g. "Cylindrical Shell Thickness"
    clause_ref: str                        # e.g. "ASME VIII Div 1, UG-27(c)(1)"
    inputs: list[tuple[str, str, str]]     # (symbol, value, unit)
    outputs: list[tuple[str, str, str]]    # (symbol, value, unit)
    formulas: list[str]                    # formula strings shown verbatim
    notes: list[str]                       # engineering notes / warnings
    pass_fail: Optional[str] = None        # "PASS", "FAIL", or None
    safety_factor: Optional[float] = None


# ---------------------------------------------------------------------------
# Paragraph style helpers
# ---------------------------------------------------------------------------

def _styles() -> dict:
    base = getSampleStyleSheet()

    def ps(name: str, **kw) -> ParagraphStyle:
        return ParagraphStyle(name, **kw)

    return {
        "company": ps(
            "company",
            fontSize=14, leading=17, textColor=C_WHITE,
            fontName="Helvetica-Bold", alignment=TA_CENTER,
        ),
        "doc_title": ps(
            "doc_title",
            fontSize=11, leading=14, textColor=C_WHITE,
            fontName="Helvetica-Bold", alignment=TA_CENTER,
        ),
        "cell_label": ps(
            "cell_label",
            fontSize=7, leading=9, textColor=C_LIGHT_GRAY,
            fontName="Helvetica-Bold",
        ),
        "cell_value": ps(
            "cell_value",
            fontSize=8, leading=10, textColor=C_WHITE,
            fontName="Helvetica",
        ),
        "toc_heading": ps(
            "toc_heading",
            fontSize=10, leading=13, textColor=C_HEADER_DARK,
            fontName="Helvetica-Bold",
        ),
        "toc_entry": ps(
            "toc_entry",
            fontSize=8.5, leading=12, textColor=C_BLACK,
            fontName="Helvetica",
        ),
        "section_title": ps(
            "section_title",
            fontSize=9, leading=12, textColor=C_WHITE,
            fontName="Helvetica-Bold",
        ),
        "section_clause": ps(
            "section_clause",
            fontSize=7.5, leading=10, textColor=C_LIGHT_GRAY,
            fontName="Helvetica-Oblique",
        ),
        "table_header": ps(
            "table_header",
            fontSize=7.5, leading=10, textColor=C_WHITE,
            fontName="Helvetica-Bold", alignment=TA_CENTER,
        ),
        "table_sym": ps(
            "table_sym",
            fontSize=8, leading=10, textColor=C_BLACK,
            fontName="Helvetica-Bold",
        ),
        "table_val": ps(
            "table_val",
            fontSize=8, leading=10, textColor=C_BLACK,
            fontName="Helvetica",
        ),
        "formula": ps(
            "formula",
            fontSize=8.5, leading=12, textColor=C_BLACK,
            fontName="Courier", leftIndent=4,
        ),
        "pass_text": ps(
            "pass_text",
            fontSize=18, leading=22, textColor=C_WHITE,
            fontName="Helvetica-Bold", alignment=TA_CENTER,
        ),
        "sf_text": ps(
            "sf_text",
            fontSize=8.5, leading=12, textColor=C_NOTE_GRAY,
            fontName="Helvetica-Oblique", alignment=TA_RIGHT,
        ),
        "note": ps(
            "note",
            fontSize=7.5, leading=10, textColor=C_NOTE_GRAY,
            fontName="Helvetica-Oblique",
        ),
        "attest": ps(
            "attest",
            fontSize=8.5, leading=12, textColor=C_BLACK,
            fontName="Helvetica-Oblique", alignment=TA_CENTER,
        ),
        "sig_label": ps(
            "sig_label",
            fontSize=7.5, leading=10, textColor=C_NOTE_GRAY,
            fontName="Helvetica-Bold", alignment=TA_CENTER,
        ),
        "footer": ps(
            "footer",
            fontSize=6.5, leading=8, textColor=C_NOTE_GRAY,
            fontName="Helvetica", alignment=TA_CENTER,
        ),
    }


# ---------------------------------------------------------------------------
# Custom flowable: coloured badge (PASS / FAIL)
# ---------------------------------------------------------------------------

class _Badge(Flowable):
    """Renders a coloured rectangle with centred bold text."""

    def __init__(self, text: str, bg_color: colors.Color, width: float, height: float = 16 * mm):
        super().__init__()
        self.text = text
        self.bg_color = bg_color
        self.width = width
        self.height = height

    def wrap(self, avail_w, avail_h):  # noqa: D401
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.setFillColor(self.bg_color)
        c.roundRect(0, 0, self.width, self.height, 3 * mm, fill=1, stroke=0)
        c.setFillColor(C_WHITE)
        c.setFont("Helvetica-Bold", 18)
        c.drawCentredString(self.width / 2, self.height / 2 - 6, self.text)


# ---------------------------------------------------------------------------
# Page template with header band + footer
# ---------------------------------------------------------------------------

class _DocWithFooter(BaseDocTemplate):
    """BaseDocTemplate subclass that stores metadata for the footer callback."""

    def __init__(self, filename: str, metadata: ReportMetadata, **kw):
        super().__init__(filename, **kw)
        self._meta = metadata
        self._page_count = 0   # filled in after build via canv._pageCount

    # reportlab calls this after all pages are laid out
    def afterFlowable(self, flowable):  # noqa: N802
        pass


def _make_page_template(doc: _DocWithFooter, meta: ReportMetadata) -> PageTemplate:
    """Return a PageTemplate that draws the footer on every page."""

    footer_style = ParagraphStyle(
        "footer_inner",
        fontSize=6.5, leading=8, textColor=C_NOTE_GRAY,
        fontName="Helvetica", alignment=TA_CENTER,
    )

    def on_page(canvas, document):
        canvas.saveState()
        # Footer band
        footer_text = (
            f"MatSEng Platform v1.0  |  Doc: {meta.document_number}  Rev {meta.revision}"
            f"  |  Page {canvas.getPageNumber()} of <seq id='pages'/>"
            f"  |  CONFIDENTIAL"
        )
        # Simpler approach – just draw the text directly (no seq for total pages on first pass)
        page_num = canvas.getPageNumber()
        ft = (
            f"MatSEng Platform v1.0  |  Doc: {meta.document_number}  Rev {meta.revision}"
            f"  |  Page {page_num}  |  CONFIDENTIAL"
        )
        canvas.setFont("Helvetica", 6.5)
        canvas.setFillColor(C_NOTE_GRAY)
        canvas.drawCentredString(
            PAGE_W / 2,
            10 * mm,
            ft,
        )
        # thin rule above footer
        canvas.setStrokeColor(C_LIGHT_GRAY)
        canvas.setLineWidth(0.3)
        canvas.line(MARGIN, 13 * mm, PAGE_W - MARGIN, 13 * mm)
        canvas.restoreState()

    frame = Frame(
        MARGIN, 18 * mm,
        CONTENT_W, PAGE_H - MARGIN - 18 * mm,
        id="body",
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
    )
    return PageTemplate(id="main", frames=[frame], onPage=on_page)


# ---------------------------------------------------------------------------
# Title block (Page 1 header)
# ---------------------------------------------------------------------------

def _build_title_block(meta: ReportMetadata, st: dict) -> list:
    """Return a list of flowables forming the engineering title block."""
    story = []

    # ---- Company / doc-type header band ----
    header_data = [
        [
            Paragraph(meta.company, st["company"]),
            Paragraph("ENGINEERING CALCULATION", st["doc_title"]),
        ]
    ]
    header_tbl = Table(header_data, colWidths=[CONTENT_W * 0.55, CONTENT_W * 0.45])
    header_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_HEADER_DARK),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (0, -1), 8),
        ("RIGHTPADDING", (-1, 0), (-1, -1), 8),
        ("BOX", (0, 0), (-1, -1), 1.5, C_BORDER),
    ]))
    story.append(header_tbl)

    # ---- Info grid ----
    def lbl(txt: str) -> Paragraph:
        return Paragraph(txt, st["cell_label"])

    def val(txt: str) -> Paragraph:
        return Paragraph(txt, st["cell_value"])

    rows = [
        [lbl("PROJECT:"),  val(meta.project_name),  lbl("DOCUMENT NO:"), val(meta.document_number)],
        [lbl("EQUIPMENT:"), val(meta.equipment_tag), lbl("REVISION:"),    val(meta.revision)],
        [lbl("STANDARD:"), val(meta.standard),       lbl("DATE:"),        val(meta.date)],
        [lbl("PURPOSE:"),  val(meta.purpose),         lbl(""),             val("")],
        [
            lbl("PREPARED BY:"), val(meta.prepared_by),
            lbl("CHECKED BY:"),  val(meta.checked_by),
        ],
        [
            lbl("APPROVED BY:"), val(meta.approved_by),
            lbl(""),             val(""),
        ],
    ]

    col_w = CONTENT_W / 4
    info_tbl = Table(rows, colWidths=[col_w * 0.55, col_w * 1.45, col_w * 0.55, col_w * 1.45])
    info_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_HEADER_DARK),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW",  (0, 0), (-1, -2), 0.3, C_SECTION_HDR),
        ("LINEAFTER",  (1, 0), (1, -1), 0.5, C_SECTION_HDR),
        ("BOX",        (0, 0), (-1, -1), 1.5, C_BORDER),
    ]))
    story.append(info_tbl)
    story.append(Spacer(1, 6 * mm))
    return story


# ---------------------------------------------------------------------------
# Table of Contents
# ---------------------------------------------------------------------------

def _build_toc(sections: list[CalcSection], st: dict) -> list:
    story = []
    story.append(Paragraph("TABLE OF CONTENTS", st["toc_heading"]))
    story.append(HRFlowable(width=CONTENT_W, thickness=1, color=C_HEADER_DARK, spaceAfter=3))

    toc_data = [[
        Paragraph("No.", st["table_header"]),
        Paragraph("Section Title", st["table_header"]),
        Paragraph("Clause Reference", st["table_header"]),
        Paragraph("Result", st["table_header"]),
    ]]
    for i, sec in enumerate(sections, 1):
        result_str = sec.pass_fail if sec.pass_fail else "-"
        toc_data.append([
            Paragraph(str(i), st["table_val"]),
            Paragraph(sec.title, st["table_val"]),
            Paragraph(sec.clause_ref, st["table_val"]),
            Paragraph(result_str, st["table_val"]),
        ])

    col_w = CONTENT_W
    toc_tbl = Table(
        toc_data,
        colWidths=[col_w * 0.06, col_w * 0.50, col_w * 0.30, col_w * 0.14],
    )
    header_style = [
        ("BACKGROUND", (0, 0), (-1, 0), C_SECTION_HDR),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#eaf0fb"), C_WHITE]),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("LEADING",  (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOX", (0, 0), (-1, -1), 0.75, C_SECTION_HDR),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, C_LIGHT_GRAY),
    ]
    toc_tbl.setStyle(TableStyle(header_style))
    story.append(toc_tbl)
    story.append(Spacer(1, 8 * mm))
    return story


# ---------------------------------------------------------------------------
# Individual CalcSection renderer
# ---------------------------------------------------------------------------

def _two_col_param_table(
    params: list[tuple[str, str, str]],
    header_label: str,
    header_color: colors.Color,
    st: dict,
) -> Table:
    """Render a parameter list (symbol, value, unit) in a two-column layout."""
    # Pair up the parameters side by side
    rows = [[
        Paragraph(header_label, st["table_header"]),
        Paragraph("", st["table_header"]),
        Paragraph("", st["table_header"]),
        Paragraph("", st["table_header"]),
        Paragraph("", st["table_header"]),
        Paragraph("", st["table_header"]),
    ]]
    sub_header = [
        Paragraph("Symbol", st["table_header"]),
        Paragraph("Value", st["table_header"]),
        Paragraph("Unit", st["table_header"]),
        Paragraph("Symbol", st["table_header"]),
        Paragraph("Value", st["table_header"]),
        Paragraph("Unit", st["table_header"]),
    ]
    rows.append(sub_header)

    # Fill rows in pairs
    it = iter(params)
    for left in it:
        right = next(it, ("", "", ""))
        rows.append([
            Paragraph(left[0], st["table_sym"]),
            Paragraph(left[1], st["table_val"]),
            Paragraph(left[2], st["table_val"]),
            Paragraph(right[0], st["table_sym"]),
            Paragraph(right[1], st["table_val"]),
            Paragraph(right[2], st["table_val"]),
        ])

    c = CONTENT_W / 6
    tbl = Table(rows, colWidths=[c * 0.9, c * 1.2, c * 0.9, c * 0.9, c * 1.2, c * 0.9])
    tbl.setStyle(TableStyle([
        # Big header row (row 0) spans all 6 cols
        ("SPAN",       (0, 0), (-1, 0)),
        ("BACKGROUND", (0, 0), (-1, 0), header_color),
        ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#aab7b8")),
        ("ROWBACKGROUNDS", (0, 2), (-1, -1), [colors.HexColor("#f2f4f4"), C_WHITE]),
        ("FONTNAME",   (0, 0), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE",   (0, 0), (-1, -1), 7.5),
        ("LEADING",    (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LEFTPADDING",  (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN",      (1, 0), (1, -1), "RIGHT"),
        ("ALIGN",      (4, 0), (4, -1), "RIGHT"),
        ("BOX",        (0, 0), (-1, -1), 0.75, header_color),
        ("INNERGRID",  (0, 0), (-1, -1), 0.3, C_LIGHT_GRAY),
        # Vertical divider between the two halves
        ("LINEAFTER",  (2, 1), (2, -1), 0.75, header_color),
    ]))
    return tbl


def _render_section(sec: CalcSection, st: dict) -> list:
    """Convert a CalcSection into a list of ReportLab flowables."""
    story = []

    # ---- Section header band ----
    hdr_data = [[
        Paragraph(sec.title, st["section_title"]),
        Paragraph(sec.clause_ref, st["section_clause"]),
    ]]
    hdr_tbl = Table(hdr_data, colWidths=[CONTENT_W * 0.60, CONTENT_W * 0.40])
    hdr_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), C_SECTION_HDR),
        ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (0, -1), 8),
        ("RIGHTPADDING", (-1, 0), (-1, -1), 8),
        ("BOX", (0, 0), (-1, -1), 1, C_BORDER),
    ]))
    story.append(hdr_tbl)
    story.append(Spacer(1, 2 * mm))

    # ---- Inputs table ----
    if sec.inputs:
        story.append(_two_col_param_table(sec.inputs, "INPUTS", C_INPUT_GRAY, st))
        story.append(Spacer(1, 2 * mm))

    # ---- Formulas box ----
    if sec.formulas:
        formula_rows = [[Paragraph("FORMULAS / EQUATIONS", st["table_header"])]]
        for f in sec.formulas:
            formula_rows.append([Paragraph(f, st["formula"])])
        f_tbl = Table(formula_rows, colWidths=[CONTENT_W])
        f_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), C_INPUT_GRAY),
            ("BACKGROUND", (0, 1), (-1, -1), C_FORMULA_BG),
            ("FONTNAME",   (0, 0), (0, 0), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, -1), 8.5),
            ("LEADING",    (0, 0), (-1, -1), 12),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
            ("BOX",        (0, 0), (-1, -1), 0.75, C_INPUT_GRAY),
            ("LINEBELOW",  (0, 0), (-1, 0), 0.5, C_INPUT_GRAY),
        ]))
        story.append(f_tbl)
        story.append(Spacer(1, 2 * mm))

    # ---- Outputs / Design Result table ----
    if sec.outputs:
        story.append(_two_col_param_table(sec.outputs, "DESIGN RESULT", C_OUTPUT_BLUE, st))
        story.append(Spacer(1, 2 * mm))

    # ---- PASS / FAIL badge ----
    if sec.pass_fail:
        badge_color = C_PASS_GREEN if sec.pass_fail.upper() == "PASS" else C_FAIL_RED
        story.append(_Badge(sec.pass_fail.upper(), badge_color, CONTENT_W))
        story.append(Spacer(1, 1 * mm))

    # ---- Safety factor ----
    if sec.safety_factor is not None:
        story.append(
            Paragraph(f"Safety Factor: {sec.safety_factor:.2f}", st["sf_text"])
        )
        story.append(Spacer(1, 1 * mm))

    # ---- Notes ----
    if sec.notes:
        note_rows = [[Paragraph("NOTES", st["table_header"])]]
        for i, note in enumerate(sec.notes, 1):
            note_rows.append([Paragraph(f"{i}. {note}", st["note"])])
        n_tbl = Table(note_rows, colWidths=[CONTENT_W])
        n_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#aab7b8")),
            ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#fbfcfc")),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, -1), 7.5),
            ("LEADING",    (0, 0), (-1, -1), 10),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
            ("BOX",        (0, 0), (-1, -1), 0.5, C_LIGHT_GRAY),
        ]))
        story.append(n_tbl)

    story.append(Spacer(1, 7 * mm))
    return story


# ---------------------------------------------------------------------------
# Attestation / last page
# ---------------------------------------------------------------------------

def _build_attestation(meta: ReportMetadata, st: dict) -> list:
    story = []
    story.append(HRFlowable(width=CONTENT_W, thickness=1, color=C_HEADER_DARK, spaceAfter=4))
    story.append(Paragraph("CALCULATION ATTESTATION", st["toc_heading"]))
    story.append(Spacer(1, 4 * mm))

    standard_line = meta.standard or "the applicable engineering standard"
    story.append(
        Paragraph(
            f"This calculation has been performed in accordance with <b>{standard_line}</b>.",
            st["attest"],
        )
    )
    story.append(Spacer(1, 2 * mm))
    story.append(
        Paragraph(
            "Results are valid for the input parameters stated herein. "
            "Any change to the input parameters requires recalculation.",
            st["attest"],
        )
    )
    story.append(Spacer(1, 8 * mm))

    # Signature blocks
    sig_names = [
        ("PREPARED BY", meta.prepared_by),
        ("CHECKED BY",  meta.checked_by or "_______________"),
        ("APPROVED BY", meta.approved_by or "_______________"),
    ]
    sig_data = [[], []]
    for label, name in sig_names:
        sig_data[0].append(Paragraph(f"<u>{'':_<30}</u>", st["attest"]))
        sig_data[1].append(Paragraph(f"{label}: {name}", st["sig_label"]))

    sig_tbl = Table(sig_data, colWidths=[CONTENT_W / 3] * 3)
    sig_tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(sig_tbl)
    story.append(Spacer(1, 8 * mm))
    story.append(HRFlowable(width=CONTENT_W, thickness=0.5, color=C_LIGHT_GRAY))
    story.append(Spacer(1, 2 * mm))
    story.append(
        Paragraph(
            f"MatSEng Platform v1.0  |  Automatically generated engineering calculation  |  {meta.date}",
            st["attest"],
        )
    )
    return story


# ---------------------------------------------------------------------------
# Main public API
# ---------------------------------------------------------------------------

def generate_report(
    metadata: ReportMetadata,
    sections: list[CalcSection],
    output_path: str,
    include_watermark: bool = False,
) -> str:
    """
    Generate a PDF engineering calculation report.

    Parameters
    ----------
    metadata    : Report header / title-block data.
    sections    : List of CalcSection objects (one per ASME clause / calc block).
    output_path : Destination file path (created or overwritten).
    include_watermark : If True, stamp "PRELIMINARY" diagonally on each page.

    Returns
    -------
    str : The resolved absolute path of the generated PDF.
    """
    output_path = os.path.abspath(output_path)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    st = _styles()

    doc = _DocWithFooter(
        output_path,
        metadata=metadata,
        pagesize=A4,
        topMargin=MARGIN,
        bottomMargin=20 * mm,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        title=f"{metadata.document_number} Rev {metadata.revision}",
        author=metadata.prepared_by,
        subject=metadata.purpose,
        creator="MatSEng Platform v1.0",
    )

    page_tmpl = _make_page_template(doc, metadata)
    doc.addPageTemplates([page_tmpl])

    story: list = []

    # --- Page 1: Title block + TOC ---
    story.extend(_build_title_block(metadata, st))
    story.extend(_build_toc(sections, st))

    # --- One section per CalcSection ---
    for sec in sections:
        story.extend(_render_section(sec, st))

    # --- Attestation ---
    story.extend(_build_attestation(metadata, st))

    # Build with optional watermark
    if include_watermark:
        def _add_watermark(canvas, document):
            canvas.saveState()
            canvas.setFont("Helvetica-Bold", 60)
            canvas.setFillColorRGB(0.85, 0.85, 0.85, alpha=0.3)
            canvas.translate(PAGE_W / 2, PAGE_H / 2)
            canvas.rotate(45)
            canvas.drawCentredString(0, 0, "PRELIMINARY")
            canvas.restoreState()

        page_tmpl.onPage = lambda c, d, _f=page_tmpl.onPage, _w=_add_watermark: (
            _f(c, d), _w(c, d)
        )

    doc.build(story)
    return output_path


# ---------------------------------------------------------------------------
# Convenience wrapper for pressure-vessel result dicts
# ---------------------------------------------------------------------------

def report_from_pv_result(
    result_dict: dict,
    metadata: ReportMetadata,
    output_path: str,
) -> str:
    """
    Auto-generate a calculation report from a pressure vessel result dictionary.

    The result_dict is expected to contain keys produced by the ASME VIII
    calculation functions (e.g. cylindrical_shell, hydrostatic_test) or any
    dict with keys like 'thickness_mm', 'allowable_pressure_mpa', etc.

    Recognised keys
    ---------------
    From cylindrical_shell / ShellResult:
        required_thickness_mm, mawp_mpa, nominal_thickness_mm,
        inside_radius_mm, allowable_stress_mpa, joint_efficiency

    From hydrostatic_test / HydroTestResult:
        test_pressure_mpa, test_pressure_psi, design_pressure_mpa, factor

    Generic fallback: any remaining keys are shown as outputs.
    """
    def _fmt(v) -> str:
        if isinstance(v, float):
            return f"{v:.4g}"
        return str(v) if v is not None else "-"

    # Map of well-known keys -> (display_symbol, unit)
    known_map = {
        "required_thickness_mm":  ("t_req",   "mm"),
        "nominal_thickness_mm":   ("t_nom",   "mm"),
        "mawp_mpa":               ("MAWP",    "MPa"),
        "inside_radius_mm":       ("R",       "mm"),
        "allowable_stress_mpa":   ("S",       "MPa"),
        "joint_efficiency":       ("E",       "-"),
        "test_pressure_mpa":      ("P_test",  "MPa"),
        "test_pressure_psi":      ("P_test",  "psi"),
        "design_pressure_mpa":    ("P_des",   "MPa"),
        "factor":                 ("factor",  "-"),
        "thickness_mm":           ("t",       "mm"),
        "allowable_pressure_mpa": ("P_allow", "MPa"),
    }

    outputs: list[tuple[str, str, str]] = []
    for key, val in result_dict.items():
        if val is None:
            continue
        sym, unit = known_map.get(key, (key, ""))
        outputs.append((sym, _fmt(val), unit))

    # Try to detect pass/fail
    pass_fail: Optional[str] = None
    sf: Optional[float] = None
    if "adequate" in result_dict:
        pass_fail = "PASS" if result_dict["adequate"] else "FAIL"
    if "mawp_mpa" in result_dict and "design_pressure_mpa" in result_dict:
        mawp = result_dict["mawp_mpa"]
        pd   = result_dict["design_pressure_mpa"]
        if mawp and pd:
            sf = mawp / pd
            pass_fail = "PASS" if sf >= 1.0 else "FAIL"

    section = CalcSection(
        title="Pressure Vessel Design Summary",
        clause_ref=metadata.standard or "ASME VIII Div 1",
        inputs=[],
        outputs=outputs,
        formulas=[],
        notes=["Results auto-generated from calculation engine output."],
        pass_fail=pass_fail,
        safety_factor=sf,
    )

    return generate_report(metadata, [section], output_path)
