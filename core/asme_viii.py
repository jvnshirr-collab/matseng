"""
ASME VIII Division 1 pressure vessel calculations.
UG-27 shell, UG-32 heads, UG-37 nozzle reinforcement, UG-99 hydro test.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import CalculationError, InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class ShellResult:
    required_thickness_mm: float
    mawp_mpa: float
    nominal_thickness_mm: Optional[float]
    inside_radius_mm: float
    allowable_stress_mpa: float
    joint_efficiency: float


@dataclass
class HeadResult:
    head_type: str
    required_thickness_mm: float
    mawp_mpa: float
    inside_diameter_mm: float
    allowable_stress_mpa: float


@dataclass
class NozzleResult:
    reinforcement_area_required_mm2: float
    reinforcement_area_available_mm2: float
    adequate: bool
    nozzle_diameter_mm: float


@dataclass
class HydroTestResult:
    test_pressure_mpa: float
    test_pressure_psi: float
    design_pressure_mpa: float
    factor: float


def cylindrical_shell(
    design_pressure_mpa: float,
    inside_radius_mm: float,
    allowable_stress_mpa: float,
    joint_efficiency: float = 1.0,
    corrosion_allowance_mm: float = 0.0,
    nominal_thickness_mm: Optional[float] = None,
) -> ShellResult:
    """
    UG-27(c)(1): t = PR / (SE - 0.6P)
    """
    P = design_pressure_mpa
    R = inside_radius_mm
    S = allowable_stress_mpa
    E = joint_efficiency

    if P <= 0 or R <= 0 or S <= 0:
        raise InvalidInputError("Pressure, radius, and allowable stress must be positive")
    if E <= 0 or E > 1.0:
        raise InvalidInputError("Joint efficiency must be 0 < E ≤ 1")

    denom = S * E - 0.6 * P
    if denom <= 0:
        raise CalculationError("S*E - 0.6*P ≤ 0: pressure exceeds design limit")

    t_required = P * R / denom + corrosion_allowance_mm

    # MAWP from nominal thickness (if given)
    if nominal_thickness_mm:
        t_net = nominal_thickness_mm - corrosion_allowance_mm
        mawp = S * E * t_net / (R + 0.6 * t_net)
    else:
        mawp = P  # just designed for P

    log.debug(
        "ASME VIII shell calc",
        pressure_mpa=P,
        radius_mm=R,
        t_required_mm=round(t_required, 3),
    )
    return ShellResult(
        required_thickness_mm=round(t_required, 3),
        mawp_mpa=round(mawp, 4),
        nominal_thickness_mm=nominal_thickness_mm,
        inside_radius_mm=R,
        allowable_stress_mpa=S,
        joint_efficiency=E,
    )


def spherical_shell(
    design_pressure_mpa: float,
    inside_radius_mm: float,
    allowable_stress_mpa: float,
    joint_efficiency: float = 1.0,
    corrosion_allowance_mm: float = 0.0,
) -> ShellResult:
    """
    UG-27(d): t = PR / (2SE - 0.2P)
    """
    P = design_pressure_mpa
    R = inside_radius_mm
    S = allowable_stress_mpa
    E = joint_efficiency

    if P <= 0 or R <= 0 or S <= 0:
        raise InvalidInputError("Pressure, radius, and allowable stress must be positive")

    denom = 2 * S * E - 0.2 * P
    if denom <= 0:
        raise CalculationError("2SE - 0.2P ≤ 0")

    t_required = P * R / denom + corrosion_allowance_mm
    mawp = 2 * S * E * (t_required - corrosion_allowance_mm) / (R + 0.2 * (t_required - corrosion_allowance_mm))

    return ShellResult(
        required_thickness_mm=round(t_required, 3),
        mawp_mpa=round(mawp, 4),
        nominal_thickness_mm=None,
        inside_radius_mm=R,
        allowable_stress_mpa=S,
        joint_efficiency=E,
    )


def ellipsoidal_head(
    design_pressure_mpa: float,
    inside_diameter_mm: float,
    allowable_stress_mpa: float,
    joint_efficiency: float = 1.0,
    ratio: float = 2.0,  # major-to-minor axis ratio (2:1 standard)
    corrosion_allowance_mm: float = 0.0,
) -> HeadResult:
    """
    UG-32(d): t = PD / (2SE - 0.2P) for 2:1 ellipsoidal
    """
    P = design_pressure_mpa
    D = inside_diameter_mm
    S = allowable_stress_mpa
    E = joint_efficiency

    if ratio == 2.0:
        # Standard 2:1 head
        t = P * D / (2 * S * E - 0.2 * P) + corrosion_allowance_mm
    else:
        K = (2 + ratio ** 2) / 6.0
        t = P * D * K / (2 * S * E - 0.2 * P) + corrosion_allowance_mm

    mawp = 2 * S * E * (t - corrosion_allowance_mm) / (D + 0.2 * (t - corrosion_allowance_mm))

    return HeadResult(
        head_type=f"Ellipsoidal ({ratio}:1)",
        required_thickness_mm=round(t, 3),
        mawp_mpa=round(mawp, 4),
        inside_diameter_mm=D,
        allowable_stress_mpa=S,
    )


def nozzle_reinforcement(
    shell_thickness_mm: float,
    nozzle_od_mm: float,
    nozzle_thickness_mm: float,
    design_pressure_mpa: float,
    allowable_stress_mpa: float,
    joint_efficiency: float = 1.0,
) -> NozzleResult:
    """
    UG-37 area replacement method.
    A_required = d * t_r  (for t_r from cylindrical shell formula)
    """
    d = nozzle_od_mm - 2 * nozzle_thickness_mm  # nozzle bore
    # Required shell thickness at nozzle location
    R = d / 2
    t_r = design_pressure_mpa * R / (allowable_stress_mpa * joint_efficiency - 0.6 * design_pressure_mpa)

    A_req = d * t_r

    # Available reinforcement from shell excess and nozzle wall
    t_excess = shell_thickness_mm - t_r
    A_shell = max(0.0, t_excess * d)  # excess shell metal
    A_nozzle = 2 * nozzle_thickness_mm * min(2.5 * shell_thickness_mm, 2.5 * nozzle_thickness_mm)

    A_avail = A_shell + A_nozzle

    return NozzleResult(
        reinforcement_area_required_mm2=round(A_req, 2),
        reinforcement_area_available_mm2=round(A_avail, 2),
        adequate=A_avail >= A_req,
        nozzle_diameter_mm=nozzle_od_mm,
    )


def hydro_test_pressure(
    design_pressure_mpa: float,
    factor: float = 1.3,
    test_type: str = "hydrostatic",
) -> HydroTestResult:
    """UG-99: test pressure = 1.3 * MAWP for hydrostatic."""
    if test_type == "pneumatic":
        factor = 1.1
    p_test = design_pressure_mpa * factor
    return HydroTestResult(
        test_pressure_mpa=round(p_test, 4),
        test_pressure_psi=round(p_test * 145.038, 1),
        design_pressure_mpa=design_pressure_mpa,
        factor=factor,
    )


# ── UG-28: External Pressure ─────────────────────────────────────────────────

@dataclass
class ExternalPressureResult:
    required_thickness_mm: float
    allowable_pressure_mpa: float
    L_over_Do: float
    Do_over_t: float
    geometric_factor_A: float
    elastic_modulus_gpa: float
    adequate: bool
    iterations: int
    notes: str


def external_pressure_cylinder(
    external_pressure_mpa: float,
    outside_diameter_mm: float,
    unsupported_length_mm: float,
    elastic_modulus_gpa: float = 200.0,
    yield_strength_mpa: float = 250.0,
    corrosion_allowance_mm: float = 0.0,
    t_initial_guess_mm: Optional[float] = None,
) -> ExternalPressureResult:
    """
    ASME VIII-1 UG-28(c): cylindrical shell under external pressure.
    Uses Windenburg-Trilling critical pressure with ASME safety factor of 3.0.
    Iterates thickness until P_allow >= P_external.
    """
    P = external_pressure_mpa
    Do = outside_diameter_mm
    L = unsupported_length_mm
    E = elastic_modulus_gpa * 1000  # MPa

    if P <= 0 or Do <= 0 or L <= 0:
        raise InvalidInputError("Pressure, OD, and length must be positive")

    t = t_initial_guess_mm if t_initial_guess_mm else Do / 100.0

    def _windenburg_p_critical(t_mm: float) -> float:
        """Windenburg-Trilling critical external pressure (MPa)."""
        Do_t = Do / t_mm
        L_Do = L / Do
        # Windenburg-Trilling formula — conservative for L/Do > 0.5
        denom = L_Do - 0.45 * (t_mm / Do) ** 0.5
        if denom <= 0:
            denom = 0.01
        p_cr = 2.42 * E * (t_mm / Do) ** 2.5 / denom
        return p_cr

    P_allow = 0.0
    iterations = 0
    max_iter = 50

    while iterations < max_iter:
        p_cr = _windenburg_p_critical(t)
        P_allow = p_cr / 3.0  # ASME safety factor
        if P_allow >= P:
            break
        t *= 1.05
        iterations += 1

    t_net = t
    t_required = t_net + corrosion_allowance_mm

    Do_t = Do / t_net
    L_Do = L / Do
    # Approximate geometric factor A from ASME Fig G
    A = 0.125 / (L_Do * (Do_t / 2))

    adequate = P_allow >= P

    return ExternalPressureResult(
        required_thickness_mm=round(t_required, 3),
        allowable_pressure_mpa=round(P_allow, 4),
        L_over_Do=round(L_Do, 3),
        Do_over_t=round(Do_t, 2),
        geometric_factor_A=round(A, 6),
        elastic_modulus_gpa=elastic_modulus_gpa,
        adequate=adequate,
        iterations=iterations,
        notes="UG-28(c) Windenburg-Trilling with ASME safety factor 3.0",
    )


def external_pressure_sphere(
    external_pressure_mpa: float,
    outside_radius_mm: float,
    elastic_modulus_gpa: float = 200.0,
    yield_strength_mpa: float = 250.0,
    corrosion_allowance_mm: float = 0.0,
) -> ExternalPressureResult:
    """
    ASME VIII-1 UG-28(d): spherical shell under external pressure.
    P_allow = 0.0833 * E * (t/Ro)^2  (elastic buckling with safety factor ~3)
    """
    P = external_pressure_mpa
    Ro = outside_radius_mm
    E_mpa = elastic_modulus_gpa * 1000

    if P <= 0 or Ro <= 0:
        raise InvalidInputError("Pressure and radius must be positive")

    # Required t from P_allow = B where B = 0.0625*E*(t/Ro)^2 (ASME elastic range)
    # Solve: P = 0.0625 * E * (t/Ro)^2  => t = Ro * sqrt(P / (0.0625*E))
    t_net = Ro * math.sqrt(P / (0.0625 * E_mpa))
    t_required = t_net + corrosion_allowance_mm

    P_allow = 0.0625 * E_mpa * (t_net / Ro) ** 2
    A = 0.125 * (t_net / Ro)

    return ExternalPressureResult(
        required_thickness_mm=round(t_required, 3),
        allowable_pressure_mpa=round(P_allow, 4),
        L_over_Do=0.0,
        Do_over_t=round(Ro / t_net, 2),
        geometric_factor_A=round(A, 6),
        elastic_modulus_gpa=elastic_modulus_gpa,
        adequate=True,
        iterations=1,
        notes="UG-28(d) spherical shell external pressure — elastic buckling",
    )


# ── UG-37 Complete Nozzle Reinforcement ──────────────────────────────────────

@dataclass
class NozzleFullResult:
    A_required_mm2: float
    A1_shell_mm2: float
    A2_nozzle_mm2: float
    A3_inward_mm2: float
    A5_pad_mm2: float
    A_total_mm2: float
    adequate: bool
    nozzle_bore_mm: float
    notes: str


def nozzle_reinforcement_full(
    shell_thickness_mm: float,
    shell_allowable_mpa: float,
    nozzle_od_mm: float,
    nozzle_thickness_mm: float,
    nozzle_allowable_mpa: float,
    design_pressure_mpa: float,
    joint_efficiency: float = 1.0,
    inward_projection_mm: float = 0.0,
    pad_thickness_mm: float = 0.0,
    pad_od_mm: float = 0.0,
) -> NozzleFullResult:
    """
    UG-37 complete area replacement method.
    A1 (shell excess) + A2 (nozzle wall) + A3 (inward nozzle) + A5 (reinforcing pad).
    """
    d = nozzle_od_mm - 2 * nozzle_thickness_mm  # nozzle bore

    # Required shell thickness at nozzle (UG-27)
    R = d / 2
    t_r = design_pressure_mpa * R / (shell_allowable_mpa * joint_efficiency - 0.6 * design_pressure_mpa)

    # Required nozzle thickness (UG-27 for pipe)
    t_rn = design_pressure_mpa * (nozzle_od_mm / 2) / (nozzle_allowable_mpa - 0.6 * design_pressure_mpa)

    A_required = d * t_r  # UG-37(a)

    # Limits of reinforcement zone
    # Parallel to vessel wall: larger of d or (Rn + tn + t)
    Rn = d / 2
    tn = nozzle_thickness_mm
    t = shell_thickness_mm
    limit_parallel = max(d, Rn + tn + t)
    # Perpendicular: smaller of 2.5*t or 2.5*tn
    limit_perp_shell = 2.5 * t
    limit_perp_nozzle = 2.5 * tn

    # A1: excess area in shell wall within reinforcement zone
    # A1 = (2 * limit_parallel - d) * (t - t_r) - 2*tn*(t - t_r)
    A1 = (2 * limit_parallel - d) * (t - t_r) - 2 * tn * (t - t_r)
    A1 = max(0.0, A1)

    # A2: excess area in nozzle wall within limit_perp_shell from shell OD
    # Outward projection
    h_out = limit_perp_shell  # assume nozzle projects at least this far out
    A2_out = 2 * (tn - t_rn) * min(limit_perp_shell, h_out)
    A2_out = max(0.0, A2_out)
    A2 = A2_out

    # A3: excess area from inward nozzle projection
    ti = inward_projection_mm
    A3 = 2 * ti * min(tn, limit_perp_nozzle / 2.5)
    A3 = max(0.0, A3)

    # A5: reinforcing pad area (within parallel limit)
    if pad_od_mm > nozzle_od_mm and pad_thickness_mm > 0:
        half_pad = (pad_od_mm - nozzle_od_mm) / 2
        half_zone = limit_parallel - nozzle_od_mm / 2
        A5 = 2 * min(half_pad, half_zone) * pad_thickness_mm
    else:
        A5 = 0.0

    A_total = A1 + A2 + A3 + A5

    return NozzleFullResult(
        A_required_mm2=round(A_required, 2),
        A1_shell_mm2=round(A1, 2),
        A2_nozzle_mm2=round(A2, 2),
        A3_inward_mm2=round(A3, 2),
        A5_pad_mm2=round(A5, 2),
        A_total_mm2=round(A_total, 2),
        adequate=A_total >= A_required,
        nozzle_bore_mm=round(d, 2),
        notes="UG-37 full area replacement: A1+A2+A3+A5",
    )


# ── PWHT Lookup (UW-40 + UCS-56) ─────────────────────────────────────────────

@dataclass
class PWHTResult:
    p_number: int
    thickness_mm: float
    required: bool
    temp_range_c: tuple[float, float]
    min_hold_time_min: float
    max_heating_rate_c_hr: float
    max_cooling_rate_c_hr: float
    notes: str


# P-number PWHT table per ASME VIII-1 UCS-56 / UW-40
# (p_number -> [(max_thickness_mm, required, temp_min_c, temp_max_c, min_hold_min_per_mm, heat_rate, cool_rate)])
_PWHT_TABLE: dict[int, list] = {
    1: [  # Carbon steel
        (19.0,  False, 593, 649, 2.4, 55, 55, "No PWHT required for t ≤ 19 mm unless impact tested"),
        (38.0,  False, 593, 649, 2.4, 55, 55, "PWHT optional unless impact testing required (UCS-56)"),
        (float("inf"), True, 593, 649, 2.4, 55, 55, "PWHT required per UCS-56"),
    ],
    3: [  # Alloy steel (C-Mn, some low-alloy)
        (float("inf"), True, 593, 649, 2.4, 55, 55, "PWHT required for all thicknesses (P-3)"),
    ],
    4: [  # Cr-Mo steels (≤0.5 Mo)
        (float("inf"), True, 649, 718, 2.4, 55, 55, "PWHT required — 1Cr-0.5Mo, 1.25Cr-0.5Mo"),
    ],
    5: [  # Cr-Mo steels (>0.5 Mo)
        (float("inf"), True, 677, 746, 2.4, 83, 83, "PWHT required — 2.25Cr-1Mo, 3Cr-1Mo, 5Cr-0.5Mo"),
    ],
    6: [  # Martensitic SS (12Cr)
        (float("inf"), True, 649, 788, 2.4, 83, 83, "PWHT required — 12Cr martensitic stainless"),
    ],
    7: [  # Ferritic SS
        (float("inf"), False, 732, 788, 2.4, 83, 83, "PWHT optional — ferritic stainless, check SCC risk"),
    ],
    8: [  # Austenitic SS (304, 316, 321, 347)
        (float("inf"), False, 0, 0, 0, 0, 0, "No PWHT required for austenitic SS — may sensitize"),
    ],
    9: [  # Ni alloy steels
        (float("inf"), True, 593, 635, 2.4, 55, 55, "PWHT required — 2Ni, 3.5Ni steels"),
    ],
    10: [  # High-alloy (Ni-base)
        (float("inf"), False, 0, 0, 0, 0, 0, "PWHT per manufacturer/code case — no blanket rule"),
    ],
    11: [  # High-alloy (duplex SS, precipitation hardened)
        (float("inf"), False, 0, 0, 0, 0, 0, "PWHT not standard — solution anneal per spec"),
    ],
}


def pwht_lookup(
    p_number: int,
    thickness_mm: float,
) -> PWHTResult:
    """
    PWHT requirements per ASME VIII-1 UW-40 and UCS-56.
    Lookup by P-number and nominal weld thickness.
    Min hold time = 2.4 min/mm (30 min minimum).
    """
    rows = _PWHT_TABLE.get(p_number)
    if rows is None:
        raise InvalidInputError(
            f"P-number {p_number} not in lookup table. "
            f"Supported: {sorted(_PWHT_TABLE.keys())}")

    row = None
    for r in rows:
        max_t, required, t_min, t_max, rate_min_per_mm, h_rate, c_rate, notes = r
        if thickness_mm <= max_t:
            row = r
            break

    if row is None:
        row = rows[-1]

    max_t, required, t_min, t_max, rate_min_per_mm, h_rate, c_rate, notes = row
    hold = max(30.0, rate_min_per_mm * thickness_mm) if required else 0.0

    return PWHTResult(
        p_number=p_number,
        thickness_mm=thickness_mm,
        required=required,
        temp_range_c=(t_min, t_max),
        min_hold_time_min=round(hold, 1),
        max_heating_rate_c_hr=h_rate,
        max_cooling_rate_c_hr=c_rate,
        notes=notes,
    )
