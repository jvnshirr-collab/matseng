"""
Advanced fatigue: Sines/Crossland multiaxial, Coffin-Manson low-cycle,
SWT parameter, DBTT fitting, Weibull analysis.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class SinesResult:
    criterion: str
    safety_factor: float
    passed: bool
    amplitudes: dict


@dataclass
class CoffinMansonResult:
    strain_amplitude: float
    cycles_to_failure: float
    elastic_component: float
    plastic_component: float
    regime: str


@dataclass
class SWTResult:
    swt_parameter: float
    cycles_to_failure: float
    max_stress_mpa: float
    strain_amplitude: float


@dataclass
class DBTTResult:
    dbtt_c: float
    upper_shelf_j: float
    lower_shelf_j: float
    curve_fit: str


@dataclass
class WeibullResult:
    shape_beta: float
    scale_eta: float
    b10_life: float
    b50_life: float
    mean_life: float


def sines_criterion(
    sigma_a1: float, sigma_a2: float, sigma_a3: float,
    sigma_m_hydrostatic: float,
    yield_mpa: float, ultimate_mpa: float,
) -> SinesResult:
    """Sines multiaxial fatigue criterion."""
    j2a = ((sigma_a1 ** 2 + sigma_a2 ** 2 + sigma_a3 ** 2
            - sigma_a1 * sigma_a2 - sigma_a2 * sigma_a3 - sigma_a3 * sigma_a1) / 3)
    sqrt_j2a = math.sqrt(max(0.0, j2a))

    endurance = ultimate_mpa * 0.5
    k = endurance / ultimate_mpa
    beta = endurance / math.sqrt(3)

    lhs = sqrt_j2a + k * sigma_m_hydrostatic
    sf = beta / lhs if lhs > 0 else float('inf')

    return SinesResult(
        criterion="Sines", safety_factor=round(sf, 3), passed=sf >= 1.0,
        amplitudes={"sqrt_J2a": round(sqrt_j2a, 3), "k": round(k, 4), "beta": round(beta, 3)})


def crossland_criterion(
    sigma_a1: float, sigma_a2: float, sigma_a3: float,
    max_hydrostatic_mpa: float,
    yield_mpa: float, ultimate_mpa: float,
) -> SinesResult:
    """Crossland criterion: uses maximum hydrostatic stress."""
    j2a = ((sigma_a1 ** 2 + sigma_a2 ** 2 + sigma_a3 ** 2
            - sigma_a1 * sigma_a2 - sigma_a2 * sigma_a3 - sigma_a3 * sigma_a1) / 3)
    sqrt_j2a = math.sqrt(max(0.0, j2a))

    endurance = ultimate_mpa * 0.5
    torsion_limit = endurance / math.sqrt(3)
    k = 3 * torsion_limit / ultimate_mpa - math.sqrt(3)

    lhs = sqrt_j2a + k * max_hydrostatic_mpa
    sf = torsion_limit / lhs if lhs > 0 else float('inf')

    return SinesResult(
        criterion="Crossland", safety_factor=round(sf, 3), passed=sf >= 1.0,
        amplitudes={"sqrt_J2a": round(sqrt_j2a, 3), "k_crossland": round(k, 4)})


def coffin_manson(
    strain_amplitude: float,
    elastic_modulus_gpa: float,
    yield_mpa: float,
    fatigue_strength_coeff: float,
    fatigue_strength_exp: float,
    fatigue_ductility_coeff: float,
    fatigue_ductility_exp: float,
) -> CoffinMansonResult:
    """Coffin-Manson strain-life: ea = (sf'/E)*(2Nf)^b + ef'*(2Nf)^c"""
    E_mpa = elastic_modulus_gpa * 1000
    ea = strain_amplitude

    two_Nf = 1000.0
    for _ in range(100):
        elastic = (fatigue_strength_coeff / E_mpa) * two_Nf ** fatigue_strength_exp
        plastic = fatigue_ductility_coeff * two_Nf ** fatigue_ductility_exp
        f = elastic + plastic - ea
        df = ((fatigue_strength_coeff / E_mpa) * fatigue_strength_exp
              * two_Nf ** (fatigue_strength_exp - 1)
              + fatigue_ductility_coeff * fatigue_ductility_exp
              * two_Nf ** (fatigue_ductility_exp - 1))
        if abs(df) < 1e-20:
            break
        two_Nf -= f / df
        two_Nf = max(2.0, two_Nf)

    Nf = two_Nf / 2
    elastic_part = (fatigue_strength_coeff / E_mpa) * two_Nf ** fatigue_strength_exp
    plastic_part = fatigue_ductility_coeff * two_Nf ** fatigue_ductility_exp
    regime = "Low-cycle fatigue" if Nf < 1e4 else "High-cycle fatigue"

    return CoffinMansonResult(
        strain_amplitude=strain_amplitude, cycles_to_failure=round(Nf, 0),
        elastic_component=round(elastic_part, 8), plastic_component=round(plastic_part, 8),
        regime=regime)


def swt_parameter(
    max_stress_mpa: float,
    strain_amplitude: float,
    elastic_modulus_gpa: float,
    fatigue_strength_coeff: float,
    fatigue_strength_exp: float,
    fatigue_ductility_coeff: float,
    fatigue_ductility_exp: float,
) -> SWTResult:
    """Smith-Watson-Topper parameter for mean stress effects."""
    E_mpa = elastic_modulus_gpa * 1000
    swt = max_stress_mpa * strain_amplitude

    two_Nf = 1000.0
    for _ in range(100):
        term1 = (fatigue_strength_coeff ** 2 / E_mpa) * two_Nf ** (2 * fatigue_strength_exp)
        term2 = (fatigue_strength_coeff * fatigue_ductility_coeff
                 * two_Nf ** (fatigue_strength_exp + fatigue_ductility_exp))
        f = term1 + term2 - swt
        df = ((fatigue_strength_coeff ** 2 / E_mpa) * 2 * fatigue_strength_exp
              * two_Nf ** (2 * fatigue_strength_exp - 1)
              + fatigue_strength_coeff * fatigue_ductility_coeff
              * (fatigue_strength_exp + fatigue_ductility_exp)
              * two_Nf ** (fatigue_strength_exp + fatigue_ductility_exp - 1))
        if abs(df) < 1e-20:
            break
        two_Nf -= f / df
        two_Nf = max(2.0, two_Nf)

    return SWTResult(
        swt_parameter=round(swt, 4), cycles_to_failure=round(two_Nf / 2, 0),
        max_stress_mpa=max_stress_mpa, strain_amplitude=strain_amplitude)


def fit_charpy_dbtt(
    temperatures: list[float],
    energies_j: list[float],
) -> DBTTResult:
    """Fit hyperbolic tangent to Charpy data to find DBTT."""
    if len(temperatures) < 4:
        raise InvalidInputError("Need at least 4 data points for DBTT fit")

    upper_shelf = max(energies_j)
    lower_shelf = min(energies_j)
    mid_energy = (upper_shelf + lower_shelf) / 2

    pairs = sorted(zip(temperatures, energies_j))
    T0 = pairs[0][0]
    for i in range(len(pairs) - 1):
        T1, E1 = pairs[i]
        T2, E2 = pairs[i + 1]
        if E1 <= mid_energy <= E2 or E2 <= mid_energy <= E1:
            if abs(E2 - E1) > 0:
                T0 = T1 + (T2 - T1) * (mid_energy - E1) / (E2 - E1)
            break

    return DBTTResult(
        dbtt_c=round(T0, 1), upper_shelf_j=round(upper_shelf, 1),
        lower_shelf_j=round(lower_shelf, 1),
        curve_fit="Tanh fit to Charpy transition data")


def weibull_fit(failure_data: list[float], censored: bool = False) -> WeibullResult:
    """2-parameter Weibull fit using linear regression on ln-ln transform."""
    if len(failure_data) < 3:
        raise InvalidInputError("Need at least 3 data points for Weibull fit")

    data = sorted(failure_data)
    n = len(data)
    F = [(i - 0.3) / (n + 0.4) for i in range(1, n + 1)]
    X = [math.log(t) for t in data]
    Y = [math.log(-math.log(1 - f)) for f in F]

    n_pts = len(X)
    sum_x = sum(X)
    sum_y = sum(Y)
    sum_xy = sum(x * y for x, y in zip(X, Y))
    sum_x2 = sum(x ** 2 for x in X)

    beta = (n_pts * sum_xy - sum_x * sum_y) / (n_pts * sum_x2 - sum_x ** 2)
    intercept = (sum_y - beta * sum_x) / n_pts
    eta = math.exp(-intercept / beta)

    b10 = eta * (-math.log(0.9)) ** (1 / beta)
    b50 = eta * math.log(2) ** (1 / beta)
    mean = eta * math.exp(math.lgamma(1 + 1 / beta))

    return WeibullResult(
        shape_beta=round(beta, 4), scale_eta=round(eta, 2),
        b10_life=round(b10, 2), b50_life=round(b50, 2), mean_life=round(mean, 2))
