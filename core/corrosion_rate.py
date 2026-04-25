"""
Corrosion rate calculations: Faraday, PREN, galvanic compatibility.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import InvalidInputError, MaterialNotFoundError
from core.logging import get_logger

log = get_logger(__name__)

# PREN database: %Cr + 3.3*%Mo + 16*%N
PREN_DB: dict[str, float] = {
    "S31603": 24.9,   # 316L
    "S30400": 19.0,   # 304
    "S32205": 35.0,   # 2205 Duplex
    "S32750": 42.7,   # SAF 2507
    "S31254": 43.0,   # 254 SMO
    "N06625": 52.0,   # IN-625 (PREN-equivalent)
    "N10276": 70.0,   # Hastelloy C-276
    "N06022": 66.0,   # Hastelloy C-22
    "S17400": 12.0,   # 17-4 PH
    "K02600": 0.0,    # A36 (no passive film)
    "K02501": 0.0,    # A516-70
    "G41400": 1.5,    # 4140
    "R56400": 0.0,    # Ti-6Al-4V (different mechanism)
}

# Galvanic series (lower index = more anodic / active)
GALVANIC_SERIES: dict[str, int] = {
    "Mg":         1,
    "Zn":         2,
    "Al_alloys":  3,
    "K02600":     4,   # Carbon steel
    "K02501":     4,
    "G41400":     5,
    "S30400":     10,  # 304 (active)
    "S31603":     11,  # 316L (active)
    "S32205":     13,
    "N08825":     14,
    "N06625":     16,
    "N10276":     17,
    "R56400":     15,  # Ti-6Al-4V
    "Cu_alloys":  9,
    "Ag":         18,
    "Au":         20,
    "Pt":         21,
}


@dataclass
class CorrosionRateResult:
    rate_mm_yr: float
    rate_mpy: float
    equiv_weight: float
    current_density_a_m2: float
    metal: str


@dataclass
class PRENResult:
    uns: str
    pren: float
    pitting_resistance: str
    suitable_for_seawater: bool


@dataclass
class GalvanicResult:
    anode_uns: str
    cathode_uns: str
    potential_difference: int   # galvanic series index difference
    risk: str
    recommendation: str


def faraday_corrosion_rate(
    current_density_a_m2: float,
    equiv_weight: float,
    density_g_cm3: float,
    metal: str = "Fe",
) -> CorrosionRateResult:
    """
    Faraday's law: corrosion rate from current density.
    rate (mm/yr) = (i * EW * 3.27e-3) / ρ
    where i in mA/cm², EW in g/equiv, ρ in g/cm³
    """
    if current_density_a_m2 <= 0:
        raise InvalidInputError("Current density must be positive")
    if equiv_weight <= 0 or density_g_cm3 <= 0:
        raise InvalidInputError("Equivalent weight and density must be positive")

    # Convert A/m² to mA/cm²: 1 A/m² = 0.1 mA/cm²
    i_ma_cm2 = current_density_a_m2 * 0.1
    rate_mm_yr = (i_ma_cm2 * equiv_weight * 3.27e-3) / density_g_cm3
    rate_mpy = rate_mm_yr * 39.37  # mm/yr to mils/yr

    return CorrosionRateResult(
        rate_mm_yr=round(rate_mm_yr, 4),
        rate_mpy=round(rate_mpy, 4),
        equiv_weight=equiv_weight,
        current_density_a_m2=current_density_a_m2,
        metal=metal,
    )


def calculate_pren(uns: str) -> PRENResult:
    """Return PREN from database."""
    u = uns.upper()
    if u not in PREN_DB:
        raise MaterialNotFoundError(u)
    pren = PREN_DB[u]
    if pren < 10:
        resistance = "None (carbon/low-alloy steel)"
        seawater_ok = False
    elif pren < 25:
        resistance = "Low — coastal/mildly corrosive service only"
        seawater_ok = False
    elif pren < 32:
        resistance = "Moderate — sheltered marine service"
        seawater_ok = False
    elif pren < 40:
        resistance = "Good — most seawater service"
        seawater_ok = True
    else:
        resistance = "Excellent — aggressive seawater and sour service"
        seawater_ok = True

    return PRENResult(uns=u, pren=pren, pitting_resistance=resistance,
                      suitable_for_seawater=seawater_ok)


def galvanic_compatibility(uns_a: str, uns_b: str) -> GalvanicResult:
    """Assess galvanic corrosion risk between two alloys."""
    a, b = uns_a.upper(), uns_b.upper()
    rank_a = GALVANIC_SERIES.get(a)
    rank_b = GALVANIC_SERIES.get(b)
    if rank_a is None:
        raise MaterialNotFoundError(a)
    if rank_b is None:
        raise MaterialNotFoundError(b)

    diff = abs(rank_a - rank_b)
    anode = a if rank_a < rank_b else b
    cathode = b if rank_a < rank_b else a

    if diff <= 1:
        risk = "Negligible"
        rec = "Compatible — no galvanic protection required"
    elif diff <= 3:
        risk = "Low"
        rec = "Monitor in wet service; insulate in submerged conditions"
    elif diff <= 6:
        risk = "Moderate"
        rec = "Electrical isolation required; consider corrosion allowance on anode"
    else:
        risk = "High"
        rec = "Avoid direct contact; use non-metallic isolating gaskets/sleeves"

    return GalvanicResult(
        anode_uns=anode, cathode_uns=cathode,
        potential_difference=diff, risk=risk, recommendation=rec,
    )


def corrosion_allowance(rate_mm_yr: float, design_life_yr: float,
                         safety_factor: float = 1.0) -> float:
    """Calculate total corrosion allowance (mm)."""
    return round(rate_mm_yr * design_life_yr * safety_factor, 2)
