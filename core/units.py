"""
Unit conversion utilities for MatSEng.
Supports: pressure, length, temperature, hardness, stress.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable

from core.exceptions import UnitConversionError
from core.logging import get_logger

log = get_logger(__name__)

# Conversion table: (from_unit, to_unit) -> lambda
_CONVERSIONS: dict[tuple[str, str], Callable[[float], float]] = {
    # Pressure / stress
    ("mpa", "ksi"):     lambda x: x * 0.14503774,
    ("ksi", "mpa"):     lambda x: x / 0.14503774,
    ("mpa", "psi"):     lambda x: x * 145.03774,
    ("psi", "mpa"):     lambda x: x / 145.03774,
    ("mpa", "bar"):     lambda x: x * 10.0,
    ("bar", "mpa"):     lambda x: x / 10.0,
    ("mpa", "pa"):      lambda x: x * 1e6,
    ("pa", "mpa"):      lambda x: x / 1e6,
    ("ksi", "psi"):     lambda x: x * 1000.0,
    ("psi", "ksi"):     lambda x: x / 1000.0,
    ("bar", "psi"):     lambda x: x * 14.5038,
    ("psi", "bar"):     lambda x: x / 14.5038,
    ("bar", "kpa"):     lambda x: x * 100.0,
    ("kpa", "bar"):     lambda x: x / 100.0,
    ("mpa", "kpa"):     lambda x: x * 1000.0,
    ("kpa", "mpa"):     lambda x: x / 1000.0,
    # Temperature
    ("c", "f"):         lambda x: x * 9.0 / 5.0 + 32.0,
    ("f", "c"):         lambda x: (x - 32.0) * 5.0 / 9.0,
    ("c", "k"):         lambda x: x + 273.15,
    ("k", "c"):         lambda x: x - 273.15,
    ("f", "k"):         lambda x: (x - 32.0) * 5.0 / 9.0 + 273.15,
    ("k", "f"):         lambda x: (x - 273.15) * 9.0 / 5.0 + 32.0,
    # Length
    ("mm", "in"):       lambda x: x / 25.4,
    ("in", "mm"):       lambda x: x * 25.4,
    ("m", "ft"):        lambda x: x * 3.28084,
    ("ft", "m"):        lambda x: x / 3.28084,
    ("mm", "m"):        lambda x: x / 1000.0,
    ("m", "mm"):        lambda x: x * 1000.0,
    ("in", "ft"):       lambda x: x / 12.0,
    ("ft", "in"):       lambda x: x * 12.0,
    # Density
    ("kg/m3", "lb/in3"):  lambda x: x * 3.6127e-5,
    ("lb/in3", "kg/m3"):  lambda x: x / 3.6127e-5,
    ("kg/m3", "g/cm3"):   lambda x: x / 1000.0,
    ("g/cm3", "kg/m3"):   lambda x: x * 1000.0,
    # Energy
    ("j", "ft-lb"):     lambda x: x * 0.737562,
    ("ft-lb", "j"):     lambda x: x / 0.737562,
    ("j", "in-lb"):     lambda x: x * 8.85075,
    # Toughness
    ("mpa.m0.5", "ksi.in0.5"): lambda x: x * 0.9099,
    ("ksi.in0.5", "mpa.m0.5"): lambda x: x / 0.9099,
}


def convert(value: float, from_unit: str, to_unit: str) -> float:
    """Convert *value* from *from_unit* to *to_unit*."""
    f = from_unit.lower().strip()
    t = to_unit.lower().strip()
    if f == t:
        return value
    key = (f, t)
    if key not in _CONVERSIONS:
        raise UnitConversionError(from_unit, to_unit)
    result = _CONVERSIONS[key](value)
    log.debug("Unit conversion", value=value, from_unit=from_unit, to_unit=to_unit, result=result)
    return result


class UnitConverter:
    """Stateful converter that remembers preferred unit system."""

    def __init__(self, system: str = "SI"):
        self.system = system.upper()

    def to_display(self, value: float, si_unit: str, us_unit: str) -> tuple[float, str]:
        if self.system == "US":
            try:
                converted = convert(value, si_unit, us_unit)
                return converted, us_unit
            except UnitConversionError:
                return value, si_unit
        return value, si_unit


def hv_to_hrc(hv: float) -> float:
    """Convert Vickers hardness to Rockwell C using ASTM E140 piecewise table."""
    # ASTM E140 Table 1 — HRC (col 1) vs HV (col 2), inverted for HV→HRC lookup
    _table = [  # (HV, HRC)
        (226, 20), (237, 22), (247, 24), (258, 26), (271, 28),
        (286, 30), (301, 32), (318, 34), (336, 36), (354, 38),
        (372, 40), (392, 42), (414, 44), (436, 46), (460, 48),
        (481, 50), (512, 52), (544, 54), (578, 56), (615, 58),
        (654, 60), (697, 62), (746, 64),
    ]
    if hv < _table[0][0]:
        raise UnitConversionError(f"HV={hv:.0f} below minimum ({_table[0][0]}) for HRC conversion", "HRC")
    for i in range(len(_table) - 1):
        v0, h0 = _table[i]
        v1, h1 = _table[i + 1]
        if v0 <= hv <= v1:
            frac = (hv - v0) / (v1 - v0)
            return round(h0 + frac * (h1 - h0), 1)
    # Extrapolate last segment
    v0, h0 = _table[-2]
    v1, h1 = _table[-1]
    frac = (hv - v0) / (v1 - v0)
    return round(h0 + frac * (h1 - h0), 1)


def hrc_to_hv(hrc: float) -> float:
    """Convert Rockwell C to Vickers hardness using ASTM E140 values."""
    if hrc < 20:
        raise UnitConversionError("HRC<20", "HV")
    # Piecewise linear fit to ASTM E140 Table 1
    astm_table = [
        (20, 226), (22, 237), (24, 247), (26, 258), (28, 271),
        (30, 286), (32, 301), (34, 318), (36, 336), (38, 354),
        (40, 372), (42, 392), (44, 414), (46, 436), (48, 460),
        (50, 481), (52, 512), (54, 544), (56, 578), (58, 615),
        (60, 654), (62, 697), (64, 746),
    ]
    for i in range(len(astm_table) - 1):
        h0, v0 = astm_table[i]
        h1, v1 = astm_table[i + 1]
        if h0 <= hrc <= h1:
            frac = (hrc - h0) / (h1 - h0)
            return round(v0 + frac * (v1 - v0), 0)
    # Extrapolate last segment
    h0, v0 = astm_table[-2]
    h1, v1 = astm_table[-1]
    frac = (hrc - h0) / (h1 - h0)
    return round(v0 + frac * (v1 - v0), 0)


def hb_to_hrc(hb: float) -> float:
    """Convert Brinell to Rockwell C using ASTM E140 piecewise table."""
    # ASTM E140 Table 2 — HRC vs HB (Brinell 10mm ball, 3000kgf)
    _table = [  # (HB, HRC)
        (241, 20), (252, 22), (261, 24), (272, 26), (285, 28),
        (299, 30), (314, 32), (328, 34), (344, 36), (360, 38),
        (375, 40), (396, 42), (418, 44), (440, 46), (461, 48),
        (480, 50),
    ]
    if hb < _table[0][0]:
        raise UnitConversionError(f"HB={hb:.0f} below minimum ({_table[0][0]}) for HRC conversion", "HRC")
    for i in range(len(_table) - 1):
        b0, h0 = _table[i]
        b1, h1 = _table[i + 1]
        if b0 <= hb <= b1:
            frac = (hb - b0) / (b1 - b0)
            return round(h0 + frac * (h1 - h0), 1)
    # Extrapolate last segment
    b0, h0 = _table[-2]
    b1, h1 = _table[-1]
    frac = (hb - b0) / (b1 - b0)
    return round(h0 + frac * (h1 - h0), 1)
