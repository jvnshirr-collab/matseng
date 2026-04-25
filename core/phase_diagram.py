"""
Original Phase 1 Fe-C and Al-Cu phase diagrams (simple implementation).
Used by legacy CLI/API endpoints.
"""
from __future__ import annotations
from dataclasses import dataclass

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class PhaseRegion:
    composition_pct: float
    temperature_c: float
    region_name: str
    phases: list[str]
    notes: str = ""


# Fe-C critical temperatures (°C)
_AE1 = 727.0   # eutectoid
_AE3_PURE = 910.0  # γ→α for pure Fe
_ACM = lambda c: 727 + 25.9 * c + 3.6 * c**2  # Acm line (austenite + cementite)


def _ae3(c_pct: float) -> float:
    """AE3 temperature as function of carbon content (wt%)."""
    return _AE3_PURE - 230 * (c_pct ** 0.5)


def fe_c_phase(comp_pct: float, temp_c: float) -> PhaseRegion:
    """
    Determine Fe-C phase region.
    comp_pct: carbon wt%  (0 – 6.67)
    temp_c:   temperature °C
    """
    if not (0.0 <= comp_pct <= 6.67):
        raise InvalidInputError("Carbon must be 0–6.67 wt%")
    if not (0.0 <= temp_c <= 1600):
        raise InvalidInputError("Temperature must be 0–1600 °C")

    # Simplified Fe-C phase boundaries
    ae3 = _ae3(comp_pct)
    ae1 = _AE1
    acm = _ACM(comp_pct)
    liq_us = 1538 - 90 * comp_pct  # liquidus (approx)
    liq_ls = 1147.0  # eutectic temperature

    # Liquid regions
    if temp_c >= liq_us:
        return PhaseRegion(comp_pct, temp_c, "Liquid", ["L"])

    # Solid phase determination
    if comp_pct <= 0.022:  # nearly pure Fe
        if temp_c > ae3:
            return PhaseRegion(comp_pct, temp_c, "Austenite (γ)", ["γ"])
        elif temp_c > ae1:
            return PhaseRegion(comp_pct, temp_c, "Ferrite + Austenite (α+γ)", ["α", "γ"])
        else:
            return PhaseRegion(comp_pct, temp_c, "Ferrite (α)", ["α"])

    elif comp_pct < 0.77:  # hypo-eutectoid
        if temp_c > ae3:
            return PhaseRegion(comp_pct, temp_c, "Austenite (γ)", ["γ"])
        elif temp_c > ae1:
            return PhaseRegion(comp_pct, temp_c, "Ferrite + Austenite (α+γ)", ["α", "γ"])
        else:
            return PhaseRegion(comp_pct, temp_c, "Ferrite + Pearlite (α+P)", ["α", "P"],
                               "Sub-eutectoid microstructure")

    elif abs(comp_pct - 0.77) < 0.05:  # eutectoid
        if temp_c > ae1 + 10:
            return PhaseRegion(comp_pct, temp_c, "Austenite (γ)", ["γ"])
        else:
            return PhaseRegion(comp_pct, temp_c, "Pearlite (P)", ["P"],
                               "100% pearlite at eutectoid composition")

    elif comp_pct < 2.14:  # hyper-eutectoid
        if temp_c > acm:
            return PhaseRegion(comp_pct, temp_c, "Austenite (γ)", ["γ"])
        elif temp_c > ae1:
            return PhaseRegion(comp_pct, temp_c, "Austenite + Cementite (γ+Fe₃C)",
                               ["γ", "Fe3C"])
        else:
            return PhaseRegion(comp_pct, temp_c, "Pearlite + Cementite (P+Fe₃C)",
                               ["P", "Fe3C"])

    else:  # cast iron (C > 2.14%)
        if temp_c > liq_ls:
            return PhaseRegion(comp_pct, temp_c, "Austenite + Liquid (γ+L)", ["γ", "L"])
        else:
            return PhaseRegion(comp_pct, temp_c, "Ledeburite (γ+Fe₃C+L)", ["γ", "Fe3C"],
                               "Cast iron microstructure")


def al_cu_phase(comp_pct: float, temp_c: float) -> PhaseRegion:
    """
    Determine Al-Cu phase region.
    comp_pct: Cu wt% (0–33)
    temp_c:   temperature °C
    """
    if not (0.0 <= comp_pct <= 33.0):
        raise InvalidInputError("Cu must be 0–33 wt%")
    if not (0.0 <= temp_c <= 700):
        raise InvalidInputError("Temperature must be 0–700 °C")

    solvus = 548 - 10 * comp_pct  # α solvus (approx)
    solidus = 660 - 8.5 * comp_pct  # solidus

    if temp_c >= solidus:
        return PhaseRegion(comp_pct, temp_c, "Liquid (L)", ["L"])
    elif comp_pct <= 5.65 and temp_c > solvus:
        return PhaseRegion(comp_pct, temp_c, "α (Al-rich solid solution)", ["α"],
                           "Single phase, solutionised")
    elif comp_pct <= 5.65:
        return PhaseRegion(comp_pct, temp_c, "α + θ (Al₂Cu precipitate)", ["α", "θ"],
                           "Age-hardening region")
    else:
        return PhaseRegion(comp_pct, temp_c, "α + θ (two-phase)", ["α", "θ"],
                           "High Cu content")
