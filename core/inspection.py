"""
Inspection engineering: NDE method selection, remaining life, corrosion trending.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class NDEMethod:
    code: str
    name: str
    detects: list[str]  # crack, corrosion, lamination, porosity, etc.
    materials: list[str]  # ferromagnetic, non_ferromagnetic, all
    surface_access: str   # external, internal, both
    min_detectable_mm: float
    relative_cost: float  # 1=cheapest
    notes: str


@dataclass
class NDERecommendation:
    primary: NDEMethod
    secondary: NDEMethod | None
    reason: str
    damage_type: str


@dataclass
class RemainingLifeResult:
    remaining_life_yr: float
    retirement_thickness_mm: float
    current_thickness_mm: float
    corrosion_rate_mm_yr: float
    next_inspection_yr: float
    notes: str


@dataclass
class CorrosionTrendResult:
    short_term_rate_mm_yr: float
    long_term_rate_mm_yr: float
    recommended_rate_mm_yr: float
    confidence: str
    data_points: int
    notes: str


NDE_METHODS: dict[str, NDEMethod] = {
    "VT": NDEMethod("VT", "Visual Testing", ["gross_defects", "corrosion", "misalignment"],
        ["all"], "both", 1.0, 1.0, "Basic inspection method"),
    "UT_thickness": NDEMethod("UT_thickness", "UT Thickness Gauging",
        ["corrosion", "erosion", "thinning"], ["all"], "external", 0.1, 2.0,
        "Most common wall thickness measurement"),
    "UT_shear": NDEMethod("UT_shear", "UT Shear Wave",
        ["crack", "lack_of_fusion", "porosity"], ["all"], "external", 1.0, 4.0,
        "Weld examination for planar flaws"),
    "UT_TOFD": NDEMethod("UT_TOFD", "UT Time-of-Flight Diffraction",
        ["crack", "lack_of_fusion"], ["all"], "external", 0.5, 6.0,
        "Accurate crack sizing"),
    "UT_PA": NDEMethod("UT_PA", "UT Phased Array",
        ["crack", "corrosion", "porosity", "lack_of_fusion"],
        ["all"], "external", 0.3, 7.0,
        "Best volumetric inspection, encoded data"),
    "RT_film": NDEMethod("RT_film", "Radiography (Film)",
        ["porosity", "slag", "lack_of_fusion", "crack"], ["all"], "both", 0.5, 5.0,
        "Traditional weld inspection"),
    "RT_digital": NDEMethod("RT_digital", "Digital Radiography",
        ["porosity", "slag", "lack_of_fusion", "crack"], ["all"], "both", 0.3, 6.0,
        "Faster, digital records"),
    "MT": NDEMethod("MT", "Magnetic Particle Testing",
        ["crack", "surface_defect"], ["ferromagnetic"], "both", 0.2, 2.0,
        "Surface/near-surface cracks in ferromagnetic materials"),
    "PT": NDEMethod("PT", "Penetrant Testing",
        ["crack", "surface_defect", "porosity"], ["all"], "both", 0.5, 1.5,
        "Surface-breaking defects on any material"),
    "EC": NDEMethod("EC", "Eddy Current",
        ["crack", "corrosion", "wall_thinning"], ["non_ferromagnetic"], "external", 0.3, 4.0,
        "Heat exchanger tube inspection"),
    "ACFM": NDEMethod("ACFM", "Alternating Current Field Measurement",
        ["crack"], ["all"], "external", 0.5, 5.0,
        "Crack detection through coatings"),
    "AE": NDEMethod("AE", "Acoustic Emission",
        ["active_crack", "leak", "corrosion"], ["all"], "external", 2.0, 8.0,
        "Online monitoring for active damage"),
    "MFL": NDEMethod("MFL", "Magnetic Flux Leakage",
        ["corrosion", "pitting"], ["ferromagnetic"], "external", 0.5, 5.0,
        "Tank floor and pipeline inspection"),
    "GW": NDEMethod("GW", "Guided Wave UT",
        ["corrosion", "erosion"], ["all"], "external", 3.0, 7.0,
        "Long-range screening of piping"),
    "IRIS": NDEMethod("IRIS", "Internal Rotary Inspection System",
        ["corrosion", "pitting", "wall_thinning"], ["all"], "internal", 0.2, 8.0,
        "Heat exchanger tube ID inspection"),
}


def select_nde_method(
    damage_type: str,
    material_type: str = "ferromagnetic",
    access: str = "external",
) -> NDERecommendation:
    """Select appropriate NDE method for given damage mechanism."""
    damage = damage_type.lower()
    candidates = []

    for method in NDE_METHODS.values():
        # Check if method detects the damage type
        type_match = any(damage in d or d in damage for d in method.detects)
        if not type_match:
            continue
        # Check material compatibility
        mat_ok = "all" in method.materials or material_type.lower() in method.materials
        if not mat_ok:
            continue
        # Check access
        access_ok = method.surface_access in ("both", access.lower())
        if not access_ok:
            continue
        candidates.append(method)

    candidates.sort(key=lambda m: m.relative_cost)

    if not candidates:
        primary = NDE_METHODS["VT"]
        secondary = None
        reason = f"No specific method found for '{damage_type}' — defaulting to visual"
    elif len(candidates) == 1:
        primary = candidates[0]
        secondary = None
        reason = f"Best match for {damage_type} detection"
    else:
        primary = candidates[0]
        secondary = candidates[1]
        reason = f"Primary: {primary.name} (cost-effective); backup: {secondary.name}"

    return NDERecommendation(
        primary=primary, secondary=secondary,
        reason=reason, damage_type=damage_type)


def remaining_life(
    current_thickness_mm: float,
    min_thickness_mm: float,
    corrosion_rate_mm_yr: float,
) -> RemainingLifeResult:
    """API 510/API 570 remaining life calculation."""
    if corrosion_rate_mm_yr <= 0:
        rl = float('inf')
        notes = "Zero or negative corrosion rate — infinite remaining life"
    elif current_thickness_mm <= min_thickness_mm:
        rl = 0.0
        notes = "BELOW retirement thickness — immediate action required"
    else:
        rl = (current_thickness_mm - min_thickness_mm) / corrosion_rate_mm_yr
        notes = f"Remaining life based on {corrosion_rate_mm_yr} mm/yr rate"

    # Next inspection: half of remaining life, max 10 yr
    next_insp = min(10.0, rl / 2) if rl > 0 and rl != float('inf') else 1.0

    return RemainingLifeResult(
        remaining_life_yr=round(rl, 2) if rl != float('inf') else rl,
        retirement_thickness_mm=min_thickness_mm,
        current_thickness_mm=current_thickness_mm,
        corrosion_rate_mm_yr=corrosion_rate_mm_yr,
        next_inspection_yr=round(next_insp, 1),
        notes=notes)


def corrosion_trend(
    thickness_readings: list[tuple[float, float]],
) -> CorrosionTrendResult:
    """
    Corrosion rate trending from UT thickness readings.
    Input: [(year, thickness_mm), ...] sorted by year.
    """
    if len(thickness_readings) < 2:
        raise InvalidInputError("Need at least 2 readings for trending")

    readings = sorted(thickness_readings, key=lambda r: r[0])
    n = len(readings)

    # Short-term: last two readings
    y1, t1 = readings[-2]
    y2, t2 = readings[-1]
    dt_short = y2 - y1
    short_rate = (t1 - t2) / dt_short if dt_short > 0 else 0.0

    # Long-term: first to last
    y0, t0 = readings[0]
    dt_long = readings[-1][0] - y0
    long_rate = (t0 - readings[-1][1]) / dt_long if dt_long > 0 else 0.0

    # Recommended: use max of short/long (conservative)
    rec_rate = max(short_rate, long_rate, 0.0)

    # Confidence based on data points and consistency
    if n >= 5 and abs(short_rate - long_rate) / max(rec_rate, 0.001) < 0.3:
        conf = "High"
    elif n >= 3:
        conf = "Medium"
    else:
        conf = "Low"

    return CorrosionTrendResult(
        short_term_rate_mm_yr=round(max(0, short_rate), 4),
        long_term_rate_mm_yr=round(max(0, long_rate), 4),
        recommended_rate_mm_yr=round(rec_rate, 4),
        confidence=conf, data_points=n,
        notes=f"Based on {n} readings over {dt_long:.1f} years")
