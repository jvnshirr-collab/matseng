"""
Process equipment: API 941 Nelson curves, API 530 heater tube, CUI risk, McConomy.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

from core.exceptions import InvalidInputError, MaterialNotFoundError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class NelsonResult:
    material: str
    temperature_c: float
    operating_pressure_bar: float
    max_allowed_pressure_bar: float
    acceptable: bool
    margin_pct: float
    notes: str


@dataclass
class HeaterTubeResult:
    material: str
    od_mm: float
    required_thickness_mm: float
    allowable_stress_mpa: float
    design_temp_c: float
    rupture_stress_mpa: float
    notes: str


@dataclass
class CUIRiskResult:
    risk_level: str     # Low, Medium, High, Very High
    temperature_c: float
    material: str
    insulation_type: str
    factors: list[str]
    recommendations: list[str]


@dataclass
class McConemyResult:
    rate_mm_yr: float
    material: str
    temperature_c: float
    sulfur_pct: float
    notes: str


# Nelson curves: (material_key -> [(temp_c, max_pressure_bar), ...])
NELSON_CURVES: dict[str, list[tuple[float, float]]] = {
    "Carbon_Steel":   [(200, 200), (250, 150), (300, 90), (350, 55), (400, 30), (420, 20), (450, 10), (500, 3)],
    "0.5Mo_Steel":    [(200, 250), (300, 200), (350, 130), (400, 80), (450, 40), (500, 15)],
    "1Cr_0.5Mo":      [(200, 300), (300, 250), (400, 150), (450, 90), (500, 50), (550, 20)],
    "1.25Cr_0.5Mo":   [(200, 300), (300, 250), (400, 170), (450, 110), (500, 60), (550, 30)],
    "2.25Cr_1Mo":     [(200, 350), (300, 300), (400, 200), (450, 140), (500, 90), (550, 50), (600, 20)],
    "3Cr_1Mo":        [(200, 350), (300, 310), (400, 220), (450, 160), (500, 100), (550, 60), (600, 30)],
    "5Cr_0.5Mo":      [(200, 350), (300, 330), (400, 250), (450, 190), (500, 130), (550, 80), (600, 40)],
    "7Cr_0.5Mo":      [(200, 400), (300, 350), (400, 280), (500, 160), (550, 100), (600, 60)],
    "9Cr_1Mo":        [(200, 400), (300, 380), (400, 300), (500, 200), (550, 140), (600, 80), (650, 40)],
    "12Cr_SS":        [(200, 400), (300, 400), (400, 350), (500, 250), (550, 180), (600, 120), (650, 70)],
}


def check_nelson_curve(
    material: str,
    temperature_c: float,
    operating_pressure_bar: float,
) -> NelsonResult:
    """Check operating conditions against API 941 Nelson curves."""
    curve = NELSON_CURVES.get(material)
    if curve is None:
        raise MaterialNotFoundError(
            f"Nelson curve not found for '{material}'. "
            f"Available: {list(NELSON_CURVES)}")

    temps = [p[0] for p in curve]
    pressures = [p[1] for p in curve]

    if temperature_c <= temps[0]:
        max_p = pressures[0]
    elif temperature_c >= temps[-1]:
        max_p = max(0, pressures[-1])
    else:
        for i in range(len(temps) - 1):
            if temps[i] <= temperature_c <= temps[i + 1]:
                frac = (temperature_c - temps[i]) / (temps[i + 1] - temps[i])
                max_p = pressures[i] + frac * (pressures[i + 1] - pressures[i])
                break
        else:
            max_p = pressures[-1]

    acceptable = operating_pressure_bar <= max_p
    margin = ((max_p - operating_pressure_bar) / max_p * 100) if max_p > 0 else -100

    return NelsonResult(
        material=material, temperature_c=temperature_c,
        operating_pressure_bar=operating_pressure_bar,
        max_allowed_pressure_bar=round(max_p, 1),
        acceptable=acceptable, margin_pct=round(margin, 1),
        notes="Within API 941 safe envelope" if acceptable else "EXCEEDS API 941 limit — HTHA risk")


# API 530 heater tube allowable stress data (material -> [(temp_c, allowable_mpa, rupture_100kh_mpa)])
_HEATER_TUBE_DATA: dict[str, list[tuple[float, float, float]]] = {
    "A213_T9":    [(400, 115, 180), (450, 105, 150), (500, 90, 110), (550, 70, 75), (600, 50, 45)],
    "A213_T22":   [(400, 110, 170), (450, 100, 140), (500, 82, 100), (550, 62, 65), (600, 42, 38)],
    "A213_T11":   [(400, 100, 155), (450, 90, 125), (500, 72, 85), (550, 52, 50)],
    "HK40":       [(700, 30, 45), (750, 25, 35), (800, 20, 25), (850, 16, 18), (900, 12, 12)],
    "Alloy800H":  [(500, 95, 130), (550, 80, 100), (600, 65, 75), (650, 50, 55), (700, 38, 38), (750, 25, 25)],
    "SS316H":     [(400, 115, 180), (450, 105, 155), (500, 90, 120), (550, 75, 85), (600, 55, 55), (650, 35, 35)],
}


def api530_tube_design(
    material: str,
    od_mm: float,
    design_temp_c: float,
    design_pressure_mpa: float,
    corrosion_allowance_mm: float = 0.0,
) -> HeaterTubeResult:
    """API 530 fired heater tube thickness calculation."""
    data = _HEATER_TUBE_DATA.get(material)
    if data is None:
        raise MaterialNotFoundError(
            f"Heater tube material '{material}' not found. "
            f"Available: {list(_HEATER_TUBE_DATA)}")

    temps = [d[0] for d in data]
    stresses = [d[1] for d in data]
    ruptures = [d[2] for d in data]

    # Interpolate allowable stress and rupture stress
    if design_temp_c <= temps[0]:
        allow = stresses[0]
        rupt = ruptures[0]
    elif design_temp_c >= temps[-1]:
        allow = stresses[-1]
        rupt = ruptures[-1]
    else:
        for i in range(len(temps) - 1):
            if temps[i] <= design_temp_c <= temps[i + 1]:
                frac = (design_temp_c - temps[i]) / (temps[i + 1] - temps[i])
                allow = stresses[i] + frac * (stresses[i + 1] - stresses[i])
                rupt = ruptures[i] + frac * (ruptures[i + 1] - ruptures[i])
                break
        else:
            allow = stresses[-1]
            rupt = ruptures[-1]

    # Tube thickness: t = P*D/(2*S + P) (thin-wall)
    t_req = design_pressure_mpa * od_mm / (2 * allow + design_pressure_mpa) + corrosion_allowance_mm

    return HeaterTubeResult(
        material=material, od_mm=od_mm,
        required_thickness_mm=round(t_req, 3),
        allowable_stress_mpa=round(allow, 1),
        design_temp_c=design_temp_c,
        rupture_stress_mpa=round(rupt, 1),
        notes=f"API 530 design for {material} at {design_temp_c} C")


def cui_risk_assessment(
    temperature_c: float,
    material: str = "carbon_steel",
    insulation_type: str = "mineral_wool",
    coating_condition: str = "fair",
    years_in_service: float = 5.0,
) -> CUIRiskResult:
    """CUI risk assessment per API 583 / NACE SP0198."""
    factors = []
    risk_score = 0

    # Temperature: highest CUI risk at 50–175°C
    if 50 <= temperature_c <= 175:
        risk_score += 3
        factors.append(f"Temperature {temperature_c}°C in peak CUI range (50–175°C)")
    elif 0 <= temperature_c < 50 or 175 < temperature_c <= 250:
        risk_score += 1
        factors.append(f"Temperature {temperature_c}°C in moderate CUI range")
    else:
        factors.append(f"Temperature {temperature_c}°C outside typical CUI range")

    # Material susceptibility
    if material.lower() in ("carbon_steel", "cs", "k02501", "k02600"):
        risk_score += 2
        factors.append("Carbon steel: high CUI susceptibility")
    elif "ss" in material.lower() or "304" in material or "316" in material:
        risk_score += 1
        factors.append("Stainless steel: CUI risk via chloride SCC")

    # Insulation type
    if insulation_type.lower() in ("mineral_wool", "calcium_silicate"):
        risk_score += 2
        factors.append(f"{insulation_type}: absorbs moisture")
    elif insulation_type.lower() in ("cellular_glass", "foamglass"):
        risk_score += 0
        factors.append(f"{insulation_type}: closed-cell, low moisture absorption")
    else:
        risk_score += 1

    # Age
    if years_in_service > 10:
        risk_score += 2
        factors.append(f"In service {years_in_service} years — coating degradation likely")
    elif years_in_service > 5:
        risk_score += 1

    # Risk level
    if risk_score <= 2:
        level = "Low"
        recs = ["Routine visual inspection during turnarounds"]
    elif risk_score <= 5:
        level = "Medium"
        recs = ["Remove insulation at suspect areas", "UT thickness check"]
    elif risk_score <= 8:
        level = "High"
        recs = ["Systematic insulation removal", "Full UT survey", "Recoat/reinsulate"]
    else:
        level = "Very High"
        recs = ["Immediate insulation removal and inspection",
                "Consider protective coating upgrade", "Thermographic survey"]

    return CUIRiskResult(
        risk_level=level, temperature_c=temperature_c,
        material=material, insulation_type=insulation_type,
        factors=factors, recommendations=recs)


# McConomy sulfidation curves: (material -> base rate mm/yr at 400°C with 1% S)
_MCCONOMY_BASE: dict[str, float] = {
    "Carbon_Steel": 0.5,
    "5Cr": 0.15,
    "7Cr": 0.08,
    "9Cr": 0.04,
    "12Cr": 0.02,
    "304_SS": 0.01,
    "316_SS": 0.008,
    "Alloy_800": 0.005,
}


def mcconomy_sulfidation_rate(
    material: str,
    temperature_c: float,
    sulfur_pct: float = 1.0,
) -> McConemyResult:
    """McConomy/Couper-Gorman sulfidation corrosion rate."""
    base = _MCCONOMY_BASE.get(material)
    if base is None:
        raise MaterialNotFoundError(
            f"McConomy data not found for '{material}'. "
            f"Available: {list(_MCCONOMY_BASE)}")

    # Temperature correction: rate doubles every ~50°C above 260°C
    if temperature_c < 260:
        rate = 0.0
        notes = "Below 260°C: sulfidation negligible"
    else:
        t_factor = 2 ** ((temperature_c - 400) / 50)
        s_factor = (sulfur_pct / 1.0) ** 0.4  # sulfur activity correction
        rate = base * t_factor * s_factor
        notes = f"McConomy rate at {temperature_c}°C, {sulfur_pct}% S"

    return McConemyResult(
        rate_mm_yr=round(rate, 4), material=material,
        temperature_c=temperature_c, sulfur_pct=sulfur_pct, notes=notes)


def naphthenic_acid_corrosion(
    tan: float,
    temperature_c: float,
    velocity_m_s: float = 1.0,
    sulfur_pct: float = 0.5,
    material: str = "Carbon_Steel",
) -> McConemyResult:
    """Naphthenic acid corrosion rate estimate."""
    if temperature_c < 220 or temperature_c > 400:
        rate = 0.0
        notes = "Naphthenic acid corrosion active 220–400°C"
    else:
        # Empirical: rate proportional to TAN and temperature
        t_factor = ((temperature_c - 220) / 180) ** 2
        rate = 0.1 * tan * t_factor * velocity_m_s ** 0.5
        if "316" in material or "317" in material or "Cr" in material:
            rate *= 0.1  # Mo-bearing alloys resist NAC
        notes = f"NAC estimate: TAN={tan}, T={temperature_c}°C, v={velocity_m_s} m/s"

    return McConemyResult(
        rate_mm_yr=round(rate, 4), material=material,
        temperature_c=temperature_c, sulfur_pct=sulfur_pct, notes=notes)


# ── Erosion-Corrosion ─────────────────────────────────────────────────────────

@dataclass
class ErosionResult:
    method: str
    erosion_rate_mm_yr: float
    velocity_limit_m_s: float
    velocity_actual_m_s: float
    acceptable: bool
    notes: str


def erosion_velocity_api14e(
    density_kg_m3: float,
    flow_velocity_m_s: float,
    c_factor: float = 100.0,       # empirical constant (100 for continuous, 125 for intermittent)
    service_factor: float = 1.0,   # 1.0 clean, 0.7 sand-laden
) -> ErosionResult:
    """
    API RP 14E erosion velocity criterion.
    Ve = C / sqrt(rho)  where rho is fluid density in kg/m³, C is empirical constant.
    C=100 for continuous, 125 for intermittent service (field units originally in lb/ft³;
    conversion applied here to give m/s with kg/m³ input).
    """
    if density_kg_m3 <= 0:
        raise InvalidInputError("Fluid density must be positive")

    # API 14E was derived in US customary (rho in lb/ft³, Ve in ft/s)
    # rho_lbft3 = kg/m3 / 16.018
    rho_lbft3 = density_kg_m3 / 16.018
    Ve_ft_s = c_factor / math.sqrt(rho_lbft3)
    Ve_m_s = Ve_ft_s * 0.3048 * service_factor

    acceptable = flow_velocity_m_s <= Ve_m_s

    return ErosionResult(
        method="API RP 14E",
        erosion_rate_mm_yr=0.0,  # API 14E is a velocity limit, not a rate model
        velocity_limit_m_s=round(Ve_m_s, 3),
        velocity_actual_m_s=flow_velocity_m_s,
        acceptable=acceptable,
        notes=(
            f"Ve = C/√ρ = {c_factor}/√{rho_lbft3:.2f} lbf/ft³ = {Ve_ft_s:.2f} ft/s = {Ve_m_s:.3f} m/s. "
            + ("ACCEPTABLE" if acceptable else "EXCEEDS LIMIT — risk of erosion-corrosion")
        ),
    )


def erosion_rate_dnv_o501(
    velocity_m_s: float,
    particle_diameter_mm: float = 0.3,        # sand particle size
    particle_density_kg_m3: float = 2650.0,   # quartz sand
    fluid_density_kg_m3: float = 900.0,
    fluid_viscosity_pa_s: float = 0.001,
    pipe_diameter_mm: float = 100.0,
    geometry: str = "elbow_90",               # elbow_90, tee, straight
    material_hardness_hv: float = 200.0,      # Vickers hardness of pipe material
    sand_rate_kg_s: float = 0.001,            # mass flow rate of sand
) -> ErosionResult:
    """
    DNV RP O501 sand erosion model.
    ER = K * (U^n * F(alpha)) / (rho * D^2)
    Returns erosion rate in mm/year.
    """
    # Geometry factor F(alpha) — impact angle for different fittings
    # For liquid flow: representative impact angle alpha (degrees)
    _geometry_angle: dict[str, float] = {
        "elbow_90": 25.0,
        "elbow_45": 15.0,
        "tee":      90.0,
        "straight": 10.0,
        "reducer":  15.0,
        "valve_globe": 45.0,
    }
    alpha_deg = _geometry_angle.get(geometry, 25.0)
    alpha = math.radians(alpha_deg)

    # F(alpha) for ductile metals (DNV O501 Table 2-2)
    F_alpha = math.sin(alpha) + 7.07 * math.sin(alpha) ** 0.5 * (1 - math.sin(alpha)) ** 0.5
    # Simplified ductile form: F = sin(a) + 0.5*sin^2(a)
    # Use the standard DNV liquid-solid form
    F_alpha = abs(math.sin(2 * alpha) - 3 * math.sin(alpha) ** 2 + 1)

    # Material constant K (DNV O501 Table 2-1, depends on hardness)
    # K ~ 2e-9 for carbon steel, decreases for harder materials
    K_base = 2.0e-9  # for HV 200
    K = K_base * (200.0 / max(material_hardness_hv, 50)) ** 0.6

    # Velocity exponent n (DNV O501): n = 2.6 for liquid
    n = 2.6

    d_p = particle_diameter_mm / 1000  # m
    rho_p = particle_density_kg_m3
    rho_f = fluid_density_kg_m3
    D = pipe_diameter_mm / 1000  # m
    rho_steel = 7800.0  # kg/m³ carbon steel

    # Erosion efficiency [kg steel / kg sand impacting]:
    # E_r = K * rho_p * d_p^0.6 * V^n * F(alpha)
    E_r = K * rho_p * (d_p ** 0.6) * (velocity_m_s ** n) * F_alpha

    # Mass erosion rate [kg/s]: most sand in an elbow impacts the outer wall
    metal_loss_kg_s = E_r * sand_rate_kg_s

    # Impact area for elbow ≈ D * (π*D/4) [m²]
    A_impact = D * (math.pi * D / 4)
    if A_impact < 1e-9:
        A_impact = 1e-9

    # Thickness loss rate [m/s]
    ER_m_s = metal_loss_kg_s / (rho_steel * A_impact)

    # Convert to mm/yr
    ER_mm_yr = ER_m_s * 1e3 * 3.156e7

    # Velocity that produces 1.0 mm/yr erosion at given sand rate (industry threshold)
    accept_rate_mm_yr = 1.0
    target_ER_m_s = accept_rate_mm_yr / (1e3 * 3.156e7)
    E_r_limit = target_ER_m_s * rho_steel * A_impact / max(sand_rate_kg_s, 1e-9)
    try:
        Ve_limit = (E_r_limit / (K * rho_p * (d_p ** 0.6) * max(F_alpha, 1e-6))) ** (1 / n)
    except (ZeroDivisionError, ValueError):
        Ve_limit = 10.0

    acceptable = ER_mm_yr <= accept_rate_mm_yr

    return ErosionResult(
        method="DNV RP O501",
        erosion_rate_mm_yr=round(min(ER_mm_yr, 9999), 4),
        velocity_limit_m_s=round(Ve_limit, 3),
        velocity_actual_m_s=velocity_m_s,
        acceptable=acceptable,
        notes=(
            f"DNV O501: geometry={geometry}, alpha={alpha_deg}°, "
            f"F(alpha)={F_alpha:.4f}, K={K:.2e}. "
            f"ER={min(ER_mm_yr, 9999):.4f} mm/yr"
        ),
    )


# ── TEMA Heat Exchanger ───────────────────────────────────────────────────────

@dataclass
class HeatExchangerResult:
    # Thermal
    Q_duty_kw: float
    LMTD_c: float
    U_overall_w_m2k: float
    area_required_m2: float
    # Tube sheet
    tubesheet_thickness_mm: float
    # Geometry summary
    n_tubes: int
    tube_od_mm: float
    tube_length_m: float
    shell_id_mm: float
    # Fouling
    fouling_factor_total: float
    notes: list[str]


# TEMA fouling resistance (m²·K/W) by service — Table RGP-T-2.4
TEMA_FOULING: dict[str, float] = {
    "cooling_water_tower":  0.000176,
    "cooling_water_river":  0.000352,
    "seawater_below_52c":   0.0000881,
    "seawater_above_52c":   0.000176,
    "treated_boiler_feed":  0.0000881,
    "city_water":           0.000176,
    "well_water":           0.000352,
    "crude_above_120c":     0.000528,
    "crude_below_120c":     0.000352,
    "fuel_oil":             0.000881,
    "steam_non_oil_bearing":0.0000881,
    "steam_oil_bearing":    0.000176,
    "refrigerant_liquid":   0.000176,
    "air":                  0.000176,
    "flue_gas":             0.000881,
    "clean_process_gas":    0.000176,
}


def tema_heat_exchanger(
    Q_duty_kw: float,               # heat duty
    T_hot_in_c: float,
    T_hot_out_c: float,
    T_cold_in_c: float,
    T_cold_out_c: float,
    # Tube geometry
    tube_od_mm: float = 25.4,       # 1-inch standard
    tube_thickness_mm: float = 2.11,
    tube_length_m: float = 4.88,    # 16 ft standard
    n_tube_passes: int = 2,
    # Shell geometry
    shell_id_mm: float = 600.0,
    # Fouling
    shell_side_service: str = "cooling_water_tower",
    tube_side_service: str = "steam_non_oil_bearing",
    # Heat transfer coefficient (overall, estimated)
    U_estimated_w_m2k: float = 600.0,
    # Materials & design pressure
    design_pressure_shell_mpa: float = 1.0,
    allowable_stress_tubesheet_mpa: float = 138.0,
    tubesheet_material_factor_F: float = 1.0,
    # Tube layout
    tube_pitch_mm: float = 31.75,   # 1.25" pitch (1-inch OD typical)
) -> HeatExchangerResult:
    """
    TEMA shell-and-tube heat exchanger design.
    - LMTD correction for multi-pass
    - U_clean from estimated overall coefficient
    - Tubesheet thickness: TEMA RGP-T-12 simplified formula
    - Area required = Q / (U * LMTD)
    """
    # ── LMTD ─────────────────────────────────────────────────────────────────
    dT1 = T_hot_in_c - T_cold_out_c
    dT2 = T_hot_out_c - T_cold_in_c

    if dT1 <= 0 or dT2 <= 0:
        raise InvalidInputError("Temperature cross — check hot/cold inlet/outlet values")

    if abs(dT1 - dT2) < 1e-6:
        LMTD = dT1
    else:
        LMTD = (dT1 - dT2) / math.log(dT1 / dT2)

    # LMTD correction factor Ft for multi-pass (1-2 exchanger approximation)
    R = (T_hot_in_c - T_hot_out_c) / max(T_cold_out_c - T_cold_in_c, 0.01)
    P = (T_cold_out_c - T_cold_in_c) / max(T_hot_in_c - T_cold_in_c, 0.01)

    if abs(R - 1.0) < 0.01:
        Ft = 1.0  # degenerate case
    else:
        sqrt_term = math.sqrt(R ** 2 + 1)
        num_Ft = sqrt_term * math.log(max((1 - P) / (1 - R * P), 1e-6))
        den_Ft = (R - 1) * math.log(max((2 - P * (R + 1 - sqrt_term)) /
                                        (2 - P * (R + 1 + sqrt_term)), 1e-6))
        Ft = num_Ft / den_Ft if abs(den_Ft) > 1e-6 else 1.0
    Ft = max(min(Ft, 1.0), 0.5)  # clamp

    LMTD_corrected = LMTD * Ft

    # ── Fouling ───────────────────────────────────────────────────────────────
    Rfo = TEMA_FOULING.get(shell_side_service, 0.000176)   # shell side
    Rfi = TEMA_FOULING.get(tube_side_service, 0.0000881)   # tube side
    R_fouling_total = Rfo + Rfi  # m²·K/W

    # Dirty overall U
    U_dirty = 1.0 / (1.0 / U_estimated_w_m2k + R_fouling_total)

    # ── Area required ─────────────────────────────────────────────────────────
    Q_w = Q_duty_kw * 1000  # W
    A_req = Q_w / (U_dirty * LMTD_corrected) if LMTD_corrected > 0 else 0

    # ── Number of tubes ───────────────────────────────────────────────────────
    A_per_tube = math.pi * (tube_od_mm / 1000) * tube_length_m  # m² per tube (OD-based)
    n_tubes = math.ceil(A_req / A_per_tube)

    # ── Tubesheet thickness — TEMA RGP-T-12 simplified ───────────────────────
    # t_ts = F * G * sqrt(P / S)
    # F: tubesheet factor (1.0 for simply supported, 1.25 for fixed)
    # G: equivalent diameter (shell ID for fixed tubesheet = shell_id_mm)
    # P: design pressure, S: allowable stress
    G_ts = shell_id_mm  # mm
    P_ts = design_pressure_shell_mpa
    S_ts = allowable_stress_tubesheet_mpa
    t_ts = tubesheet_material_factor_F * G_ts * math.sqrt(P_ts / S_ts)  # mm

    notes = []
    if Ft < 0.75:
        notes.append(f"Ft = {Ft:.2f} < 0.75 — consider more passes or split shell")
    if n_tubes > 5000:
        notes.append("Large tube count — consider multiple shells in series/parallel")
    notes.append(
        f"LMTD={LMTD:.1f}°C, Ft={Ft:.3f}, LMTD_corr={LMTD_corrected:.1f}°C, "
        f"U_dirty={U_dirty:.0f} W/m²K, A_req={A_req:.2f} m²"
    )

    return HeatExchangerResult(
        Q_duty_kw=Q_duty_kw,
        LMTD_c=round(LMTD_corrected, 2),
        U_overall_w_m2k=round(U_dirty, 1),
        area_required_m2=round(A_req, 2),
        tubesheet_thickness_mm=round(t_ts, 2),
        n_tubes=n_tubes,
        tube_od_mm=tube_od_mm,
        tube_length_m=tube_length_m,
        shell_id_mm=shell_id_mm,
        fouling_factor_total=round(R_fouling_total, 7),
        notes=notes,
    )


def tube_expansion_ratio(
    tube_id_original_mm: float,
    tube_id_expanded_mm: float,
    tube_wall_thickness_mm: float,
    tubesheet_hole_dia_mm: float = 0.0,
) -> dict:
    """
    Tube-to-tubesheet joint: expansion ratio per TEMA RGP-T-3.3.
    ER = (Di_expanded - Di_original) / t_wall * 100  (%)
    TEMA recommends ER = 5–8% for most services.
    """
    if tube_id_expanded_mm <= tube_id_original_mm:
        raise InvalidInputError("Expanded ID must be larger than original ID")
    if tube_wall_thickness_mm <= 0:
        raise InvalidInputError("Wall thickness must be positive")

    ER = (tube_id_expanded_mm - tube_id_original_mm) / tube_wall_thickness_mm * 100

    # Leak tightness assessment per TEMA
    if ER < 3:
        tightness = "INSUFFICIENT — joint likely to leak"
    elif 3 <= ER < 5:
        tightness = "Marginal — may be acceptable for low-pressure steam"
    elif 5 <= ER <= 8:
        tightness = "GOOD — recommended range per TEMA RGP-T-3.3"
    elif 8 < ER <= 12:
        tightness = "Over-expanded — risk of tube thinning and cracking"
    else:
        tightness = "EXCESSIVE — reject, tube wall integrity compromised"

    # Residual wall thickness
    t_remaining = tube_wall_thickness_mm - (tube_id_expanded_mm - tube_id_original_mm) / 2

    return {
        "expansion_ratio_pct": round(ER, 2),
        "Di_original_mm": tube_id_original_mm,
        "Di_expanded_mm": tube_id_expanded_mm,
        "wall_thickness_mm": tube_wall_thickness_mm,
        "residual_wall_mm": round(t_remaining, 3),
        "tightness_assessment": tightness,
        "tema_standard": "TEMA RGP-T-3.3",
    }


# ── Inhibitor Selection ───────────────────────────────────────────────────────

@dataclass
class InhibitorResult:
    mechanism: str
    inhibitor_class: str
    recommended_inhibitor: str
    dosage_ppm: tuple[float, float]   # (min, max) ppm
    compatibility_warnings: list[str]
    notes: str


def inhibitor_selection(
    fluid_type: str,        # "oil", "gas", "produced_water", "sweet_gas", "sour_gas"
    temperature_c: float,
    pressure_bar: float,
    co2_pct: float = 0.0,
    h2s_ppm: float = 0.0,
    chlorides_ppm: float = 0.0,
    velocity_m_s: float = 1.0,
    material: str = "carbon_steel",
    oxygen_ppb: float = 0.0,
) -> InhibitorResult:
    """
    Corrosion inhibitor selection decision tree.
    Fluid composition + T + P → mechanism identification → inhibitor class → dosage.
    """
    warnings: list[str] = []

    # ── Mechanism identification ──────────────────────────────────────────────
    mechanisms = []

    if co2_pct > 0.5:
        mechanisms.append("sweet_corrosion_CO2")
    if h2s_ppm > 1.0:
        mechanisms.append("sour_corrosion_H2S")
    if oxygen_ppb > 10:
        mechanisms.append("oxygen_corrosion")
    if chlorides_ppm > 5000:
        mechanisms.append("chloride_attack")
    if velocity_m_s > 3.0 and (co2_pct > 0.5 or h2s_ppm > 1.0):
        mechanisms.append("flow_accelerated_corrosion")
    if not mechanisms:
        mechanisms.append("general_corrosion")

    primary = mechanisms[0]

    # ── Inhibitor selection ───────────────────────────────────────────────────
    _selection: dict[str, tuple[str, str, str, tuple[float, float]]] = {
        # mechanism -> (class, name, notes, (min_ppm, max_ppm))
        "sweet_corrosion_CO2": (
            "Film-forming amine / imidazoline",
            "TOFA-based imidazoline",
            "Adsorbs on steel surface; forms protective film. Effective 20–120°C.",
            (10, 50),
        ),
        "sour_corrosion_H2S": (
            "Scavenger + film-former",
            "Triazine H2S scavenger + imidazoline blend",
            "Scavenger removes H2S; film-former protects against residual corrosion.",
            (25, 100),
        ),
        "oxygen_corrosion": (
            "Oxygen scavenger",
            "Sodium bisulfite / DEHA",
            "DEHA preferred for high-temperature systems (>80°C).",
            (5, 30),
        ),
        "chloride_attack": (
            "Anodic/cathodic mixed inhibitor",
            "Phosphate ester + quaternary amine",
            "Requires pH control (pH 6–8). Monitor chloride removal.",
            (20, 80),
        ),
        "flow_accelerated_corrosion": (
            "Film-forming + velocity-tolerant",
            "Quaternary ammonium + surfactant blend",
            "High-velocity formulation. Apply continuously; batch may not coat.",
            (30, 100),
        ),
        "general_corrosion": (
            "Mixed inhibitor",
            "Amine-based corrosion inhibitor",
            "General-purpose amine. Monitor with LPR/ER probes.",
            (10, 40),
        ),
    }

    inh_class, inh_name, inh_notes, dosage = _selection.get(primary, _selection["general_corrosion"])

    # ── Compatibility checks ──────────────────────────────────────────────────
    if "316" in material or "304" in material:
        warnings.append("Stainless steel: corrosion inhibitors rarely needed — verify if actually required")
    if temperature_c > 150:
        warnings.append("T > 150°C: film stability compromised — use high-temperature formulation or barrier coating")
    if h2s_ppm > 0 and oxygen_ppb > 10:
        warnings.append("Simultaneous H2S + O2: risk of elemental sulfur deposition — use integrated scavenger/inhibitor")
    if chlorides_ppm > 50000:
        warnings.append("Very high chlorides: inhibitor efficacy reduced — consider CRA or barrier coating")
    if velocity_m_s > 10:
        warnings.append("High velocity: film-forming inhibitors may be washed off — evaluate jet impingement protection")

    mechanism_str = " + ".join(mechanisms)

    return InhibitorResult(
        mechanism=mechanism_str,
        inhibitor_class=inh_class,
        recommended_inhibitor=inh_name,
        dosage_ppm=dosage,
        compatibility_warnings=warnings,
        notes=inh_notes,
    )
