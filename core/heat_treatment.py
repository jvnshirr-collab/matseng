"""
Heat treatment calculations: Ms temperature, Jominy, CCT, tempering.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class MsResult:
    ms_temp_c: float
    formula: str
    expected_microstructure: str


@dataclass
class JominyPoint:
    distance_mm: float
    hardness_hrc: float


@dataclass
class TemperingResult:
    tempered_hardness_hrc: float
    tempered_yield_mpa: float
    tempered_tensile_mpa: float
    tempering_temp_c: float


@dataclass
class CCTRegion:
    cooling_rate_c_s: float
    primary_microstructure: str
    hardness_hrc: float


def ms_temperature(
    C: float, Mn: float = 0, Cr: float = 0, Ni: float = 0,
    Mo: float = 0, Si: float = 0, formula: str = "Andrews",
) -> MsResult:
    """
    Martensite start temperature.
    Andrews (1965): Ms = 539 - 423C - 30.4Mn - 17.7Ni - 12.1Cr - 7.5Mo
    Ishida: Ms = 550 - 361C - 39Mn - 35V - 20Cr - 17Ni - 10Cu - 5Mo + 15Co + 30Al
    """
    if C < 0:
        raise InvalidInputError("Carbon must be non-negative")

    if formula == "Andrews":
        ms = 539 - 423 * C - 30.4 * Mn - 17.7 * Ni - 12.1 * Cr - 7.5 * Mo
    elif formula == "Ishida":
        ms = 550 - 361 * C - 39 * Mn - 35 * 0 - 20 * Cr - 17 * Ni - 10 * 0 - 5 * Mo
    elif formula == "Barbier":
        ms = 565 - 600 * (1 - math.exp(-0.96 * C)) - 31 * Mn - 13 * Cr - 10 * Mo - 18 * Ni
    else:
        raise InvalidInputError(f"Unknown formula '{formula}'. Use: Andrews, Ishida, Barbier")

    if ms > 700:
        struct = "Austenite (Ms too high — composition not martensitic)"
    elif ms > 300:
        struct = "Lath martensite (dominant)"
    elif ms > 150:
        struct = "Mixed lath + plate martensite"
    elif ms > 0:
        struct = "Plate martensite (dominant)"
    else:
        struct = "Retained austenite likely — Ms below RT"

    return MsResult(ms_temp_c=round(ms, 1), formula=formula, expected_microstructure=struct)


class JominyCurve:
    """
    Simplified Jominy hardenability curve from hardenability parameters.
    """

    def __init__(self, quenched_hardness_hrc: float, CE: float):
        """
        quenched_hardness_hrc: surface hardness at J=0 (fully quenched)
        CE: carbon equivalent (affects hardenability)
        """
        self.H0 = quenched_hardness_hrc
        self.CE = CE

    def hardness_at(self, distance_mm: float) -> JominyPoint:
        """Hardness at distance from quenched end (1/16 in increments)."""
        # Simplified exponential decay
        decay = math.exp(-0.05 * distance_mm / self.CE) if self.CE > 0 else 0
        H = self.H0 * decay + 20 * (1 - decay)  # approaches ~20 HRC at infinite distance
        H = max(20.0, min(self.H0, H))
        return JominyPoint(distance_mm=distance_mm, hardness_hrc=round(H, 1))

    def get_curve(self, distances_mm: Optional[list[float]] = None) -> list[JominyPoint]:
        if distances_mm is None:
            distances_mm = [1.5, 3, 5, 7, 10, 13, 16, 20, 25, 30, 40, 50]
        return [self.hardness_at(d) for d in distances_mm]


def tempering_response(
    as_quenched_hrc: float,
    tempering_temp_c: float,
    carbon_pct: float,
) -> TemperingResult:
    """
    Estimate tempered hardness using Hollomon-Jaffe parameter.
    P = T(K) * (C + log10(t))  at t=1h → simplified
    """
    if tempering_temp_c < 100 or tempering_temp_c > 750:
        raise InvalidInputError("Tempering temperature must be 100–750°C")

    # Empirical: HRC drop ≈ 0.04 * (T - 150) for each 10°C above 150
    drop = max(0.0, 0.035 * (tempering_temp_c - 150))
    tempered_hrc = max(20.0, as_quenched_hrc - drop)

    # Convert HRC to approximate MPa: σ_y ≈ 3.3 * HV, HV ≈ from HRC
    hv_approx = 5.97 * tempered_hrc ** 2 - 13 * tempered_hrc + 651 if tempered_hrc > 20 else 200
    yield_mpa = 3.0 * hv_approx  # rough approximation
    tensile_mpa = yield_mpa * 1.15

    return TemperingResult(
        tempered_hardness_hrc=round(tempered_hrc, 1),
        tempered_yield_mpa=round(yield_mpa, 0),
        tempered_tensile_mpa=round(tensile_mpa, 0),
        tempering_temp_c=tempering_temp_c,
    )


def cct_microstructure(cooling_rate_c_s: float, CE: float) -> CCTRegion:
    """
    Simplified CCT: predict microstructure from cooling rate and CE.
    """
    if cooling_rate_c_s <= 0:
        raise InvalidInputError("Cooling rate must be positive")

    critical_bainite = 1.0 / (CE * 10)
    critical_martensite = 10.0 / (CE * 5)

    if cooling_rate_c_s > critical_martensite:
        struct = "Martensite"
        hrc = min(65, 20 + 50 * CE)
    elif cooling_rate_c_s > critical_bainite:
        struct = "Bainite"
        hrc = min(50, 15 + 35 * CE)
    elif cooling_rate_c_s > 0.01:
        struct = "Ferrite + Pearlite"
        hrc = min(30, 10 + 20 * CE)
    else:
        struct = "Ferrite + Coarse Pearlite (slow cool)"
        hrc = max(10, 8 + 15 * CE)

    return CCTRegion(
        cooling_rate_c_s=cooling_rate_c_s,
        primary_microstructure=struct,
        hardness_hrc=round(hrc, 1),
    )
