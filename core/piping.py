"""
ASME B31.3 piping calculations: wall thickness, SIF, thermal expansion.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class PipeWallResult:
    required_thickness_mm: float
    mawp_mpa: float
    od_mm: float
    allowable_stress_mpa: float
    nominal_thickness_mm: Optional[float]
    schedule: Optional[str]


@dataclass
class SIFResult:
    in_plane_sif: float
    out_plane_sif: float
    fitting_type: str
    flexibility_factor: float


@dataclass
class ThermalExpansionResult:
    delta_length_mm: float
    thermal_force_n: float
    thermal_stress_mpa: float
    delta_temp_c: float


NPS_SCHEDULES: dict[str, dict[str, tuple[float, float]]] = {
    "NPS_1":  {"Sch40": (33.4, 3.38), "Sch80": (33.4, 4.55), "Sch160": (33.4, 6.35)},
    "NPS_2":  {"Sch40": (60.3, 3.91), "Sch80": (60.3, 5.54), "Sch160": (60.3, 8.74)},
    "NPS_3":  {"Sch40": (88.9, 5.49), "Sch80": (88.9, 7.62), "Sch160": (88.9, 11.13)},
    "NPS_4":  {"Sch40": (114.3, 6.02), "Sch80": (114.3, 8.56), "Sch160": (114.3, 13.49)},
    "NPS_6":  {"Sch40": (168.3, 7.11), "Sch80": (168.3, 10.97), "Sch160": (168.3, 18.26)},
    "NPS_8":  {"Sch40": (219.1, 8.18), "Sch80": (219.1, 12.70), "Sch160": (219.1, 23.01)},
    "NPS_10": {"Sch40": (273.1, 9.27), "Sch80": (273.1, 15.09), "Sch160": (273.1, 28.58)},
    "NPS_12": {"Sch40": (323.9, 9.53), "Sch80": (323.9, 17.48), "Sch160": (323.9, 33.32)},
    "NPS_14": {"Sch40": (355.6, 9.53), "Sch80": (355.6, 19.05)},
    "NPS_16": {"Sch40": (406.4, 9.53), "Sch80": (406.4, 21.44)},
    "NPS_18": {"Sch40": (457.2, 9.53), "Sch80": (457.2, 23.83)},
    "NPS_20": {"Sch40": (508.0, 9.53), "Sch80": (508.0, 26.19)},
    "NPS_24": {"Sch40": (609.6, 9.53), "Sch80": (609.6, 30.96)},
}


def pipe_wall_thickness(
    design_pressure_mpa: float,
    od_mm: float,
    allowable_stress_mpa: float,
    quality_factor: float = 1.0,
    corrosion_allowance_mm: float = 0.0,
    mill_tolerance_pct: float = 12.5,
    nominal_thickness_mm: Optional[float] = None,
) -> PipeWallResult:
    """ASME B31.3 Clause 304.1.2: t = P*D / (2*(SE + P*Y))"""
    if design_pressure_mpa <= 0 or od_mm <= 0 or allowable_stress_mpa <= 0:
        raise InvalidInputError("Pressure, OD, and allowable stress must be positive")

    Y = 0.4
    SE = allowable_stress_mpa * quality_factor
    t_min = design_pressure_mpa * od_mm / (2 * (SE + design_pressure_mpa * Y))
    t_ca = t_min + corrosion_allowance_mm
    t_req = t_ca / (1 - mill_tolerance_pct / 100)

    if nominal_thickness_mm:
        t_net = nominal_thickness_mm * (1 - mill_tolerance_pct / 100) - corrosion_allowance_mm
        mawp = 2 * SE * t_net / (od_mm - 2 * Y * t_net) if (od_mm - 2 * Y * t_net) > 0 else 0.0
    else:
        mawp = design_pressure_mpa

    schedule = None
    if nominal_thickness_mm is None:
        for nps, schedules in NPS_SCHEDULES.items():
            for sch, (sch_od, sch_t) in schedules.items():
                if abs(sch_od - od_mm) < 1.0 and sch_t >= t_req:
                    schedule = f"{nps} {sch}"
                    nominal_thickness_mm = sch_t
                    break
            if schedule:
                break

    return PipeWallResult(
        required_thickness_mm=round(t_req, 3), mawp_mpa=round(mawp, 4),
        od_mm=od_mm, allowable_stress_mpa=allowable_stress_mpa,
        nominal_thickness_mm=nominal_thickness_mm, schedule=schedule)


def stress_intensification_factor(
    od_mm: float, wall_mm: float,
    bend_radius_mm: Optional[float] = None,
    fitting_type: str = "butt_weld_elbow",
) -> SIFResult:
    """SIF per ASME B31.3 Appendix D."""
    h = wall_mm * bend_radius_mm / od_mm ** 2 if bend_radius_mm else 1.0

    if fitting_type in ("butt_weld_elbow", "elbow"):
        flexibility = 1.65 / h if h > 0 else 1.0
        i_inplane = 0.9 / h ** (2 / 3) if h > 0 else 1.5
        i_outplane = 0.75 / h ** (2 / 3) if h > 0 else 1.5
    elif fitting_type == "tee":
        flexibility = 1.0
        r_m = od_mm / 2 - wall_mm / 2
        i_inplane = 0.9 / (wall_mm / r_m) ** (2 / 3) if wall_mm > 0 else 2.0
        i_outplane = 0.75 * i_inplane
    else:
        flexibility = 1.0
        i_inplane = 1.0
        i_outplane = 1.0

    return SIFResult(
        in_plane_sif=round(max(1.0, i_inplane), 3),
        out_plane_sif=round(max(1.0, i_outplane), 3),
        fitting_type=fitting_type, flexibility_factor=round(flexibility, 3))


def thermal_expansion(
    length_mm: float, delta_temp_c: float,
    alpha_per_c: float = 12e-6,
    elastic_modulus_gpa: float = 200.0,
    cross_section_mm2: float = 100.0,
    fixed_ends: bool = True,
) -> ThermalExpansionResult:
    """Free: dL = L*a*dT. Constrained: sigma = E*a*dT."""
    delta_L = length_mm * alpha_per_c * delta_temp_c
    E_mpa = elastic_modulus_gpa * 1000
    if fixed_ends:
        stress = E_mpa * alpha_per_c * delta_temp_c
        force = stress * cross_section_mm2
    else:
        stress = 0.0
        force = 0.0

    return ThermalExpansionResult(
        delta_length_mm=round(delta_L, 4), thermal_force_n=round(force, 0),
        thermal_stress_mpa=round(stress, 2), delta_temp_c=delta_temp_c)
