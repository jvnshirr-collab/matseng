"""
Vessel support calculations:
- Zick saddle analysis (horizontal vessels)
- Skirt design (vertical vessels)
- Wind and seismic loading per ASCE 7
- Anchor bolt sizing
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Optional

from core.exceptions import InvalidInputError, CalculationError
from core.logging import get_logger

log = get_logger(__name__)


# ── Zick Saddle Analysis ──────────────────────────────────────────────────────

@dataclass
class ZickResult:
    # Geometry
    R_mm: float
    L_mm: float
    A_mm: float     # saddle-to-head tangent distance
    H_mm: float     # head depth

    # Stresses
    S1_longitudinal_bending_mpa: float   # max bending at midspan (or saddle)
    S2_tangential_shear_mpa: float       # tangential shear at saddle horn
    S3_circumferential_bending_horn_mpa: float  # at horn of saddle
    S4_circumferential_ring_mpa: float   # if ring stiffener present
    S5_axial_compression_mpa: float      # from weight + bending

    # Reactions
    Q_saddle_reaction_n: float           # vertical reaction per saddle
    M_midspan_nm: float
    M_saddle_nm: float

    # Pass/fail against allowable
    allowable_mpa: float
    longitudinal_ok: bool
    shear_ok: bool
    horn_ok: bool
    notes: list[str] = field(default_factory=list)


def zick_saddle_analysis(
    vessel_weight_n: float,          # total vessel + contents weight (N)
    shell_od_mm: float,              # shell outside diameter
    shell_thickness_mm: float,       # shell wall thickness
    vessel_length_mm: float,         # tangent-to-tangent length
    saddle_angle_deg: float = 120.0, # contact angle (typically 120°)
    A_mm: float = 0.0,               # distance from tangent line to saddle centerline
    head_depth_mm: float = 0.0,      # depth of head (ellipsoidal or hemispherical)
    allowable_stress_mpa: float = 138.0,
    ring_stiffener: bool = False,
) -> ZickResult:
    """
    Zick (1951) analysis for horizontal vessel saddle supports.
    Computes longitudinal bending, tangential shear, circumferential horn stress.
    """
    Q = vessel_weight_n / 2  # reaction per saddle (symmetric loading)
    R = (shell_od_mm - shell_thickness_mm) / 2  # mean radius (mm)
    t = shell_thickness_mm
    L = vessel_length_mm
    H = head_depth_mm if head_depth_mm > 0 else shell_od_mm / 4  # default 2:1 ellipsoidal
    if A_mm <= 0:
        A_mm = min(vessel_length_mm / 4, shell_od_mm)
    A = A_mm

    # Saddle angle in radians
    theta = math.radians(saddle_angle_deg)

    # ── Bending moments ───────────────────────────────────────────────────────
    # M at saddle (including head stiffening effect)
    # Effective span for bending (Zick Fig 1)
    L_eff = L + 4 * H / 3  # effective vessel length

    # Moment at saddle location
    M_saddle = Q * A * (1 - (1 - A / L + R ** 2 / (2 * A * L)) /
                        (1 + 4 * H / (3 * L)))
    # Moment at midspan
    M_mid = Q * (L / 4 + 3 * H / 4 - A) if L / 4 > A else Q * A * (1 - A / L)
    M_mid = max(M_mid, Q * L_eff / 4 - Q * A)

    # ── Shell cross-section modulus ───────────────────────────────────────────
    # Section modulus of shell cross-section (ring, mm³)
    Z_shell = math.pi * R ** 2 * t  # thin-ring approximation

    # ── Stress 1: Longitudinal bending ───────────────────────────────────────
    # M_mid is in N·mm (Q in N × distance in mm); Z_shell in mm³ → MPa
    S1 = M_mid / Z_shell

    # ── Stress 2: Tangential shear ────────────────────────────────────────────
    # Zick's tangential shear formula
    sin_theta = math.sin(theta)
    cos_theta = math.cos(theta)

    # K factors from Zick (1951)
    K1 = (sin_theta * cos_theta) / (math.pi - theta + sin_theta * cos_theta)
    K2 = (1 - cos_theta) / (math.pi - theta + sin_theta * cos_theta)

    if A <= R:
        # Saddle close to head — head acts as stiffener
        K_shear = K1
    else:
        K_shear = K2

    S2 = K_shear * Q / (R * t)  # MPa

    # ── Stress 3: Circumferential bending at horn of saddle ──────────────────
    # Zick K3 for unstiffened shell
    delta = math.radians(saddle_angle_deg / 2)
    K3 = 0.013 / (R / t) ** 0.5 if not ring_stiffener else 0.0
    # More accurate: K3 from Zick Table
    beta = math.pi / 2 - delta
    K3_val = (beta * (math.cos(beta)) - math.sin(beta)) / (math.pi * (1 - math.cos(beta)))
    S3 = abs(K3_val) * Q / (t ** 2)  # MPa — simplified

    # ── Stress 4: Circumferential ring stress (if ring stiffener) ────────────
    if ring_stiffener:
        K4 = (1.0 / (4 * math.pi)) * (1 - (1 - theta / math.pi + sin_theta * cos_theta / math.pi) /
                                        (1 + 4 * H / (3 * L)))
        S4 = K4 * Q / (R * t)
    else:
        S4 = 0.0

    # ── Stress 5: Axial compressive stress from weight ───────────────────────
    S5 = vessel_weight_n / (2 * math.pi * R * t)  # simple hoop compression approx

    # ── Pass/fail ─────────────────────────────────────────────────────────────
    long_ok = S1 <= allowable_stress_mpa
    shear_ok = S2 <= 0.8 * allowable_stress_mpa
    horn_ok = S3 <= 1.25 * allowable_stress_mpa  # local stress allowable per Zick

    notes = []
    if not long_ok:
        notes.append(f"Longitudinal bending FAILS: {S1:.1f} > {allowable_stress_mpa:.1f} MPa")
    if not shear_ok:
        notes.append(f"Tangential shear FAILS: {S2:.1f} > {0.8*allowable_stress_mpa:.1f} MPa")
    if not horn_ok:
        notes.append(f"Horn circumferential stress FAILS: {S3:.1f} > {1.25*allowable_stress_mpa:.1f} MPa")
    if not notes:
        notes.append("All Zick saddle stress checks PASS")

    return ZickResult(
        R_mm=round(R, 2),
        L_mm=L,
        A_mm=A,
        H_mm=round(H, 2),
        S1_longitudinal_bending_mpa=round(S1, 2),
        S2_tangential_shear_mpa=round(S2, 2),
        S3_circumferential_bending_horn_mpa=round(S3, 2),
        S4_circumferential_ring_mpa=round(S4, 2),
        S5_axial_compression_mpa=round(S5, 2),
        Q_saddle_reaction_n=round(Q, 1),
        M_midspan_nm=round(M_mid / 1000, 2),   # N·mm → N·m
        M_saddle_nm=round(M_saddle / 1000, 2),  # N·mm → N·m
        allowable_mpa=allowable_stress_mpa,
        longitudinal_ok=long_ok,
        shear_ok=shear_ok,
        horn_ok=horn_ok,
        notes=notes,
    )


# ── Wind Loading ASCE 7 ───────────────────────────────────────────────────────

@dataclass
class WindResult:
    # Design wind pressure
    qz_pa: float               # velocity pressure at height z
    Cf_force_coeff: float      # force coefficient for cylindrical vessel
    F_wind_n: float            # total wind force on vessel
    M_overturning_nm: float    # overturning moment at base
    # Skirt stress
    skirt_shell_stress_mpa: float
    skirt_adequate: bool
    # Anchor bolt
    anchor_bolt_tension_n: float    # max tension per bolt
    anchor_bolt_shear_n: float      # shear per bolt
    notes: list[str] = field(default_factory=list)


def wind_load_asce7(
    vessel_height_m: float,         # total height from grade
    vessel_od_mm: float,            # vessel outside diameter
    vessel_weight_n: float,         # operating weight
    wind_speed_kmh: float = 160.0,  # design wind speed (km/h), 3-sec gust
    exposure_category: str = "B",   # A, B, C, D
    importance_factor: float = 1.15, # Iw per ASCE 7 (industrial = 1.15)
    skirt_thickness_mm: float = 12.0,
    skirt_diameter_mm: float = 0.0, # defaults to vessel OD if 0
    n_anchor_bolts: int = 8,
    allowable_stress_mpa: float = 138.0,
) -> WindResult:
    """
    Wind load per ASCE 7-22 for vertical vessels.
    F = q * G * Cf * Af
    Overturning moment, skirt shell stress, anchor bolt sizing.
    """
    if vessel_height_m <= 0 or vessel_od_mm <= 0:
        raise InvalidInputError("Vessel height and OD must be positive")

    V_ms = wind_speed_kmh / 3.6  # km/h → m/s

    # Exposure category velocity pressure coefficient Kz at midheight
    # ASCE 7 Table 26.10-1 (simplified — Kz for open terrain exposure B)
    z = vessel_height_m * 0.6  # representative height ≈ 0.6H
    _Kz_exp = {"A": 0.7, "B": 0.85, "C": 1.0, "D": 1.15}
    Kz_base = _Kz_exp.get(exposure_category.upper(), 0.85)
    Kz = Kz_base * (z / 10) ** 0.25 if z > 5 else Kz_base * 0.8

    Kd = 0.95   # directionality factor for cylindrical vessels
    Ke = 1.0    # ground elevation factor
    G = 0.85    # gust factor (rigid structure)
    Cf = 0.7    # force coefficient for smooth cylinder (ASCE 7 Table 29.4-1)

    # Velocity pressure: qz = 0.613 * Kz * Kd * Ke * Iw * V^2 (Pa)
    qz = 0.613 * Kz * Kd * Ke * importance_factor * V_ms ** 2  # Pa

    # Projected area
    D_m = vessel_od_mm / 1000
    Af = D_m * vessel_height_m  # projected area (m²)

    F_wind = qz * G * Cf * Af   # N

    # Overturning moment at base (assume uniform load, arm = H/2)
    M_ot = F_wind * vessel_height_m / 2  # N·m

    # ── Skirt shell stress ─────────────────────────────────────────────────
    Ds = skirt_diameter_mm if skirt_diameter_mm > 0 else vessel_od_mm
    ts = skirt_thickness_mm
    Rs = Ds / 2  # mm

    # Combined stress at skirt: bending from overturning + compressive from weight
    Z_skirt = math.pi * (Rs / 1000) ** 2 * (ts / 1000)  # m³ (rough section modulus)
    Z_skirt_mm3 = math.pi * Rs ** 2 * ts  # mm³

    S_bending = M_ot * 1000 / Z_skirt_mm3   # MPa  (M_ot in N·m → N·mm = *1000)
    S_axial = vessel_weight_n / (2 * math.pi * Rs * ts)  # MPa
    S_skirt = S_bending + S_axial   # max compressive stress

    skirt_ok = S_skirt <= allowable_stress_mpa

    # ── Anchor bolt ───────────────────────────────────────────────────────────
    # Bolt circle radius (assume ~same as skirt OD for base ring)
    R_bc = Rs   # mm
    # Max bolt tension: T = (M_ot - W*Ds/4) / (n/2 * R_bc/1000)
    #   simplified: tension from overturning minus compression from weight
    W = vessel_weight_n
    uplift_moment = M_ot - W * R_bc / 1000 / 2  # N·m
    if uplift_moment > 0 and n_anchor_bolts > 0:
        T_bolt = uplift_moment / (n_anchor_bolts / 2 * R_bc / 1000)  # N
    else:
        T_bolt = 0.0

    V_bolt = F_wind / n_anchor_bolts  # shear per bolt

    notes = []
    if not skirt_ok:
        notes.append(f"Skirt stress FAILS: {S_skirt:.1f} > {allowable_stress_mpa:.1f} MPa — increase thickness or diameter")
    if T_bolt > 0:
        notes.append(f"Anchor bolt tension: {T_bolt/1000:.1f} kN/bolt — verify bolt area")
    if not notes:
        notes.append("Wind load checks PASS")

    return WindResult(
        qz_pa=round(qz, 1),
        Cf_force_coeff=Cf,
        F_wind_n=round(F_wind, 1),
        M_overturning_nm=round(M_ot, 1),
        skirt_shell_stress_mpa=round(S_skirt, 2),
        skirt_adequate=skirt_ok,
        anchor_bolt_tension_n=round(T_bolt, 1),
        anchor_bolt_shear_n=round(V_bolt, 1),
        notes=notes,
    )


@dataclass
class SeismicResult:
    Cs_seismic_coeff: float
    V_base_shear_n: float
    M_seismic_nm: float
    skirt_stress_mpa: float
    skirt_adequate: bool
    notes: list[str] = field(default_factory=list)


def seismic_load_asce7(
    vessel_weight_n: float,
    vessel_height_m: float,
    vessel_od_mm: float,
    SDS: float = 0.5,           # short-period design spectral accel (g)
    SD1: float = 0.3,           # 1-sec design spectral accel (g)
    importance_factor: float = 1.25,  # Ie per ASCE 7 (essential = 1.5, normal = 1.0)
    R_factor: float = 3.0,      # response modification factor (vessel on skirt)
    skirt_thickness_mm: float = 12.0,
    skirt_diameter_mm: float = 0.0,
    allowable_stress_mpa: float = 138.0,
) -> SeismicResult:
    """
    Seismic base shear per ASCE 7-22 equivalent lateral force procedure.
    V = Cs * W;  M = V * H * (fraction of effective height)
    """
    W = vessel_weight_n
    H = vessel_height_m

    # Seismic response coefficient
    Cs1 = SDS / (R_factor / importance_factor)
    Cs2 = SD1 / (R_factor / importance_factor)  # simplified: T=1s
    Cs = min(Cs1, Cs2)
    Cs_min = max(0.044 * SDS * importance_factor, 0.01)
    Cs = max(Cs, Cs_min)

    V = Cs * W  # base shear (N)

    # Overturning moment — effective height for inverted pendulum ≈ 0.85H (ASCE 7 §12.8.5)
    M_ot = V * 0.85 * H  # N·m

    # Skirt stress (same approach as wind)
    Ds = skirt_diameter_mm if skirt_diameter_mm > 0 else vessel_od_mm
    ts = skirt_thickness_mm
    Rs = Ds / 2
    Z_skirt_mm3 = math.pi * Rs ** 2 * ts
    S_bending = M_ot * 1000 / Z_skirt_mm3
    S_axial = W / (2 * math.pi * Rs * ts)
    S_skirt = S_bending + S_axial

    skirt_ok = S_skirt <= allowable_stress_mpa

    notes = []
    if not skirt_ok:
        notes.append(f"Skirt stress FAILS seismic: {S_skirt:.1f} > {allowable_stress_mpa:.1f} MPa")
    else:
        notes.append(f"Seismic: V={V/1000:.1f} kN, M={M_ot/1000:.1f} kN·m — skirt OK")

    return SeismicResult(
        Cs_seismic_coeff=round(Cs, 4),
        V_base_shear_n=round(V, 1),
        M_seismic_nm=round(M_ot, 1),
        skirt_stress_mpa=round(S_skirt, 2),
        skirt_adequate=skirt_ok,
        notes=notes,
    )
