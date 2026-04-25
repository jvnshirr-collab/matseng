"""
Linear Elastic Fracture Mechanics (LEFM):
stress intensity, critical crack size, CTOD, plastic zone.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import CalculationError, InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class KIResult:
    K_I_mpa_m05: float
    geometry: str
    crack_mm: float
    stress_mpa: float
    geometry_factor_Y: float


@dataclass
class CriticalCrackResult:
    critical_crack_mm: float
    K_Ic_mpa_m05: float
    applied_stress_mpa: float
    safety_factor: float


@dataclass
class CTODResult:
    ctod_mm: float
    plastic_zone_mm: float
    K_I_mpa_m05: float
    yield_mpa: float


@dataclass
class FADResult:
    Lr: float
    Kr: float
    Kr_limit: float
    passed: bool
    margin: float


def stress_intensity(
    stress_mpa: float,
    crack_mm: float,
    geometry: str = "through_crack",
    width_mm: Optional[float] = None,
) -> KIResult:
    """
    Calculate mode I stress intensity factor K_I.
    geometry: through_crack, edge_crack, surface_crack
    """
    a = crack_mm / 1000.0  # m
    if a <= 0 or stress_mpa <= 0:
        raise InvalidInputError("Stress and crack size must be positive")

    if geometry == "through_crack":
        # K_I = σ√(πa)  (infinite plate)
        Y = 1.0
        K = stress_mpa * math.sqrt(math.pi * a)

    elif geometry == "edge_crack":
        # K_I = 1.12 σ√(πa)
        Y = 1.12
        K = Y * stress_mpa * math.sqrt(math.pi * a)
        if width_mm:
            # Finite-width correction F(a/W)
            a_W = crack_mm / width_mm
            F = math.sqrt(math.tan(math.pi * a_W / 2) / (math.pi * a_W / 2))
            F *= (0.752 + 2.02 * a_W + 0.37 * (1 - math.sin(math.pi * a_W / 2)) ** 3)
            K = Y * F * stress_mpa * math.sqrt(math.pi * a)

    elif geometry == "surface_crack":
        # K_I = 0.663 σ√(πa)  (semi-elliptical, a/c=1)
        Y = 0.663
        K = Y * stress_mpa * math.sqrt(math.pi * a)

    else:
        raise InvalidInputError(
            f"Unknown geometry '{geometry}'. Use: through_crack, edge_crack, surface_crack"
        )

    return KIResult(
        K_I_mpa_m05=round(K, 3),
        geometry=geometry,
        crack_mm=crack_mm,
        stress_mpa=stress_mpa,
        geometry_factor_Y=Y,
    )


def critical_crack_size(
    K_Ic_mpa_m05: float,
    applied_stress_mpa: float,
    geometry: str = "through_crack",
    safety_factor: float = 1.0,
) -> CriticalCrackResult:
    """Calculate critical crack size for given fracture toughness."""
    if K_Ic_mpa_m05 <= 0 or applied_stress_mpa <= 0:
        raise InvalidInputError("K_Ic and stress must be positive")

    Y = {"through_crack": 1.0, "edge_crack": 1.12, "surface_crack": 0.663}.get(geometry, 1.0)

    # a_c = (1/π) * (K_Ic / (Y * σ))^2
    a_c_m = (1.0 / math.pi) * (K_Ic_mpa_m05 / (Y * applied_stress_mpa)) ** 2
    a_c_mm = a_c_m * 1000.0

    return CriticalCrackResult(
        critical_crack_mm=round(a_c_mm, 3),
        K_Ic_mpa_m05=K_Ic_mpa_m05,
        applied_stress_mpa=applied_stress_mpa,
        safety_factor=safety_factor,
    )


def ctod_from_K(
    K_I_mpa_m05: float,
    yield_mpa: float,
    elastic_modulus_gpa: float = 200.0,
) -> CTODResult:
    """
    CTOD from LEFM: δ = K²/(E' * σ_y)
    Plastic zone radius: r_p = (1/(2π)) * (K/σ_y)²
    """
    if yield_mpa <= 0 or elastic_modulus_gpa <= 0:
        raise InvalidInputError("Yield strength and modulus must be positive")

    E_prime = elastic_modulus_gpa * 1000  # plane stress: E' = E
    ctod_m = K_I_mpa_m05 ** 2 / (E_prime * yield_mpa)
    ctod_mm = ctod_m * 1000.0
    r_p_m = (1.0 / (2.0 * math.pi)) * (K_I_mpa_m05 / yield_mpa) ** 2
    r_p_mm = r_p_m * 1000.0

    return CTODResult(
        ctod_mm=round(ctod_mm, 6),
        plastic_zone_mm=round(r_p_mm, 4),
        K_I_mpa_m05=K_I_mpa_m05,
        yield_mpa=yield_mpa,
    )


def fad_assessment_lefm(
    K_I_mpa_m05: float,
    K_Ic_mpa_m05: float,
    applied_stress_mpa: float,
    yield_mpa: float,
    tensile_mpa: float,
) -> FADResult:
    """
    BS 7910 Level 1 FAD assessment.
    Kr = K_I / K_Ic
    Lr = σ_applied / σ_ref  where σ_ref = (σ_y + σ_u)/2
    """
    if K_Ic_mpa_m05 <= 0:
        raise InvalidInputError("K_Ic must be positive")

    Kr = K_I_mpa_m05 / K_Ic_mpa_m05
    sigma_ref = (yield_mpa + tensile_mpa) / 2.0
    Lr = applied_stress_mpa / yield_mpa

    # FAD Level 1 limit line: Kr_lim = (1-0.14*Lr^2)*(0.3+0.7*exp(-0.65*Lr^6))
    Kr_lim = (1 - 0.14 * Lr ** 2) * (0.3 + 0.7 * math.exp(-0.65 * Lr ** 6))

    passed = Kr <= Kr_lim
    margin = (Kr_lim - Kr) / Kr_lim if Kr_lim > 0 else 0.0

    return FADResult(
        Lr=round(Lr, 4),
        Kr=round(Kr, 4),
        Kr_limit=round(Kr_lim, 4),
        passed=passed,
        margin=round(margin, 4),
    )
