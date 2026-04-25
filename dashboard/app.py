"""
MatSEng Interactive Dashboard — Plotly Dash application.

Tabs:
  1. S-N Fatigue Curves
  2. FAD (Failure Assessment Diagram)
  3. Nelson Curves (API 941 Hydrogen Attack)
  4. Phase Diagrams (Fe-C, Fe-Cr, Al-Cu, Al-Si, Ni-Cr, Al-Mg)
  5. TTT/DBTT Data

Run:
    python dashboard/app.py          (from matseng/)
    or
    python app.py                    (from matseng/dashboard/)
"""

from __future__ import annotations

import sys
import os
import math

import numpy as np

# ---------------------------------------------------------------------------
# Ensure matseng package root is importable regardless of CWD
# ---------------------------------------------------------------------------
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)          # matseng/
_PARENT = os.path.dirname(_ROOT)        # super cool materials eng app/

for _p in [_ROOT, _PARENT]:
    if _p not in sys.path:
        sys.path.insert(0, _p)

# ---------------------------------------------------------------------------
# Optional imports from matseng core — dashboard still works if they fail
# ---------------------------------------------------------------------------
SN_CURVES = {}
try:
    from core.fatigue import SN_CURVES
except Exception as _e:
    print(f"[dashboard] WARNING: could not import SN_CURVES from core.fatigue: {_e}")

_fad_level1_kr = None
_fad_level2_kr = None
try:
    from core.fitness_for_service import fad_level1_kr as _fad_level1_kr
    from core.fitness_for_service import fad_level2_kr as _fad_level2_kr
except Exception as _e:
    print(f"[dashboard] WARNING: could not import FAD functions: {_e}")

TTT_DATA = {}
DBTT_DATABASE = []
try:
    from core.ttt_cct import TTT_DATA, DBTT_DATABASE
except Exception as _e:
    print(f"[dashboard] WARNING: could not import TTT/DBTT data: {_e}")

# ---------------------------------------------------------------------------
# Dash imports
# ---------------------------------------------------------------------------
import dash
from dash import dcc, html, Input, Output, State, callback, dash_table
import plotly.graph_objects as go
from plotly.subplots import make_subplots

try:
    import dash_bootstrap_components as dbc
    _DBC = True
except ImportError:
    _DBC = False
    print("[dashboard] dash_bootstrap_components not found — using plain layout")

# ---------------------------------------------------------------------------
# Fallback FAD functions if core import failed
# ---------------------------------------------------------------------------
def _fallback_fad_level1(Lr: float) -> float:
    if Lr > 1.0:
        return 0.0
    return (1 - 0.14 * Lr ** 2) * (0.3 + 0.7 * math.exp(-0.65 * Lr ** 6))


def _fallback_fad_level2(Lr: float, yield_mpa: float, tensile_mpa: float) -> float:
    sigma_ref = (yield_mpa + tensile_mpa) / 2.0
    Lr_max = sigma_ref / yield_mpa
    if Lr >= Lr_max:
        return 0.0
    kr1 = _fallback_fad_level1(Lr)
    plastic_correction = 1.0 / math.sqrt(1.0 + 0.5 * Lr ** 2)
    return kr1 * plastic_correction


def fad_l1(Lr: float) -> float:
    if _fad_level1_kr is not None:
        return _fad_level1_kr(Lr)
    return _fallback_fad_level1(Lr)


def fad_l2(Lr: float, yield_mpa: float = 350.0, tensile_mpa: float = 500.0) -> float:
    if _fad_level2_kr is not None:
        return _fad_level2_kr(Lr, yield_mpa, tensile_mpa)
    return _fallback_fad_level2(Lr, yield_mpa, tensile_mpa)


# ---------------------------------------------------------------------------
# Nelson curve data (API 941, Fig 1 — approximate breakpoints)
# ---------------------------------------------------------------------------
NELSON_CURVES = {
    "Carbon Steel": [
        (200, 0.35), (260, 0.69), (316, 1.38), (343, 2.07),
        (371, 2.76), (400, 2.41), (427, 1.72), (454, 1.03), (482, 0.35),
    ],
    "C-0.5Mo": [
        (200, 0.69), (260, 1.38), (316, 3.10), (343, 4.48),
        (371, 5.52), (400, 5.17), (427, 4.14), (454, 2.76), (482, 1.38), (510, 0.35),
    ],
    "1Cr-0.5Mo": [
        (260, 1.72), (316, 4.14), (343, 6.21), (371, 8.27),
        (400, 8.96), (427, 8.27), (454, 6.21), (482, 4.14), (510, 2.07), (538, 0.69),
    ],
    "1.25Cr-0.5Mo": [
        (260, 2.07), (316, 5.17), (371, 9.31), (400, 10.34),
        (427, 10.69), (454, 10.00), (482, 8.27), (510, 5.52), (538, 2.41), (566, 0.69),
    ],
    "2.25Cr-1Mo": [
        (260, 2.07), (316, 5.52), (371, 10.34), (400, 12.41),
        (427, 13.10), (454, 12.41), (482, 10.34), (510, 7.59), (538, 4.14), (566, 1.38),
    ],
    "3Cr-1Mo": [
        (316, 4.83), (371, 11.72), (400, 13.79), (427, 14.48),
        (454, 13.79), (482, 11.72), (510, 8.62), (538, 5.17), (566, 1.72),
    ],
    "6Cr-0.5Mo": [
        (316, 6.21), (371, 12.41), (400, 15.0), (427, 15.0),
        (454, 13.79), (482, 11.72), (510, 8.96), (538, 5.52), (566, 2.07),
    ],
    "9Cr-1Mo": [
        (316, 8.27), (371, 15.0), (400, 15.0), (454, 15.0),
        (482, 15.0), (510, 14.48), (538, 11.03), (566, 6.21), (593, 2.07),
    ],
}

NELSON_COLORS = [
    "#1f77b4", "#ff7f0e", "#2ca02c", "#d62728",
    "#9467bd", "#8c564b", "#e377c2", "#17becf",
]

# ---------------------------------------------------------------------------
# Phase diagram plotting data
# ---------------------------------------------------------------------------

def _build_fe_c_figure() -> go.Figure:
    """Detailed Fe-C phase diagram."""
    fig = go.Figure()

    # Liquidus line — two segments: hypoeutectic and hypereutectic
    liq_hypo_x = [0.0, 0.8, 2.14]
    liq_hypo_y = [1539, 1493, 1147]
    liq_hyper_x = [2.14, 4.3, 6.67]
    liq_hyper_y = [1147, 1147, 1250]

    fig.add_trace(go.Scatter(
        x=liq_hypo_x, y=liq_hypo_y, mode="lines",
        line=dict(color="red", width=2.5), name="Liquidus",
    ))
    fig.add_trace(go.Scatter(
        x=liq_hyper_x, y=liq_hyper_y, mode="lines",
        line=dict(color="red", width=2.5), showlegend=False,
    ))

    # Eutectic line at 1147 °C from 2.14 to 6.67 %C
    fig.add_trace(go.Scatter(
        x=[2.14, 6.67], y=[1147, 1147], mode="lines",
        line=dict(color="darkred", width=1.5, dash="dot"), name="Eutectic (1147 °C)",
    ))

    # A3 line (Ae3): from (0, 912) to (0.77, 723)
    fig.add_trace(go.Scatter(
        x=[0.0, 0.77], y=[912, 723], mode="lines",
        line=dict(color="blue", width=2), name="A3 line",
    ))

    # Acm line: from (0.77, 723) to (2.14, 1147)
    fig.add_trace(go.Scatter(
        x=[0.77, 2.14], y=[723, 1147], mode="lines",
        line=dict(color="purple", width=2), name="Acm line",
    ))

    # Eutectoid line at 723 °C from 0 to 6.67 %C
    fig.add_trace(go.Scatter(
        x=[0.0, 6.67], y=[723, 723], mode="lines",
        line=dict(color="green", width=1.5, dash="dash"), name="Eutectoid (723 °C)",
    ))

    # A1 horizontal from 0 to 0.77 at 727 — essentially same as eutectoid for labeling
    # Cementite right boundary
    fig.add_trace(go.Scatter(
        x=[6.67, 6.67], y=[723, 1250], mode="lines",
        line=dict(color="black", width=1.5), name="Fe₃C boundary",
    ))

    # Eutectoid point marker
    fig.add_trace(go.Scatter(
        x=[0.77], y=[723], mode="markers+text",
        marker=dict(size=8, color="green", symbol="diamond"),
        text=["Eutectoid\n(0.77% C, 723°C)"], textposition="top right",
        name="Eutectoid point",
    ))

    # Eutectic point marker
    fig.add_trace(go.Scatter(
        x=[4.3], y=[1147], mode="markers+text",
        marker=dict(size=8, color="darkred", symbol="diamond"),
        text=["Eutectic\n(4.3% C, 1147°C)"], textposition="top right",
        name="Eutectic point",
    ))

    # Region labels
    annotations = [
        dict(x=0.35, y=1300, text="Liquid", showarrow=False,
             font=dict(size=11, color="red")),
        dict(x=0.35, y=850, text="Austenite (γ)", showarrow=False,
             font=dict(size=11, color="navy")),
        dict(x=0.15, y=550, text="Ferrite (α)\n+ Pearlite", showarrow=False,
             font=dict(size=10, color="blue")),
        dict(x=0.08, y=860, text="Ferrite\n(α)", showarrow=False,
             font=dict(size=10, color="blue")),
        dict(x=1.3, y=550, text="Pearlite\n+ Cementite", showarrow=False,
             font=dict(size=10, color="purple")),
        dict(x=5.5, y=900, text="Fe₃C\n(Cementite)", showarrow=False,
             font=dict(size=10, color="black")),
        dict(x=1.6, y=950, text="Austenite\n+ Cementite", showarrow=False,
             font=dict(size=10, color="purple")),
        dict(x=3.5, y=1200, text="Liquid + Austenite", showarrow=False,
             font=dict(size=10, color="darkred")),
    ]

    fig.update_layout(
        title="Fe-C Binary Phase Diagram",
        xaxis=dict(title="Carbon Content (wt%)", range=[0, 6.8]),
        yaxis=dict(title="Temperature (°C)", range=[400, 1600]),
        annotations=annotations,
        height=600,
        legend=dict(x=0.01, y=0.99, bgcolor="rgba(255,255,255,0.8)"),
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
    )
    return fig


def _build_fe_cr_figure() -> go.Figure:
    """Fe-Cr simplified phase diagram (0–35 wt% Cr, emphasising stainless region)."""
    fig = go.Figure()

    # Liquidus: 1538 at 0% Cr to ~1863 at 100% Cr — linear approx in 0-35 range
    cr_range = np.linspace(0, 35, 200)
    liquidus = 1538 + 9.3 * cr_range
    solidus = 1500 + 9.3 * cr_range  # approx solidus

    fig.add_trace(go.Scatter(
        x=cr_range, y=liquidus, mode="lines",
        line=dict(color="red", width=2), name="Liquidus",
    ))
    fig.add_trace(go.Scatter(
        x=cr_range, y=solidus, mode="lines",
        line=dict(color="orange", width=1.5, dash="dash"), name="Solidus (approx)",
    ))

    # Gamma loop: austenite stable only up to ~12% Cr between 912°C and ~1400°C
    gamma_cr = [0, 7, 12, 12, 7, 0]
    gamma_t  = [912, 960, 1000, 1400, 1400, 912]
    fig.add_trace(go.Scatter(
        x=gamma_cr, y=gamma_t, mode="lines",
        fill="toself", fillcolor="rgba(0,100,255,0.15)",
        line=dict(color="blue", width=2), name="Austenite (γ) loop",
    ))

    # Sigma phase region: ~12–70% Cr, 565–830°C
    fig.add_shape(type="rect",
        x0=12, x1=35, y0=565, y1=830,
        fillcolor="rgba(255,165,0,0.25)", line=dict(color="orange", width=1.5),
    )
    fig.add_annotation(x=23, y=697, text="Sigma Phase\nEmbrittlement Risk",
        showarrow=False, font=dict(size=10, color="darkorange"))

    # Ferrite region
    fig.add_annotation(x=20, y=1100, text="Ferrite (α) / Ferritic SS",
        showarrow=False, font=dict(size=11, color="darkblue"))
    fig.add_annotation(x=5, y=700, text="α (BCC\nFerrite)", showarrow=False,
        font=dict(size=10, color="blue"))
    fig.add_annotation(x=5, y=1150, text="Austenite\n(γ) loop", showarrow=False,
        font=dict(size=10, color="blue"))

    # 12% Cr line (corrosion-resistance threshold)
    fig.add_vline(x=12, line_dash="dot", line_color="gray",
                  annotation_text="12% Cr min for stainless",
                  annotation_position="top right")

    fig.update_layout(
        title="Fe-Cr Binary Phase Diagram (0–35 wt% Cr)",
        xaxis=dict(title="Chromium Content (wt%)", range=[0, 35]),
        yaxis=dict(title="Temperature (°C)", range=[400, 1700]),
        height=550,
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
    )
    return fig


def _build_al_cu_figure() -> go.Figure:
    """Al-Cu binary phase diagram (0–33 wt% Cu)."""
    fig = go.Figure()

    cu_range = np.linspace(0, 33, 300)
    solidus = 660 - 8.5 * cu_range
    solvus  = 548 - 10 * cu_range

    # Eutectic: 33% Cu at 548°C — horizontal line
    fig.add_trace(go.Scatter(
        x=[0, 33], y=[548, 548], mode="lines",
        line=dict(color="red", width=1.5, dash="dot"), name="Eutectic (548 °C)",
    ))

    # Liquidus
    fig.add_trace(go.Scatter(
        x=cu_range, y=solidus, mode="lines",
        line=dict(color="red", width=2), name="Liquidus/Solidus",
    ))

    # Solvus (α boundary)
    fig.add_trace(go.Scatter(
        x=cu_range[:int(5.65 / 33 * 300) + 1],
        y=solvus[:int(5.65 / 33 * 300) + 1],
        mode="lines",
        line=dict(color="blue", width=2), name="Solvus (α boundary)",
    ))

    # Max solubility line (vertical at 5.65% Cu)
    fig.add_vline(x=5.65, line_dash="dash", line_color="green",
                  annotation_text="Max. solubility\n5.65% Cu",
                  annotation_position="top right")

    # Region annotations
    fig.add_annotation(x=2, y=500, text="α\n(Al SS)", showarrow=False,
        font=dict(size=11, color="blue"))
    fig.add_annotation(x=2, y=610, text="Liquid + α", showarrow=False,
        font=dict(size=10, color="orange"))
    fig.add_annotation(x=12, y=480, text="α + θ (Al₂Cu)\nAge-hardening region",
        showarrow=False, font=dict(size=10, color="purple"))
    fig.add_annotation(x=25, y=300, text="θ (Al₂Cu)\n+ α", showarrow=False,
        font=dict(size=10, color="darkred"))
    fig.add_annotation(x=2, y=300, text="α (solutionised\nif T > solvus)", showarrow=False,
        font=dict(size=9, color="steelblue"))

    fig.update_layout(
        title="Al-Cu Binary Phase Diagram",
        xaxis=dict(title="Copper Content (wt%)", range=[0, 33]),
        yaxis=dict(title="Temperature (°C)", range=[0, 700]),
        height=550,
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
    )
    return fig


def _build_al_si_figure() -> go.Figure:
    """Al-Si binary phase diagram (0–30 wt% Si)."""
    fig = go.Figure()

    si_hypo = np.linspace(0, 12.6, 150)
    liq_hypo = 660 - 6.5 * si_hypo
    si_hyper = np.linspace(12.6, 30, 150)
    liq_hyper = 577 + 10 * (si_hyper - 12.6)

    fig.add_trace(go.Scatter(
        x=si_hypo, y=liq_hypo, mode="lines",
        line=dict(color="red", width=2), name="Liquidus (hypoeutectic)",
    ))
    fig.add_trace(go.Scatter(
        x=si_hyper, y=liq_hyper, mode="lines",
        line=dict(color="darkred", width=2), name="Liquidus (hypereutectic)",
    ))
    fig.add_trace(go.Scatter(
        x=[0, 30], y=[577, 577], mode="lines",
        line=dict(color="orange", width=1.5, dash="dot"), name="Eutectic (577 °C)",
    ))

    # Eutectic point
    fig.add_trace(go.Scatter(
        x=[12.6], y=[577], mode="markers+text",
        marker=dict(size=9, color="red", symbol="diamond"),
        text=["Eutectic\n12.6% Si, 577°C"], textposition="top right",
        name="Eutectic point",
    ))

    fig.add_annotation(x=5, y=450, text="α + Liquid", showarrow=False,
        font=dict(size=10, color="steelblue"))
    fig.add_annotation(x=20, y=450, text="Si + Liquid", showarrow=False,
        font=dict(size=10, color="darkred"))
    fig.add_annotation(x=5, y=300, text="α (Al SS)\n+ Eutectic", showarrow=False,
        font=dict(size=10, color="blue"))
    fig.add_annotation(x=12.6, y=300, text="Eutectic\n(α + Si)", showarrow=False,
        font=dict(size=10, color="orange"))
    fig.add_annotation(x=22, y=300, text="Si + Eutectic", showarrow=False,
        font=dict(size=10, color="purple"))
    fig.add_annotation(x=0.8, y=600, text="Liquid", showarrow=False,
        font=dict(size=11, color="red"))

    fig.update_layout(
        title="Al-Si Binary Phase Diagram",
        xaxis=dict(title="Silicon Content (wt%)", range=[0, 30]),
        yaxis=dict(title="Temperature (°C)", range=[0, 700]),
        height=550,
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
    )
    return fig


def _build_ni_cr_figure() -> go.Figure:
    """Ni-Cr binary phase diagram (0–50 wt% Cr)."""
    fig = go.Figure()

    cr_range = np.linspace(0, 50, 300)
    # Liquidus: 1455 at 0% Cr, 1863 at 100% Cr — linear
    liquidus = 1455 + 8.16 * cr_range

    fig.add_trace(go.Scatter(
        x=cr_range, y=liquidus, mode="lines",
        line=dict(color="red", width=2), name="Liquidus (approx)",
    ))
    fig.add_trace(go.Scatter(
        x=cr_range, y=liquidus - 50, mode="lines",
        line=dict(color="orange", width=1.5, dash="dash"), name="Solidus (approx)",
    ))

    # Sigma phase risk zone: 20–45 wt% Cr, 600–900°C
    fig.add_shape(type="rect",
        x0=20, x1=45, y0=600, y1=900,
        fillcolor="rgba(255,100,0,0.2)", line=dict(color="darkorange", width=1.5),
    )
    fig.add_annotation(x=32, y=750, text="Sigma Phase Risk\n(long-term aging)",
        showarrow=False, font=dict(size=10, color="darkorange"))

    fig.add_annotation(x=25, y=1200, text="FCC Solid Solution (γ)",
        showarrow=False, font=dict(size=12, color="navy"))
    fig.add_annotation(x=10, y=500, text="Ni-rich FCC\n(γ)", showarrow=False,
        font=dict(size=10, color="steelblue"))

    # Key alloy compositions
    for cr_pct, label, y_ann in [(15, "Alloy 600\n(~15% Cr)", 1100),
                                  (21, "Alloy 625\n(~21% Cr)", 1050),
                                  (30, "Alloy C-276\n(~15% Cr, Ni-Mo)", 1150)]:
        fig.add_vline(x=cr_pct, line_dash="dot", line_color="gray", opacity=0.5)

    fig.update_layout(
        title="Ni-Cr Binary Phase Diagram (0–50 wt% Cr)",
        xaxis=dict(title="Chromium Content (wt%)", range=[0, 50]),
        yaxis=dict(title="Temperature (°C)", range=[400, 1700]),
        height=550,
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
    )
    return fig


def _build_al_mg_figure() -> go.Figure:
    """Al-Mg binary phase diagram (0–37 wt% Mg)."""
    fig = go.Figure()

    mg_range = np.linspace(0, 37, 300)
    liquidus = 660 - 5.7 * mg_range

    fig.add_trace(go.Scatter(
        x=mg_range, y=liquidus, mode="lines",
        line=dict(color="red", width=2), name="Liquidus",
    ))

    # Solvus: 2% at RT, 15% at 450°C — plot as a line in (comp, T) space
    solvus_t = np.linspace(0, 450, 200)
    solvus_c = 2.0 + (13.0 / 450.0) * solvus_t
    fig.add_trace(go.Scatter(
        x=solvus_c, y=solvus_t, mode="lines",
        line=dict(color="blue", width=2), name="Solvus (α boundary)",
    ))

    # Sensitisation zone
    fig.add_shape(type="rect",
        x0=3, x1=6, y0=50, y1=200,
        fillcolor="rgba(255,0,0,0.2)", line=dict(color="red", width=1.5),
    )
    fig.add_annotation(x=4.5, y=125, text="Sensitisation\nRisk Zone",
        showarrow=False, font=dict(size=9, color="darkred"))

    fig.add_annotation(x=1, y=350, text="α (Al SS)", showarrow=False,
        font=dict(size=11, color="blue"))
    fig.add_annotation(x=10, y=350, text="α + Al₃Mg₂ (β)\n5xxx series region",
        showarrow=False, font=dict(size=10, color="purple"))
    fig.add_annotation(x=28, y=350, text="β + α", showarrow=False,
        font=dict(size=10, color="darkred"))
    fig.add_annotation(x=18, y=580, text="Liquid", showarrow=False,
        font=dict(size=11, color="red"))

    fig.update_layout(
        title="Al-Mg Binary Phase Diagram (0–37 wt% Mg)",
        xaxis=dict(title="Magnesium Content (wt%)", range=[0, 37]),
        yaxis=dict(title="Temperature (°C)", range=[0, 700]),
        height=550,
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
    )
    return fig


PHASE_DIAGRAM_BUILDERS = {
    "Fe-C":    _build_fe_c_figure,
    "Fe-Cr":   _build_fe_cr_figure,
    "Al-Cu":   _build_al_cu_figure,
    "Al-Si":   _build_al_si_figure,
    "Ni-Cr":   _build_ni_cr_figure,
    "Al-Mg":   _build_al_mg_figure,
}

# ---------------------------------------------------------------------------
# Helper: build TTT diagram figure for a given steel
# ---------------------------------------------------------------------------
def _build_ttt_figure(uns: str) -> go.Figure:
    if not TTT_DATA or uns not in TTT_DATA:
        fig = go.Figure()
        fig.add_annotation(text="TTT data not available", xref="paper", yref="paper",
                           x=0.5, y=0.5, showarrow=False, font=dict(size=16))
        return fig

    d = TTT_DATA[uns]
    fig = go.Figure()

    phase_colors = {
        "Ferrite+Pearlite": "steelblue",
        "Pearlite": "steelblue",
        "Bainite": "darkorange",
        "Sensitisation (Cr carbide)": "purple",
        "Reverted Austenite / Precipitation": "green",
    }

    for nose in d.noses:
        c = phase_colors.get(nose.phase, "gray")
        start_t = [p[0] for p in nose.start_curve]
        start_s = [p[1] for p in nose.start_curve]
        finish_t = [p[0] for p in nose.finish_curve]
        finish_s = [p[1] for p in nose.finish_curve]

        fig.add_trace(go.Scatter(
            x=start_s, y=start_t, mode="lines+markers",
            line=dict(color=c, width=2),
            marker=dict(size=5),
            name=f"{nose.phase} (start)",
        ))
        if finish_s:
            fig.add_trace(go.Scatter(
                x=finish_s, y=finish_t, mode="lines+markers",
                line=dict(color=c, width=2, dash="dash"),
                marker=dict(size=5),
                name=f"{nose.phase} (finish)",
            ))

    # Add Ms, Ae1, Ae3 horizontal lines
    for val, label, col in [
        (d.Ms_c, f"Ms = {d.Ms_c}°C", "red"),
        (d.M50_c, f"M50 = {d.M50_c}°C", "salmon"),
        (d.Ae1_c, f"Ae1 = {d.Ae1_c}°C", "green"),
        (d.Ae3_c, f"Ae3 = {d.Ae3_c}°C", "darkgreen"),
    ]:
        fig.add_hline(y=val, line_dash="dot", line_color=col,
                      annotation_text=label, annotation_position="right")

    fig.update_layout(
        title=f"TTT Diagram — {d.steel_name} (austenitised at {d.austenitize_temp_c}°C)",
        xaxis=dict(title="Time (seconds)", type="log",
                   range=[np.log10(0.1), np.log10(1e6)]),
        yaxis=dict(title="Temperature (°C)", range=[100, d.austenitize_temp_c + 50]),
        height=550,
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
    )
    return fig


# ---------------------------------------------------------------------------
# App layout helpers
# ---------------------------------------------------------------------------
def _section_header(text: str) -> html.Div:
    return html.Div(text, style={
        "fontWeight": "bold", "fontSize": "13px", "color": "#555",
        "marginTop": "8px", "marginBottom": "4px",
    })


def _card(children, **kwargs) -> html.Div:
    style = {
        "background": "white",
        "borderRadius": "6px",
        "padding": "16px",
        "boxShadow": "0 1px 4px rgba(0,0,0,0.12)",
        "marginBottom": "12px",
    }
    style.update(kwargs.get("style", {}))
    return html.Div(children, style=style)


def _input(id_, label, value, placeholder="", min_=None, max_=None, step=None, width="100%"):
    props = dict(
        id=id_, type="number", value=value, placeholder=placeholder,
        style={"width": width, "padding": "6px", "border": "1px solid #ccc",
               "borderRadius": "4px", "fontSize": "13px"},
    )
    if min_ is not None:
        props["min"] = min_
    if max_ is not None:
        props["max"] = max_
    if step is not None:
        props["step"] = step
    return html.Div([
        html.Label(label, style={"fontSize": "12px", "color": "#666",
                                 "display": "block", "marginBottom": "2px"}),
        dcc.Input(**props),
    ], style={"marginBottom": "8px"})


def _dropdown(id_, label, options, value, clearable=False):
    return html.Div([
        html.Label(label, style={"fontSize": "12px", "color": "#666",
                                 "display": "block", "marginBottom": "2px"}),
        dcc.Dropdown(
            id=id_, options=options, value=value, clearable=clearable,
            style={"fontSize": "13px"},
        ),
    ], style={"marginBottom": "8px"})


# ---------------------------------------------------------------------------
# Build the Dash application
# ---------------------------------------------------------------------------

if _DBC:
    external_stylesheets = [dbc.themes.BOOTSTRAP]
else:
    external_stylesheets = []

app = dash.Dash(
    __name__,
    external_stylesheets=external_stylesheets,
    suppress_callback_exceptions=True,
)
app.title = "MatSEng Interactive Dashboard"

# -- Shared styles -----------------------------------------------------------
_TAB_STYLE = {
    "padding": "10px 20px",
    "fontWeight": "bold",
    "fontSize": "13px",
    "backgroundColor": "#f0f2f5",
    "border": "none",
    "borderBottom": "2px solid #dee2e6",
    "color": "#495057",
}
_TAB_SELECTED = {
    "padding": "10px 20px",
    "fontWeight": "bold",
    "fontSize": "13px",
    "backgroundColor": "white",
    "borderTop": "3px solid #1a73e8",
    "borderLeft": "1px solid #dee2e6",
    "borderRight": "1px solid #dee2e6",
    "borderBottom": "none",
    "color": "#1a73e8",
}
_PANEL_STYLE = {
    "display": "flex",
    "gap": "16px",
    "alignItems": "flex-start",
    "flexWrap": "wrap",
}
_SIDEBAR_STYLE = {
    "minWidth": "260px",
    "maxWidth": "300px",
    "flex": "0 0 280px",
}
_PLOT_STYLE = {
    "flex": "1",
    "minWidth": "400px",
}

# ---------------------------------------------------------------------------
# SN curve dropdown options
# ---------------------------------------------------------------------------
_sn_options = [{"label": v.name if hasattr(v, "name") else k, "value": k}
               for k, v in SN_CURVES.items()] if SN_CURVES else []
_sn_cmp_options = [{"label": "None", "value": "__none__"}] + _sn_options

# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------
app.layout = html.Div([
    # ---- Header ----
    html.Div([
        html.H1("MatSEng Interactive Dashboard",
                style={"margin": "0", "fontSize": "24px", "color": "white",
                       "fontWeight": "600"}),
        html.P("Materials Engineering Analysis Platform",
               style={"margin": "4px 0 0 0", "fontSize": "13px",
                      "color": "rgba(255,255,255,0.75)"}),
    ], style={
        "background": "linear-gradient(135deg, #1a73e8 0%, #0d47a1 100%)",
        "padding": "18px 32px",
        "boxShadow": "0 2px 8px rgba(0,0,0,0.2)",
    }),

    # ---- Main tabs ----
    html.Div([
        dcc.Tabs(id="main-tabs", value="tab-sn", children=[

            # ==============================================================
            # TAB 1: S-N Fatigue Curves
            # ==============================================================
            dcc.Tab(label="S-N Fatigue Curves", value="tab-sn",
                    style=_TAB_STYLE, selected_style=_TAB_SELECTED,
                    children=[
                html.Div([
                    # Sidebar
                    html.Div([
                        _card([
                            _section_header("Curve Selection"),
                            _dropdown("sn-primary-curve", "Primary S-N Curve",
                                      _sn_options,
                                      _sn_options[0]["value"] if _sn_options else None),
                            _dropdown("sn-compare-curve", "Comparison Curve",
                                      _sn_cmp_options, "__none__", clearable=False),
                        ]),
                        _card([
                            _section_header("Assessment Point"),
                            _input("sn-stress-input", "Stress Amplitude (MPa)",
                                   None, "e.g. 250", min_=1, step=1),
                            _input("sn-cycles-input", "Number of Cycles",
                                   None, "e.g. 1e6", min_=1e3, step=1000),
                            html.Div(id="sn-assessment-output",
                                     style={"fontSize": "13px", "marginTop": "6px"}),
                        ]),
                        _card([
                            _section_header("Display Options"),
                            dcc.Checklist(
                                id="sn-options",
                                options=[
                                    {"label": " Show endurance limit", "value": "endurance"},
                                    {"label": " Show UTS marker", "value": "uts"},
                                ],
                                value=["endurance"],
                                style={"fontSize": "13px"},
                            ),
                        ]),
                    ], style=_SIDEBAR_STYLE),

                    # Plot
                    html.Div([
                        dcc.Graph(id="sn-graph", style={"height": "580px"}),
                    ], style=_PLOT_STYLE),
                ], style=_PANEL_STYLE),
            ]),

            # ==============================================================
            # TAB 2: FAD
            # ==============================================================
            dcc.Tab(label="FAD Assessment", value="tab-fad",
                    style=_TAB_STYLE, selected_style=_TAB_SELECTED,
                    children=[
                html.Div([
                    # Sidebar
                    html.Div([
                        _card([
                            _section_header("FAD Level"),
                            _dropdown("fad-level", "Assessment Level",
                                      [{"label": "Level 1 — BS 7910 (generic)",
                                        "value": 1},
                                       {"label": "Level 2 — Material Specific",
                                        "value": 2}],
                                      1),
                        ]),
                        _card([
                            _section_header("Assessment Point"),
                            _input("fad-kr", "Kr (fracture ratio)",
                                   0.5, "0 – 1.0", min_=0.0, max_=1.5, step=0.01),
                            _input("fad-lr", "Lr (load ratio)",
                                   0.5, "0 – 1.2", min_=0.0, max_=1.5, step=0.01),
                        ]),
                        _card([
                            _section_header("Material Properties (for Level 2)"),
                            _input("fad-yield", "Yield Strength (MPa)",
                                   350, "e.g. 350", min_=50, step=5),
                            _input("fad-uts", "UTS (MPa)",
                                   500, "e.g. 500", min_=50, step=5),
                        ]),
                        html.Div(id="fad-result-output",
                                 style={"fontSize": "13px", "marginTop": "4px"}),
                    ], style=_SIDEBAR_STYLE),

                    # Plot
                    html.Div([
                        dcc.Graph(id="fad-graph", style={"height": "580px"}),
                    ], style=_PLOT_STYLE),
                ], style=_PANEL_STYLE),
            ]),

            # ==============================================================
            # TAB 3: Nelson Curves
            # ==============================================================
            dcc.Tab(label="Nelson Curves (API 941)", value="tab-nelson",
                    style=_TAB_STYLE, selected_style=_TAB_SELECTED,
                    children=[
                html.Div([
                    # Sidebar
                    html.Div([
                        _card([
                            _section_header("Selected Material Curve"),
                            _dropdown("nelson-selected", "Highlight Curve",
                                      [{"label": k, "value": k}
                                       for k in NELSON_CURVES],
                                      "Carbon Steel"),
                        ]),
                        _card([
                            _section_header("Operating Conditions"),
                            _input("nelson-temp", "Temperature (°C)",
                                   None, "200 – 600", min_=0, max_=700, step=1),
                            _input("nelson-press", "H₂ Partial Pressure (MPa)",
                                   None, "0 – 15", min_=0, max_=20, step=0.1),
                            html.Div(id="nelson-result-output",
                                     style={"fontSize": "13px", "marginTop": "6px"}),
                        ]),
                    ], style=_SIDEBAR_STYLE),

                    # Plot
                    html.Div([
                        dcc.Graph(id="nelson-graph", style={"height": "580px"}),
                    ], style=_PLOT_STYLE),
                ], style=_PANEL_STYLE),
            ]),

            # ==============================================================
            # TAB 4: Phase Diagrams
            # ==============================================================
            dcc.Tab(label="Phase Diagrams", value="tab-phase",
                    style=_TAB_STYLE, selected_style=_TAB_SELECTED,
                    children=[
                html.Div([
                    # Sidebar
                    html.Div([
                        _card([
                            _section_header("Binary System"),
                            _dropdown("phase-system", "Select System",
                                      [{"label": k, "value": k}
                                       for k in PHASE_DIAGRAM_BUILDERS],
                                      "Fe-C"),
                        ]),
                        _card([
                            html.P("Phase diagrams show equilibrium phase fields "
                                   "as a function of composition and temperature.",
                                   style={"fontSize": "12px", "color": "#666",
                                          "margin": "0"}),
                            html.Br(),
                            html.P("Note: Diagrams are schematic/approximated "
                                   "for educational reference.",
                                   style={"fontSize": "11px", "color": "#999",
                                          "fontStyle": "italic", "margin": "0"}),
                        ]),
                    ], style=_SIDEBAR_STYLE),

                    # Plot
                    html.Div([
                        dcc.Graph(id="phase-graph", style={"height": "620px"}),
                    ], style=_PLOT_STYLE),
                ], style=_PANEL_STYLE),
            ]),

            # ==============================================================
            # TAB 5: TTT / DBTT
            # ==============================================================
            dcc.Tab(label="TTT / DBTT", value="tab-ttt",
                    style=_TAB_STYLE, selected_style=_TAB_SELECTED,
                    children=[
                dcc.Tabs(id="ttt-subtabs", value="subtab-ttt", children=[

                    # Sub-tab A: TTT Lookup
                    dcc.Tab(label="TTT Diagrams", value="subtab-ttt",
                            style=_TAB_STYLE, selected_style=_TAB_SELECTED,
                            children=[
                        html.Div([
                            # Sidebar
                            html.Div([
                                _card([
                                    _section_header("Steel Grade"),
                                    _dropdown(
                                        "ttt-grade", "Select Grade",
                                        [{"label": f"{v.steel_name} ({k})", "value": k}
                                         for k, v in TTT_DATA.items()] if TTT_DATA else [],
                                        list(TTT_DATA.keys())[0] if TTT_DATA else None,
                                    ),
                                ]),
                                html.Div(id="ttt-table-container"),
                            ], style=_SIDEBAR_STYLE),

                            # Plot
                            html.Div([
                                dcc.Graph(id="ttt-graph", style={"height": "560px"}),
                            ], style=_PLOT_STYLE),
                        ], style=_PANEL_STYLE),
                    ]),

                    # Sub-tab B: DBTT
                    dcc.Tab(label="DBTT Database", value="subtab-dbtt",
                            style=_TAB_STYLE, selected_style=_TAB_SELECTED,
                            children=[
                        html.Div([
                            dcc.Graph(id="dbtt-graph", style={"height": "600px"}),
                        ], style={"padding": "16px"}),
                    ]),
                ]),
            ]),
        ]),
    ], style={"padding": "16px 20px", "backgroundColor": "#f0f2f5", "minHeight": "100vh"}),

], style={"fontFamily": "'Segoe UI', Arial, sans-serif", "margin": "0", "padding": "0"})


# ===========================================================================
# CALLBACKS
# ===========================================================================

# ---------------------------------------------------------------------------
# Tab 1: S-N Fatigue Curves
# ---------------------------------------------------------------------------
@app.callback(
    Output("sn-graph", "figure"),
    Output("sn-assessment-output", "children"),
    Input("sn-primary-curve", "value"),
    Input("sn-compare-curve", "value"),
    Input("sn-stress-input", "value"),
    Input("sn-cycles-input", "value"),
    Input("sn-options", "value"),
)
def update_sn_graph(primary_key, compare_key, stress_val, cycles_val, display_opts):
    display_opts = display_opts or []
    fig = go.Figure()

    N_range = np.logspace(3, 9, 500)

    def _add_sn_trace(key, dash_style="solid", opacity=1.0):
        if not key or key not in SN_CURVES:
            return
        curve = SN_CURVES[key]
        S_vals = []
        N_plot = []
        for N in N_range:
            # S = S_ref * (N_ref / N)^|b|
            exponent = abs(curve.slope_b)
            S = curve.ref_stress_mpa * (curve.ref_cycles / N) ** exponent
            # Clamp at endurance limit
            if curve.endurance_limit_mpa and S < curve.endurance_limit_mpa:
                S = None
            if S is not None and S > 0:
                S_vals.append(S)
                N_plot.append(N)
        if N_plot:
            label = curve.name if hasattr(curve, "name") else key
            fig.add_trace(go.Scatter(
                x=N_plot, y=S_vals, mode="lines",
                name=label,
                line=dict(width=2.5 if dash_style == "solid" else 1.8,
                          dash=dash_style),
                opacity=opacity,
            ))
            # Endurance limit dashed line
            if "endurance" in display_opts and curve.endurance_limit_mpa:
                fig.add_hline(
                    y=curve.endurance_limit_mpa,
                    line_dash="dash", line_color="gray", opacity=0.6,
                    annotation_text=f"S_e = {curve.endurance_limit_mpa} MPa",
                    annotation_position="right",
                )
            # UTS marker
            if "uts" in display_opts and curve.ultimate_strength_mpa:
                fig.add_hline(
                    y=curve.ultimate_strength_mpa,
                    line_dash="dot", line_color="brown", opacity=0.5,
                    annotation_text=f"UTS = {curve.ultimate_strength_mpa} MPa",
                    annotation_position="right",
                )

    _add_sn_trace(primary_key, "solid")
    if compare_key and compare_key != "__none__":
        _add_sn_trace(compare_key, "dash", opacity=0.75)

    # Assessment point
    assessment_msg = []
    if stress_val and cycles_val and primary_key and primary_key in SN_CURVES:
        try:
            sv = float(stress_val)
            cv = float(cycles_val)
            fig.add_trace(go.Scatter(
                x=[cv], y=[sv], mode="markers",
                marker=dict(size=12, color="red", symbol="x",
                            line=dict(width=2.5, color="red")),
                name="Assessment Point",
            ))
            # Calculate life for the primary curve
            curve = SN_CURVES[primary_key]
            if curve.endurance_limit_mpa and sv <= curve.endurance_limit_mpa:
                life_str = "Infinite life (below endurance limit)"
                color = "green"
            else:
                exponent = 1.0 / abs(curve.slope_b)
                n_fail = curve.ref_cycles * (curve.ref_stress_mpa / sv) ** exponent
                if cv < n_fail:
                    life_str = f"Life = {n_fail:.2e} cycles — SAFE (applied {cv:.2e})"
                    color = "green"
                else:
                    life_str = f"Life = {n_fail:.2e} cycles — FAILURE (applied {cv:.2e})"
                    color = "red"
            assessment_msg = [
                html.Div(life_str, style={"color": color, "fontWeight": "bold",
                                          "fontSize": "12px"}),
            ]
        except (ValueError, ZeroDivisionError):
            pass

    fig.update_layout(
        title="S-N Fatigue Curves (Log-Log)",
        xaxis=dict(
            title="Number of Cycles (N)", type="log",
            range=[3, 9], showgrid=True, gridcolor="#e0e0e0",
        ),
        yaxis=dict(
            title="Stress Amplitude (MPa)", type="log",
            showgrid=True, gridcolor="#e0e0e0",
        ),
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
        legend=dict(x=0.01, y=0.01, bgcolor="rgba(255,255,255,0.85)"),
        height=560,
    )

    return fig, assessment_msg


# ---------------------------------------------------------------------------
# Tab 2: FAD
# ---------------------------------------------------------------------------
@app.callback(
    Output("fad-graph", "figure"),
    Output("fad-result-output", "children"),
    Input("fad-level", "value"),
    Input("fad-kr", "value"),
    Input("fad-lr", "value"),
    Input("fad-yield", "value"),
    Input("fad-uts", "value"),
)
def update_fad(level, kr_point, lr_point, yield_mpa, uts_mpa):
    level = level or 1
    yield_mpa = float(yield_mpa or 350)
    uts_mpa   = float(uts_mpa   or 500)

    Lr_vals = np.linspace(0, 1.4, 500)

    if level == 1:
        Kr_curve = [fad_l1(lr) for lr in Lr_vals]
        level_label = "Level 1 (BS 7910)"
        Lr_max = 1.0
    else:
        Kr_curve = [fad_l2(lr, yield_mpa, uts_mpa) for lr in Lr_vals]
        level_label = "Level 2 (material-specific)"
        Lr_max = (yield_mpa + uts_mpa) / (2.0 * yield_mpa)

    # Mask to keep only non-zero part
    kr_arr = np.array(Kr_curve)
    lr_arr = Lr_vals

    fig = go.Figure()

    # Safe region fill
    fig.add_trace(go.Scatter(
        x=np.concatenate([lr_arr[kr_arr > 0], [lr_arr[kr_arr > 0][-1]], [0], [0]]),
        y=np.concatenate([kr_arr[kr_arr > 0], [0], [0], [0]]),
        mode="lines", fill="toself",
        fillcolor="rgba(0,200,0,0.12)",
        line=dict(width=0),
        showlegend=False,
        name="Safe region",
    ))

    # FAD boundary line
    fig.add_trace(go.Scatter(
        x=lr_arr[kr_arr >= 0],
        y=kr_arr[kr_arr >= 0],
        mode="lines",
        line=dict(color="blue", width=2.5),
        name=f"FAD {level_label}",
    ))

    # Lr_max cutoff (vertical dashed)
    fig.add_vline(
        x=Lr_max, line_dash="dash", line_color="gray",
        annotation_text=f"Lr_max = {Lr_max:.2f}",
        annotation_position="top right",
    )

    # Assessment point
    result_children = []
    if kr_point is not None and lr_point is not None:
        try:
            kr_p = float(kr_point)
            lr_p = float(lr_point)

            if level == 1:
                kr_lim = fad_l1(lr_p)
            else:
                kr_lim = fad_l2(lr_p, yield_mpa, uts_mpa)

            passed = (kr_p <= kr_lim) and (lr_p <= Lr_max)
            pt_color = "green" if passed else "red"
            status_text = "PASS — Safe" if passed else "FAIL — Unsafe"

            # Safety factor: Kr_lim / Kr (if Kr > 0)
            if kr_p > 0 and kr_lim > 0:
                sf = kr_lim / kr_p
                sf_text = f"Safety Factor = {sf:.3f}"
            else:
                sf_text = "Safety Factor = N/A"

            fig.add_trace(go.Scatter(
                x=[lr_p], y=[kr_p], mode="markers",
                marker=dict(size=14, color=pt_color, symbol="circle",
                            line=dict(width=2, color="black")),
                name=f"Assessment Point ({status_text})",
            ))

            result_children = [
                html.Div([
                    html.Span("Status: ", style={"fontWeight": "bold"}),
                    html.Span(status_text,
                              style={"color": pt_color, "fontWeight": "bold"}),
                ]),
                html.Div(f"Kr = {kr_p:.3f}  |  Kr_limit = {kr_lim:.3f}"),
                html.Div(f"Lr = {lr_p:.3f}  |  Lr_max = {Lr_max:.2f}"),
                html.Div(sf_text),
            ]
        except (ValueError, ZeroDivisionError, OverflowError):
            pass

    fig.update_layout(
        title=f"Failure Assessment Diagram — {level_label}",
        xaxis=dict(title="Lr (Load Ratio)", range=[0, 1.5],
                   showgrid=True, gridcolor="#e0e0e0"),
        yaxis=dict(title="Kr (Fracture Ratio)", range=[0, 1.2],
                   showgrid=True, gridcolor="#e0e0e0"),
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
        legend=dict(x=0.6, y=0.99, bgcolor="rgba(255,255,255,0.85)"),
        height=560,
        annotations=[
            dict(x=0.3, y=0.3, text="Safe Region",
                 showarrow=False, font=dict(color="green", size=14)),
        ],
    )

    return fig, result_children


# ---------------------------------------------------------------------------
# Tab 3: Nelson Curves
# ---------------------------------------------------------------------------
@app.callback(
    Output("nelson-graph", "figure"),
    Output("nelson-result-output", "children"),
    Input("nelson-selected", "value"),
    Input("nelson-temp", "value"),
    Input("nelson-press", "value"),
)
def update_nelson(selected_curve, op_temp, op_press):
    fig = go.Figure()

    for idx, (name, pts) in enumerate(NELSON_CURVES.items()):
        temps = [p[0] for p in pts]
        pressures = [p[1] for p in pts]
        is_selected = (name == selected_curve)
        color = NELSON_COLORS[idx % len(NELSON_COLORS)]

        fig.add_trace(go.Scatter(
            x=temps, y=pressures, mode="lines+markers",
            name=name,
            line=dict(color=color, width=3.0 if is_selected else 1.5),
            marker=dict(size=6 if is_selected else 4),
            opacity=1.0 if is_selected else 0.55,
        ))

        # Label at the last point (rightmost)
        fig.add_annotation(
            x=temps[-1], y=pressures[-1],
            text=name,
            showarrow=False,
            xanchor="left",
            font=dict(size=9, color=color),
        )

    # Safe region shading below selected curve
    if selected_curve and selected_curve in NELSON_CURVES:
        sel_pts = NELSON_CURVES[selected_curve]
        sel_t = [p[0] for p in sel_pts]
        sel_p = [p[1] for p in sel_pts]
        # Fill from 0 up to the curve
        fill_t = sel_t + [sel_t[-1], sel_t[0]]
        fill_p = sel_p + [0, 0]
        fig.add_trace(go.Scatter(
            x=fill_t, y=fill_p,
            fill="toself",
            fillcolor="rgba(0,180,0,0.08)",
            line=dict(width=0),
            showlegend=False,
            name="Safe region (selected)",
            hoverinfo="skip",
        ))

    # Assessment point
    result_children = []
    if op_temp is not None and op_press is not None and selected_curve:
        try:
            t_op = float(op_temp)
            p_op = float(op_press)

            # Interpolate the selected curve at op_temp
            pts = NELSON_CURVES[selected_curve]
            temps = [p[0] for p in pts]
            pressures = [p[1] for p in pts]
            p_limit = None
            if t_op < temps[0] or t_op > temps[-1]:
                p_limit = None  # outside curve range
            else:
                for i in range(len(temps) - 1):
                    if temps[i] <= t_op <= temps[i + 1]:
                        frac = (t_op - temps[i]) / (temps[i + 1] - temps[i])
                        p_limit = pressures[i] + frac * (pressures[i + 1] - pressures[i])
                        break

            if p_limit is not None:
                safe = p_op <= p_limit
                pt_color = "green" if safe else "red"
                status = "SAFE — below Nelson curve" if safe else "UNSAFE — above Nelson curve"
            else:
                safe = None
                pt_color = "orange"
                status = "Outside curve temperature range"

            fig.add_trace(go.Scatter(
                x=[t_op], y=[p_op], mode="markers",
                marker=dict(size=14, color=pt_color, symbol="x",
                            line=dict(width=3, color=pt_color)),
                name="Operating Point",
            ))

            result_children = [
                html.Div([
                    html.Span("Assessment vs ", style={"fontWeight": "bold"}),
                    html.Span(selected_curve, style={"fontStyle": "italic"}),
                ]),
                html.Div([
                    html.Span("Status: ", style={"fontWeight": "bold"}),
                    html.Span(status, style={"color": pt_color, "fontWeight": "bold"}),
                ]),
                html.Div(f"Curve limit at {t_op}°C: "
                         f"{p_limit:.2f} MPa" if p_limit else "N/A"),
            ]
        except (ValueError, ZeroDivisionError):
            pass

    fig.update_layout(
        title="Nelson Curves — API 941 High-Temperature H₂ Attack",
        xaxis=dict(title="Temperature (°C)", range=[180, 620],
                   showgrid=True, gridcolor="#e0e0e0"),
        yaxis=dict(title="H₂ Partial Pressure (MPa)", range=[0, 16],
                   showgrid=True, gridcolor="#e0e0e0"),
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
        legend=dict(x=0.01, y=0.99, bgcolor="rgba(255,255,255,0.85)",
                    font=dict(size=10)),
        height=560,
        showlegend=True,
    )

    return fig, result_children


# ---------------------------------------------------------------------------
# Tab 4: Phase Diagrams
# ---------------------------------------------------------------------------
@app.callback(
    Output("phase-graph", "figure"),
    Input("phase-system", "value"),
)
def update_phase_diagram(system):
    if system and system in PHASE_DIAGRAM_BUILDERS:
        return PHASE_DIAGRAM_BUILDERS[system]()
    fig = go.Figure()
    fig.add_annotation(text="Select a system", xref="paper", yref="paper",
                       x=0.5, y=0.5, showarrow=False, font=dict(size=16))
    return fig


# ---------------------------------------------------------------------------
# Tab 5A: TTT Lookup
# ---------------------------------------------------------------------------
@app.callback(
    Output("ttt-graph", "figure"),
    Output("ttt-table-container", "children"),
    Input("ttt-grade", "value"),
)
def update_ttt(uns):
    if not uns:
        return go.Figure(), []

    fig = _build_ttt_figure(uns)

    table_children = []
    if TTT_DATA and uns in TTT_DATA:
        d = TTT_DATA[uns]
        rows = [
            {"Parameter": "Steel Name", "Value": d.steel_name},
            {"Parameter": "UNS", "Value": d.steel_uns},
            {"Parameter": "Austenitize (°C)", "Value": f"{d.austenitize_temp_c}"},
            {"Parameter": "Ae1 (°C)", "Value": f"{d.Ae1_c}"},
            {"Parameter": "Ae3 (°C)", "Value": f"{d.Ae3_c}"},
            {"Parameter": "Ms (°C)", "Value": f"{d.Ms_c}"},
            {"Parameter": "M50 (°C)", "Value": f"{d.M50_c}"},
            {"Parameter": "M90 (°C)", "Value": f"{d.M90_c}"},
            {"Parameter": "Grain Size (ASTM)", "Value": f"{d.grain_size_astm}"},
            {"Parameter": "Source", "Value": d.source},
        ]
        table_children = _card([
            _section_header("Transformation Temperatures"),
            dash_table.DataTable(
                data=rows,
                columns=[{"name": "Parameter", "id": "Parameter"},
                         {"name": "Value", "id": "Value"}],
                style_cell={"fontSize": "12px", "padding": "5px",
                            "textAlign": "left", "border": "1px solid #ddd"},
                style_header={"backgroundColor": "#e8eaf6",
                              "fontWeight": "bold", "fontSize": "12px"},
                style_table={"overflowX": "auto"},
            ),
        ])

    return fig, table_children


# ---------------------------------------------------------------------------
# Tab 5B: DBTT Bar Chart (static — no inputs needed)
# ---------------------------------------------------------------------------
@app.callback(
    Output("dbtt-graph", "figure"),
    Input("ttt-subtabs", "value"),
)
def update_dbtt(subtab):
    fig = go.Figure()

    if not DBTT_DATABASE:
        fig.add_annotation(text="DBTT data not available", xref="paper", yref="paper",
                           x=0.5, y=0.5, showarrow=False, font=dict(size=16))
        return fig

    materials = [d.material for d in DBTT_DATABASE]
    dbtt_20j  = [d.dbtt_15ftlb_c for d in DBTT_DATABASE]
    dbtt_47j  = [d.dbtt_35ftlb_c for d in DBTT_DATABASE]
    upper_shelf = [d.upper_shelf_j for d in DBTT_DATABASE]

    def _color(t):
        if t < -20:
            return "rgba(0,180,0,0.75)"
        elif t <= 0:
            return "rgba(255,180,0,0.75)"
        else:
            return "rgba(220,50,50,0.75)"

    colors_20j = [_color(t) for t in dbtt_20j]
    colors_47j = [_color(t) for t in dbtt_47j]

    # 20 J DBTT
    fig.add_trace(go.Bar(
        name="DBTT @ 20 J (15 ft-lb)",
        x=materials,
        y=dbtt_20j,
        marker_color=colors_20j,
        text=[f"{t}°C" for t in dbtt_20j],
        textposition="outside",
        offsetgroup=1,
    ))

    # 47 J DBTT
    fig.add_trace(go.Bar(
        name="DBTT @ 47 J (35 ft-lb)",
        x=materials,
        y=dbtt_47j,
        marker_color=colors_47j,
        text=[f"{t}°C" for t in dbtt_47j],
        textposition="outside",
        offsetgroup=2,
    ))

    # Zero line
    fig.add_hline(y=0, line_color="black", line_width=1.5,
                  annotation_text="0°C", annotation_position="right")
    fig.add_hline(y=-20, line_color="green", line_dash="dash", opacity=0.6,
                  annotation_text="-20°C threshold", annotation_position="right")

    # Upper shelf as scatter on secondary axis
    fig.add_trace(go.Scatter(
        x=materials, y=upper_shelf,
        mode="markers",
        marker=dict(size=9, color="steelblue", symbol="diamond",
                    line=dict(width=1, color="navy")),
        name="Upper Shelf Energy (J)",
        yaxis="y2",
    ))

    fig.update_layout(
        title="DBTT Database — Ductile-Brittle Transition Temperatures",
        xaxis=dict(tickangle=-35, tickfont=dict(size=10)),
        yaxis=dict(title="DBTT (°C)", showgrid=True, gridcolor="#e0e0e0",
                   zeroline=True, zerolinecolor="black", zerolinewidth=1.5),
        yaxis2=dict(
            title="Upper Shelf Energy (J)",
            overlaying="y", side="right",
            showgrid=False,
        ),
        barmode="group",
        plot_bgcolor="white",
        paper_bgcolor="#f8f9fa",
        legend=dict(x=0.01, y=0.99, bgcolor="rgba(255,255,255,0.85)"),
        height=580,
        margin=dict(b=160),
    )

    # Color legend note
    fig.add_annotation(
        x=0, y=-0.30, xref="paper", yref="paper",
        text="Color: Green = DBTT < -20°C (good) | Yellow = -20 to 0°C | Red = > 0°C (concern)",
        showarrow=False,
        font=dict(size=10, color="#666"),
        align="left",
    )

    return fig


# ===========================================================================
# Entry point
# ===========================================================================
if __name__ == "__main__":
    app.run(debug=True, port=8050)
