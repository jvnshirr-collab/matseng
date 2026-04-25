"""
Welding engineering calculations: CE, preheat, HAZ hardness, heat input, PWHT.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class CarbonEquivalentResult:
    CE_IIW: float
    Pcm: float
    material: str


@dataclass
class PreheatResult:
    preheat_c: float
    method: str
    CE: float
    thickness_mm: float
    hydrogen_level: str


@dataclass
class HeatInputResult:
    heat_input_kj_mm: float
    voltage_v: float
    current_a: float
    travel_speed_mm_s: float
    efficiency: float


@dataclass
class HAZHardnessResult:
    max_hardness_hv: float
    CE_IIW: float
    acceptable_for_sour: bool  # HV < 250 per NACE MR0175


@dataclass
class PWHTResult:
    required: bool
    min_temp_c: float
    hold_time_hr: float
    reason: str


def carbon_equivalent(
    C: float, Mn: float = 0, Si: float = 0, Cr: float = 0,
    Mo: float = 0, V: float = 0, Ni: float = 0, Cu: float = 0,
    material: str = "",
) -> CarbonEquivalentResult:
    """
    IIW: CE = C + Mn/6 + (Cr+Mo+V)/5 + (Ni+Cu)/15
    Ito-Bessyo Pcm: C + Si/30 + (Mn+Cu+Cr)/20 + Ni/60 + Mo/15 + V/10 + 5B
    """
    CE_IIW = C + Mn / 6 + (Cr + Mo + V) / 5 + (Ni + Cu) / 15
    Pcm = C + Si / 30 + (Mn + Cu + Cr) / 20 + Ni / 60 + Mo / 15 + V / 10
    return CarbonEquivalentResult(
        CE_IIW=round(CE_IIW, 4),
        Pcm=round(Pcm, 4),
        material=material,
    )


def preheat_temperature(
    CE_IIW: float,
    thickness_mm: float,
    hydrogen_level: str = "medium",  # low, medium, high
    method: str = "EN1011",
) -> PreheatResult:
    """
    Preheat temperature per EN 1011-2 / Ito-Bessyo method.
    """
    # Hydrogen scale factors: low=0, medium=1, high=2
    H_map = {"low": 0, "medium": 1, "high": 2}
    if hydrogen_level not in H_map:
        raise InvalidInputError(f"hydrogen_level must be low/medium/high")
    H = H_map[hydrogen_level]

    if method == "EN1011":
        # EN 1011-2 nomograph approximation
        T_p = 350 * math.sqrt(CE_IIW - 0.25) + 25 * math.sqrt(thickness_mm / 25) + 50 * H
        T_p = max(0.0, T_p - 50)
    else:
        # Ito-Bessyo
        T_p = 1440 * CE_IIW - 392 + 160 * math.log10(max(1, thickness_mm)) + 62 * H ** 1.5
        T_p = max(0.0, T_p)

    return PreheatResult(
        preheat_c=round(T_p, 0),
        method=method,
        CE=CE_IIW,
        thickness_mm=thickness_mm,
        hydrogen_level=hydrogen_level,
    )


def heat_input(
    voltage_v: float,
    current_a: float,
    travel_speed_mm_s: float,
    efficiency: float = 0.8,
) -> HeatInputResult:
    """
    Heat input Q = (η * V * I) / v   [kJ/mm]
    """
    if travel_speed_mm_s <= 0:
        raise InvalidInputError("Travel speed must be positive")
    Q = (efficiency * voltage_v * current_a) / (travel_speed_mm_s * 1000)
    return HeatInputResult(
        heat_input_kj_mm=round(Q, 4),
        voltage_v=voltage_v,
        current_a=current_a,
        travel_speed_mm_s=travel_speed_mm_s,
        efficiency=efficiency,
    )


def haz_hardness(CE_IIW: float, carbon_pct: float) -> HAZHardnessResult:
    """
    Estimate maximum HAZ hardness using Yurioka formula.
    HV_max = 884 * C * (1 - 0.3*C^2) + 294
    with CE correction
    """
    HV = 884 * carbon_pct * (1 - 0.3 * carbon_pct ** 2) + 294
    # CE correction: higher alloying increases hardness
    HV_corr = HV + 20 * (CE_IIW - carbon_pct)
    return HAZHardnessResult(
        max_hardness_hv=round(HV_corr, 0),
        CE_IIW=CE_IIW,
        acceptable_for_sour=HV_corr <= 250,
    )


def pwht_requirement(
    thickness_mm: float,
    CE_IIW: float,
    service: str = "general",  # general, sour, lethal, high_temp
) -> PWHTResult:
    """
    PWHT requirement per ASME VIII / NACE MR0175.
    """
    required = False
    min_temp = 595.0  # °C
    reason = ""

    # ASME VIII thickness threshold: >38mm for C-steel generally
    if thickness_mm >= 38.0:
        required = True
        reason = f"Thickness {thickness_mm} mm ≥ 38 mm (ASME VIII)"

    # CE-based
    if CE_IIW > 0.45:
        required = True
        reason += f"; CE {CE_IIW:.3f} > 0.45"

    # Sour service: always required for CS
    if service == "sour":
        required = True
        reason = "Sour service per NACE MR0175"
        min_temp = 595.0

    if service == "high_temp":
        required = True
        reason = "High-temperature creep service"
        min_temp = 705.0  # for Cr-Mo steels

    # Hold time: 1 hr per 25mm, minimum 1 hr
    hold_time = max(1.0, thickness_mm / 25.0)

    return PWHTResult(
        required=required,
        min_temp_c=min_temp if required else 0.0,
        hold_time_hr=round(hold_time, 2),
        reason=reason if required else "Not required",
    )
