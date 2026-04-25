"""
ASME VIII Division 1 Appendix 2 — Integral flange design.
Covers: bolt loads (Wm1/Wm2), gasket seating, hub stress, radial and
tangential flange ring stresses.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Optional

from core.exceptions import InvalidInputError, CalculationError
from core.logging import get_logger

log = get_logger(__name__)


# Gasket factors (m = gasket factor, y = min seating stress MPa) — ASME App 2 Table 2-5.1
GASKET_DATA: dict[str, tuple[float, float]] = {
    "spiral_wound_ss":       (3.0, 69.0),
    "spiral_wound_flexible": (2.5, 41.4),
    "ring_joint_iron":       (5.5, 124.0),
    "ring_joint_ss":         (6.5, 179.0),
    "full_face_rubber":      (0.5,  0.0),
    "flat_rubber":           (1.0,  1.4),
    "asbestos_1_6mm":        (2.0, 11.0),
    "asbestos_3_2mm":        (2.0,  7.6),
    "corrugated_ss":         (3.75, 52.0),
    "corrugated_cs":         (2.75, 27.6),
    "solid_copper":          (4.75, 179.0),
    "solid_iron":            (5.5,  124.0),
    "solid_ss":              (6.5,  179.0),
    "octagonal_ring_cs":     (5.5,  124.0),
    "octagonal_ring_ss":     (6.5,  179.0),
}

# Nut factor K for bolt torque calculation (dimensionless)
NUT_FACTOR: dict[str, float] = {
    "dry":          0.20,
    "lubricated":   0.15,
    "moly_paste":   0.13,
    "teflon_tape":  0.12,
    "zinc_plated":  0.17,
}


@dataclass
class FlangeStresses:
    SH_hub_mpa: float           # longitudinal hub stress
    SR_radial_mpa: float        # radial flange ring stress
    ST_tangential_mpa: float    # tangential flange ring stress
    SH_allowable_mpa: float
    SR_allowable_mpa: float
    ST_allowable_mpa: float
    hub_ok: bool
    radial_ok: bool
    tangential_ok: bool


@dataclass
class FlangeResult:
    # Geometry
    B_bore_mm: float
    C_bolt_circle_mm: float
    A_flange_od_mm: float
    G_gasket_reaction_dia_mm: float
    t_flange_thickness_mm: float

    # Gasket
    gasket_type: str
    b_effective_seating_width_mm: float
    m_factor: float
    y_min_seating_mpa: float

    # Bolt loads
    H_hydro_end_force_n: float
    Hp_gasket_force_n: float
    Wm1_operating_n: float
    Wm2_seating_n: float
    Am_required_mm2: float
    Ab_actual_mm2: float
    bolts_adequate: bool

    # Moments
    Mo_operating_nm: float
    Mg_seating_nm: float
    M_design_nm: float

    # Stresses
    operating: FlangeStresses
    seating: FlangeStresses

    notes: list[str] = field(default_factory=list)


def _interp_linear(x: float, xs: list, ys: list) -> float:
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            frac = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + frac * (ys[i + 1] - ys[i])
    return ys[-1]


def _app2_shape_factors(K: float) -> dict[str, float]:
    """
    ASME App 2 Table 2-7.1 shape constants as functions of K = A/B.
    """
    if K <= 1.0:
        raise CalculationError("K = A/B must be > 1")
    lnK = math.log(K)
    K2 = K * K

    T = (K2 * (1 + 8.55246 * lnK) - 1) / ((1.04720 + 1.9448 * K2) * (K - 1))
    Z = (K2 + 1) / (K2 - 1)
    Y = (1.0 / (K - 1)) * (0.66845 + 5.71690 * K2 * lnK / (K2 - 1))
    U = (K2 * (1 + 8.55246 * lnK) - 1) / ((1.36136 * (K2 - 1)) * (K - 1))

    return {"T": T, "Z": Z, "Y": Y, "U": U}


def asme_app2_flange(
    # Flange geometry
    B_mm: float,            # bore / inside diameter
    A_mm: float,            # flange OD
    C_mm: float,            # bolt circle diameter
    t_mm: float,            # flange ring thickness
    g0_mm: float,           # hub small-end thickness (nozzle/pipe wall)
    g1_mm: float,           # hub large-end thickness (at back of flange)
    h_hub_mm: float,        # hub length
    # Gasket
    gasket_type: str = "spiral_wound_ss",
    gasket_od_mm: float = 0.0,
    gasket_id_mm: float = 0.0,
    # Bolts
    n_bolts: int = 8,
    bolt_root_area_mm2: float = 150.0,   # root area per bolt
    Sb_allowable_hot_mpa: float = 138.0, # bolt allowable at operating temp
    Sa_allowable_cold_mpa: float = 172.0,# bolt allowable at ambient (seating)
    # Operating
    design_pressure_mpa: float = 1.0,
    allowable_stress_mpa: float = 138.0, # flange material S at temperature
    allowable_stress_cold_mpa: float = 172.0,
) -> FlangeResult:
    """
    ASME VIII-1 Appendix 2 integral flange design.
    Returns bolt loads, gasket seating, hub stress, and flange ring stresses.
    """
    if B_mm <= 0 or A_mm <= B_mm or C_mm <= B_mm or C_mm >= A_mm:
        raise InvalidInputError("Flange geometry invalid: require B < C < A")
    if g0_mm <= 0 or g1_mm < g0_mm:
        raise InvalidInputError("Hub geometry: g0 > 0 and g1 >= g0 required")

    gasket_entry = GASKET_DATA.get(gasket_type)
    if gasket_entry is None:
        raise InvalidInputError(
            f"Gasket type '{gasket_type}' not found. "
            f"Available: {sorted(GASKET_DATA)}")
    m_factor, y_mpa = gasket_entry

    # ── Gasket geometry ──────────────────────────────────────────────────────
    if gasket_od_mm <= 0 or gasket_id_mm <= 0:
        # Default: gasket centered between bore and bolt circle
        gasket_id_mm = B_mm + 6.0
        gasket_od_mm = gasket_id_mm + 20.0
    N = (gasket_od_mm - gasket_id_mm) / 2  # contact half-width
    b0 = N / 2
    b = b0 if b0 <= 6.35 else 2.53 * math.sqrt(b0)  # effective seating width
    G = gasket_od_mm - 2 * b  # gasket reaction diameter

    log.debug("App2 flange", B=B_mm, A=A_mm, C=C_mm, G=round(G, 2), b=round(b, 3))

    # ── Bolt loads ───────────────────────────────────────────────────────────
    P = design_pressure_mpa
    H = (math.pi / 4) * G ** 2 * P           # hydrostatic end force
    Hp = 2 * b * math.pi * G * m_factor * P   # gasket seating force (operating)
    Wm1 = H + Hp                               # total bolt load, operating

    Wm2 = math.pi * b * G * y_mpa             # bolt load, seating condition

    Am1 = Wm1 / Sb_allowable_hot_mpa
    Am2 = Wm2 / Sa_allowable_cold_mpa
    Am_req = max(Am1, Am2)
    Ab_actual = n_bolts * bolt_root_area_mm2
    bolts_ok = Ab_actual >= Am_req

    # Actual gasket load for moment calculations
    W_actual = (Am_req + Ab_actual) / 2 * Sa_allowable_cold_mpa

    # ── Moment arms ──────────────────────────────────────────────────────────
    hD = (C_mm - B_mm) / 2    # moment arm for Hd (force on bore area)
    hG = (C_mm - G) / 2       # moment arm for gasket load Hg
    hT = (hD + hG) / 2        # moment arm for Ht (difference force)

    # Force components
    Hd = (math.pi / 4) * B_mm ** 2 * P   # hydrostatic force on bore area
    Ht = H - Hd                            # remaining hydrostatic force
    Hg = Wm1 - H                           # gasket compression force

    # ── Operating moment ─────────────────────────────────────────────────────
    MD = Hd * hD / 1000   # N·mm → N·m  (force in N, arm in mm → N·mm, /1000 for N·m)
    MT = Ht * hT / 1000
    MG = Hg * hG / 1000
    Mo = abs(MD + MT + MG)   # N·m

    # ── Seating moment ───────────────────────────────────────────────────────
    Mg = W_actual * hG / 1000   # N·m

    M_design = max(Mo, Mg)

    # ── Hub and flange shape factors ─────────────────────────────────────────
    K = A_mm / B_mm
    factors = _app2_shape_factors(K)
    T_f = factors["T"]
    Z_f = factors["Z"]
    Y_f = factors["Y"]
    U_f = factors["U"]

    h0 = math.sqrt(B_mm * g0_mm)   # characteristic hub length
    # Hub integral factors (ASME App 2 Table 2-7.2, simplified for uniform hub: F=1, V=0.55)
    # For tapered hub: F and V interpolated from table; here we use straight approximation
    if h_hub_mm <= 0 or g1_mm == g0_mm:
        F_factor = 1.0
        V_factor = 0.55
        f_hub = 1.0
    else:
        # Ratio for tapered hub — approximate interpolation
        ratio = min(g1_mm / g0_mm, 4.0)
        F_factor = 1.0 + 0.05 * (ratio - 1)
        V_factor = 0.55 / ratio ** 0.3
        f_hub = min(1.0, (h0 / h_hub_mm) ** 0.5)

    e = F_factor / h0
    d = U_f * h0 * g0_mm ** 2 / V_factor
    alpha = t_mm * e + 1
    beta = (4.0 / 3.0) * t_mm * e + 1
    gamma = alpha / T_f
    delta_val = t_mm ** 3 / d
    lambda_val = gamma + delta_val

    def _stresses(M_nm: float, S_allow: float) -> FlangeStresses:
        M = M_nm * 1000  # convert back to N·mm for stress calcs (force in N, length in mm)
        # Hub meridional (longitudinal) stress
        SH = f_hub * M / (lambda_val * g1_mm ** 2 * B_mm)
        # Radial flange stress
        SR = (1.33 * t_mm * e + 1) * M / (lambda_val * t_mm ** 2 * B_mm)
        # Tangential flange stress
        ST = Y_f * M / (t_mm ** 2 * B_mm) - Z_f * SR

        # Allowable stress checks (App 2-14)
        SH_allow = 1.5 * S_allow
        SR_allow = S_allow
        ST_allow = S_allow
        # Combined: (SH + SR)/2 and (SH + ST)/2 ≤ S_allow
        combined_SR = (SH + SR) / 2
        combined_ST = (SH + ST) / 2

        return FlangeStresses(
            SH_hub_mpa=round(SH, 2),
            SR_radial_mpa=round(SR, 2),
            ST_tangential_mpa=round(ST, 2),
            SH_allowable_mpa=round(SH_allow, 2),
            SR_allowable_mpa=round(SR_allow, 2),
            ST_allowable_mpa=round(ST_allow, 2),
            hub_ok=SH <= SH_allow,
            radial_ok=SR <= SR_allow and combined_SR <= S_allow,
            tangential_ok=abs(ST) <= ST_allow and combined_ST <= S_allow,
        )

    op_stresses = _stresses(Mo, allowable_stress_mpa)
    seat_stresses = _stresses(Mg, allowable_stress_cold_mpa)

    notes: list[str] = []
    if not bolts_ok:
        notes.append(f"INADEQUATE bolts: Ab={Ab_actual:.0f} mm² < Am={Am_req:.0f} mm² required")
    if not op_stresses.hub_ok:
        notes.append(f"Hub stress FAILS operating: SH={op_stresses.SH_hub_mpa:.1f} > {op_stresses.SH_allowable_mpa:.1f} MPa")
    if not op_stresses.radial_ok:
        notes.append(f"Radial stress FAILS operating: SR={op_stresses.SR_radial_mpa:.1f} MPa")
    if not op_stresses.tangential_ok:
        notes.append(f"Tangential stress FAILS operating: ST={op_stresses.ST_tangential_mpa:.1f} MPa")
    if not notes:
        notes.append("All App 2 flange checks PASS")

    return FlangeResult(
        B_bore_mm=B_mm,
        C_bolt_circle_mm=C_mm,
        A_flange_od_mm=A_mm,
        G_gasket_reaction_dia_mm=round(G, 2),
        t_flange_thickness_mm=t_mm,
        gasket_type=gasket_type,
        b_effective_seating_width_mm=round(b, 3),
        m_factor=m_factor,
        y_min_seating_mpa=y_mpa,
        H_hydro_end_force_n=round(H, 1),
        Hp_gasket_force_n=round(Hp, 1),
        Wm1_operating_n=round(Wm1, 1),
        Wm2_seating_n=round(Wm2, 1),
        Am_required_mm2=round(Am_req, 2),
        Ab_actual_mm2=round(Ab_actual, 2),
        bolts_adequate=bolts_ok,
        Mo_operating_nm=round(Mo, 2),
        Mg_seating_nm=round(Mg, 2),
        M_design_nm=round(M_design, 2),
        operating=op_stresses,
        seating=seat_stresses,
        notes=notes,
    )


def bolt_torque(
    target_bolt_load_n: float,
    bolt_diameter_mm: float,
    friction_condition: str = "lubricated",
) -> dict:
    """
    Bolt torque: T = K * d * Fm  (Km method per ASME PCC-1).
    K is the nut factor from NUT_FACTOR lookup.
    """
    K = NUT_FACTOR.get(friction_condition)
    if K is None:
        raise InvalidInputError(
            f"Friction condition '{friction_condition}' not found. "
            f"Available: {sorted(NUT_FACTOR)}")
    d_m = bolt_diameter_mm / 1000  # mm → m
    T_nm = K * d_m * target_bolt_load_n  # N·m
    return {
        "torque_nm": round(T_nm, 2),
        "torque_ft_lb": round(T_nm * 0.7376, 2),
        "K_nut_factor": K,
        "bolt_diameter_mm": bolt_diameter_mm,
        "target_bolt_load_n": target_bolt_load_n,
        "friction_condition": friction_condition,
    }
