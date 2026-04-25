"""
Sour service assessment per NACE MR0175 / ISO 15156-2/-3.
"""
from __future__ import annotations
from dataclasses import dataclass

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class SourEnvironment:
    h2s_partial_pressure_kpa: float
    total_pressure_bar: float
    temperature_c: float
    ph: float = 7.0
    chlorides_ppm: float = 0.0


@dataclass
class SourResult:
    acceptable: bool
    material_uns: str
    failures: list[str]
    warnings: list[str]
    h2s_pp_kpa: float
    temperature_c: float
    hardness_hv: float
    notes: str


def check_sour_service_carbon_steel(
    uns: str,
    hardness_hv: float,
    environment: SourEnvironment,
) -> SourResult:
    """ISO 15156-2 carbon/low-alloy steel sour service limits."""
    failures: list[str] = []
    warnings: list[str] = []
    notes_parts: list[str] = []

    h2s_pp = environment.h2s_partial_pressure_kpa
    temp = environment.temperature_c

    if h2s_pp < 0.3:
        return SourResult(
            acceptable=True, material_uns=uns, failures=[], warnings=[],
            h2s_pp_kpa=h2s_pp, temperature_c=temp, hardness_hv=hardness_hv,
            notes="Below sour service H2S threshold (< 0.3 kPa)")

    if hardness_hv > 250:
        failures.append(
            f"Hardness {hardness_hv} HV exceeds 250 HV limit (ISO 15156-2 Table 1)")

    if temp > 80:
        warnings.append(
            f"Temperature {temp}°C > 80°C: SSC risk reduced but HIC risk remains")

    if h2s_pp > 100:
        warnings.append(
            f"H2S partial pressure {h2s_pp} kPa is very high — consider SSCC and HIC testing")

    notes_parts.append("ISO 15156-2 carbon steel assessment")
    notes_parts.append(f"H2S pp={h2s_pp} kPa, T={temp}°C, HV={hardness_hv}")

    return SourResult(
        acceptable=len(failures) == 0, material_uns=uns,
        failures=failures, warnings=warnings,
        h2s_pp_kpa=h2s_pp, temperature_c=temp, hardness_hv=hardness_hv,
        notes="; ".join(notes_parts))


_CRA_LIMITS: dict[str, dict] = {
    "S31603": {"max_temp_c": 60, "max_chlorides_ppm": 50000,
               "max_h2s_pp_kpa": 20,
               "notes": "ISO 15156-3 Table A.2: 316L limited to 60°C in sour service"},
    "S30400": {"max_temp_c": 60, "max_chlorides_ppm": 50000,
               "max_h2s_pp_kpa": 10,
               "notes": "304 SS limited to 60°C in sour service"},
    "S32205": {"max_temp_c": 232, "max_chlorides_ppm": 200000,
               "max_h2s_pp_kpa": 200,
               "notes": "2205 Duplex: excellent sour service resistance"},
    "S32750": {"max_temp_c": 232, "max_chlorides_ppm": 600000,
               "max_h2s_pp_kpa": 1000,
               "notes": "SAF 2507 Super Duplex: excellent sour resistance"},
    "N06625": {"max_temp_c": 232, "max_chlorides_ppm": 600000,
               "max_h2s_pp_kpa": 2000,
               "notes": "IN-625: excellent sour and chloride resistance"},
    "N10276": {"max_temp_c": 232, "max_chlorides_ppm": 600000,
               "max_h2s_pp_kpa": 3000,
               "notes": "Hastelloy C-276: highest sour service resistance"},
    "N06022": {"max_temp_c": 232, "max_chlorides_ppm": 600000,
               "max_h2s_pp_kpa": 2500,
               "notes": "Hastelloy C-22: excellent sour resistance"},
    "S17400": {"max_temp_c": 60, "max_chlorides_ppm": 50000,
               "max_h2s_pp_kpa": 5,
               "notes": "17-4 PH: limited sour service applicability"},
    "N08825": {"max_temp_c": 232, "max_chlorides_ppm": 200000,
               "max_h2s_pp_kpa": 500,
               "notes": "Incoloy 825: good sour service resistance"},
}


def check_sour_service_cra(
    uns: str,
    hardness_hv: float,
    environment: SourEnvironment,
) -> SourResult:
    """ISO 15156-3 CRA sour service limits."""
    u = uns.upper()
    failures: list[str] = []
    warnings: list[str] = []

    limits = _CRA_LIMITS.get(u)
    if limits is None:
        return SourResult(
            acceptable=False, material_uns=u,
            failures=["No data — cannot confirm sour acceptability"],
            warnings=[f"No ISO 15156-3 specific limits found for {u}"],
            h2s_pp_kpa=environment.h2s_partial_pressure_kpa,
            temperature_c=environment.temperature_c,
            hardness_hv=hardness_hv,
            notes=f"No ISO 15156-3 data for {u}")

    temp = environment.temperature_c
    h2s_pp = environment.h2s_partial_pressure_kpa
    chlorides = environment.chlorides_ppm

    if temp > limits["max_temp_c"]:
        failures.append(
            f"Temperature {temp}°C > {limits['max_temp_c']}°C limit for {u} (ISO 15156-3)")

    if h2s_pp > limits["max_h2s_pp_kpa"]:
        failures.append(
            f"H2S pp {h2s_pp} kPa > {limits['max_h2s_pp_kpa']} kPa limit for {u}")

    if chlorides > limits["max_chlorides_ppm"]:
        failures.append(
            f"Chlorides {chlorides} ppm > {limits['max_chlorides_ppm']} ppm limit")

    log.info("CRA sour service check", uns=u, temp=temp, h2s=h2s_pp,
             passed=len(failures) == 0)
    return SourResult(
        acceptable=len(failures) == 0, material_uns=u,
        failures=failures, warnings=warnings,
        h2s_pp_kpa=h2s_pp, temperature_c=temp, hardness_hv=hardness_hv,
        notes=limits["notes"])
