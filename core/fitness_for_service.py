"""
BS 7910 / API 579 Fitness-For-Service assessment.
FAD Level 1+2, Leak-Before-Break, residual stress.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import CalculationError, InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class FADResult:
    assessment_level: str
    Lr: float
    Kr: float
    Kr_limit: float
    passed: bool
    margin: float
    notes: str = ""


@dataclass
class LBBResult:
    leak_before_break: bool
    critical_crack_through_mm: float
    detectable_leak_rate_l_s: float
    notes: str


@dataclass
class ResidualStressResult:
    surface_residual_mpa: float
    through_thickness_residual_mpa: float
    weld_residual_mpa: float
    notes: str


def fad_level1_kr(Lr: float) -> float:
    """
    BS 7910 Level 1 FAD failure assessment line.
    Kr_lim = (1 - 0.14*Lr^2) * (0.3 + 0.7*exp(-0.65*Lr^6))
    At Lr=0: (1-0)*(0.3+0.7*1.0) = 1.0
    Cut-off at Lr > 1.0 (plastic collapse regime, BS 7910 §7.3).
    """
    if Lr > 1.0:
        return 0.0
    return (1 - 0.14 * Lr ** 2) * (0.3 + 0.7 * math.exp(-0.65 * Lr ** 6))


def fad_level2_kr(
    Lr: float,
    yield_mpa: float,
    tensile_mpa: float,
    ramberg_osgood_n: float = 5.0,
) -> float:
    """BS 7910 Level 2 FAD (material-specific)."""
    sigma_ref = (yield_mpa + tensile_mpa) / 2.0
    Lr_max = sigma_ref / yield_mpa
    if Lr >= Lr_max:
        return 0.0
    kr1 = fad_level1_kr(Lr)
    plastic_correction = 1.0 / math.sqrt(1.0 + 0.5 * Lr ** 2)
    return kr1 * plastic_correction


def fad_assessment(
    crack_mm: float,
    applied_stress_mpa: float,
    K_Ic_mpa_m05: float,
    yield_mpa: float,
    tensile_mpa: float,
    geometry: str = "edge_crack",
    level: int = 1,
    weld_residual_mpa: float = 0.0,
) -> FADResult:
    """Full FAD assessment at specified level."""
    if K_Ic_mpa_m05 <= 0:
        raise InvalidInputError("K_Ic must be positive")
    if crack_mm <= 0 or applied_stress_mpa <= 0:
        raise InvalidInputError("Crack size and stress must be positive")

    a = crack_mm / 1000.0
    Y = {"edge_crack": 1.12, "through_crack": 1.0, "surface_crack": 0.663}.get(geometry, 1.12)

    total_stress = applied_stress_mpa + weld_residual_mpa
    K_I = Y * total_stress * math.sqrt(math.pi * a)
    Kr = K_I / K_Ic_mpa_m05
    Lr = applied_stress_mpa / yield_mpa

    if level == 1:
        Kr_lim = fad_level1_kr(Lr)
        lvl_str = "Level 1"
    else:
        Kr_lim = fad_level2_kr(Lr, yield_mpa, tensile_mpa)
        lvl_str = "Level 2"

    passed = Kr <= Kr_lim if Kr_lim > 0 else False
    margin = (Kr_lim - Kr) / Kr_lim if Kr_lim > 0 else 0.0

    notes = ""
    if Lr > 1.05:
        notes = "Warning: Lr > 1.05 - plastic collapse regime"
    if weld_residual_mpa > 0:
        notes += f" | Residual stress {weld_residual_mpa} MPa included"

    return FADResult(
        assessment_level=lvl_str,
        Lr=round(Lr, 4), Kr=round(Kr, 4), Kr_limit=round(Kr_lim, 4),
        passed=passed, margin=round(margin, 4), notes=notes,
    )


def leak_before_break(
    wall_thickness_mm: float,
    pipe_od_mm: float,
    K_Ic_mpa_m05: float,
    yield_mpa: float,
    design_pressure_mpa: float,
) -> LBBResult:
    """LBB assessment: through-wall crack length at instability vs detectable crack."""
    t = wall_thickness_mm
    R = (pipe_od_mm / 2) - t
    hoop_stress = design_pressure_mpa * R / t
    if hoop_stress <= 0:
        raise CalculationError("Hoop stress must be positive")

    a_c = (K_Ic_mpa_m05 ** 2) / (math.pi * hoop_stress ** 2)
    a_c_mm = a_c * 1000
    detectable_crack_mm = t
    leak_rate = 0.001 * detectable_crack_mm ** 2
    lbb = a_c_mm > 2 * t

    return LBBResult(
        leak_before_break=lbb,
        critical_crack_through_mm=round(2 * a_c_mm, 2),
        detectable_leak_rate_l_s=round(leak_rate, 4),
        notes="LBB demonstrated" if lbb else "LBB NOT demonstrated - fracture before leak",
    )


def weld_residual_stress(
    yield_mpa: float,
    weld_type: str = "butt",
    post_weld_heat_treated: bool = False,
) -> ResidualStressResult:
    """Estimate weld residual stresses per BS 7910 Annex Q."""
    if post_weld_heat_treated:
        surface = 0.2 * yield_mpa
        through = 0.1 * yield_mpa
        weld_rs = 0.2 * yield_mpa
        notes = "PWHT applied - residual stress reduced"
    elif weld_type == "butt":
        surface = yield_mpa
        through = 0.5 * yield_mpa
        weld_rs = yield_mpa
        notes = "Butt weld - tensile residual stress assumed at yield"
    elif weld_type == "fillet":
        surface = 0.8 * yield_mpa
        through = 0.4 * yield_mpa
        weld_rs = 0.8 * yield_mpa
        notes = "Fillet weld residual stress"
    else:
        surface = yield_mpa
        through = 0.5 * yield_mpa
        weld_rs = yield_mpa
        notes = "Conservative residual stress estimate"

    return ResidualStressResult(
        surface_residual_mpa=round(surface, 1),
        through_thickness_residual_mpa=round(through, 1),
        weld_residual_mpa=round(weld_rs, 1),
        notes=notes,
    )
