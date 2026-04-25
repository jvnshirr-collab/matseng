"""
Room-temperature mechanical and thermal property calculations.
von Mises, Tresca, ASME allowable stress, resilience, toughness.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import CalculationError, InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class MechanicalResult:
    yield_mpa: float
    tensile_mpa: float
    elastic_modulus_gpa: float
    poisson_ratio: float
    von_mises_limit_mpa: float
    tresca_limit_mpa: float
    asme_allowable_mpa: float
    resilience_mj_m3: float   # MJ/m³ = MPa (σ²/2E)
    toughness_approx_mj_m3: float


@dataclass
class ThermalResult:
    conductivity_w_mk: float
    expansion_per_c: float
    specific_heat_j_kgk: float
    thermal_diffusivity_m2_s: float


@dataclass
class InterpolatedProperty:
    temperature_c: float
    value: float
    property_name: str
    interpolated: bool


class MechanicalPropertyCalc:
    """Calculate derived mechanical properties from basic inputs."""

    def calculate(
        self,
        yield_mpa: float,
        tensile_mpa: float,
        elastic_modulus_gpa: float = 200.0,
        poisson_ratio: float = 0.3,
        elongation_pct: float = 20.0,
    ) -> MechanicalResult:
        if yield_mpa <= 0 or tensile_mpa <= 0:
            raise InvalidInputError("Yield and tensile strengths must be positive")
        if yield_mpa > tensile_mpa:
            raise InvalidInputError(
                f"Yield ({yield_mpa}) must not exceed tensile ({tensile_mpa})"
            )

        E = elastic_modulus_gpa * 1000  # MPa

        von_mises_limit = yield_mpa / math.sqrt(3)
        tresca_limit = yield_mpa / 2.0
        asme_allowable = tensile_mpa / 3.0

        # Modulus of resilience = σ_y² / (2E)  [MJ/m³ = MPa]
        resilience = (yield_mpa ** 2) / (2.0 * E)

        # Approximate toughness = area under stress-strain curve
        toughness = ((yield_mpa + tensile_mpa) / 2.0) * (elongation_pct / 100.0)

        log.debug(
            "Mechanical calc complete",
            yield_mpa=yield_mpa,
            tensile_mpa=tensile_mpa,
        )
        return MechanicalResult(
            yield_mpa=yield_mpa,
            tensile_mpa=tensile_mpa,
            elastic_modulus_gpa=elastic_modulus_gpa,
            poisson_ratio=poisson_ratio,
            von_mises_limit_mpa=round(von_mises_limit, 2),
            tresca_limit_mpa=round(tresca_limit, 2),
            asme_allowable_mpa=round(asme_allowable, 2),
            resilience_mj_m3=round(resilience, 6),
            toughness_approx_mj_m3=round(toughness, 2),
        )


class ThermalPropertyCalc:
    """Compute thermal diffusivity from conductivity, density, specific heat."""

    def calculate(
        self,
        conductivity_w_mk: float,
        expansion_per_c: float,
        specific_heat_j_kgk: float,
        density_kg_m3: float = 7850.0,
    ) -> ThermalResult:
        if any(v <= 0 for v in [conductivity_w_mk, specific_heat_j_kgk, density_kg_m3]):
            raise InvalidInputError(
                "Conductivity, specific heat, and density must be positive"
            )

        diffusivity = conductivity_w_mk / (density_kg_m3 * specific_heat_j_kgk)

        return ThermalResult(
            conductivity_w_mk=conductivity_w_mk,
            expansion_per_c=expansion_per_c,
            specific_heat_j_kgk=specific_heat_j_kgk,
            thermal_diffusivity_m2_s=round(diffusivity, 12),
        )


class PropertyInterpolator:
    """Linear interpolation of temperature-dependent properties."""

    def interpolate(
        self,
        temperatures: list[float],
        values: list[float],
        target_temp: float,
        property_name: str = "property",
    ) -> InterpolatedProperty:
        if len(temperatures) != len(values) or len(temperatures) < 2:
            raise InvalidInputError(
                "Need at least 2 data points for interpolation"
            )

        pairs = sorted(zip(temperatures, values))
        temps = [p[0] for p in pairs]
        vals = [p[1] for p in pairs]

        # Exact match
        if target_temp in temps:
            idx = temps.index(target_temp)
            return InterpolatedProperty(target_temp, vals[idx], property_name, False)

        # Extrapolation warning
        if target_temp < temps[0] or target_temp > temps[-1]:
            log.warning(
                "Extrapolating outside data range",
                target=target_temp,
                min_t=temps[0],
                max_t=temps[-1],
            )

        # Linear interpolation / extrapolation
        for i in range(len(temps) - 1):
            if temps[i] <= target_temp <= temps[i + 1]:
                frac = (target_temp - temps[i]) / (temps[i + 1] - temps[i])
                val = vals[i] + frac * (vals[i + 1] - vals[i])
                return InterpolatedProperty(target_temp, round(val, 4), property_name, True)

        # Past last point — extrapolate from last segment
        frac = (target_temp - temps[-2]) / (temps[-1] - temps[-2])
        val = vals[-2] + frac * (vals[-1] - vals[-2])
        return InterpolatedProperty(target_temp, round(val, 4), property_name, True)
