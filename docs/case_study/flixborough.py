"""
Flixborough Disaster (1 June 1974) — Engineering Case Study
============================================================
The Nypro (UK) cyclohexane oxidation plant disaster.
28 killed, 36 injured, plant destroyed.
Root cause: Failed bypass assembly on No. 5 reactor,
            unstable under bellows-induced vibration loads.

Historical context
------------------
In March 1974 a vertical crack was discovered in reactor No. 5 of the
cyclohexane oxidation train. Rather than shut down the plant, a temporary
bypass was installed using a 20-inch (508 mm OD) pipe to connect reactors
No. 4 and No. 6, allowing the defective reactor to be removed. The bypass
included two bellows (expansion joints) at either end.

No proper flexibility analysis was carried out. The bellows imposed a
significant lateral force (square-on torsion load) on the unsupported
pipe. At 16:53 on 1 June 1974 the bypass failed catastrophically, releasing
approximately 40 tonnes of cyclohexane vapour that ignited to produce a
vapour cloud explosion (VCE) equivalent to about 15-16 tonnes of TNT.

This module reproduces:
1. Bypass pipe stress analysis (modified 20-inch pipe replacing 28-inch reactors)
2. Critical crack size calculation (LEFM)
3. Pressure wave / VCE overpressure estimate (TNT-equivalence)
4. What a proper BS 5500 (now PD 5500) analysis would have shown
5. What modern API 579 / BS 7910 FAD would predict for the crack

All calculations use SI units throughout.
"""
from __future__ import annotations
import sys
import os
import math

# Allow imports from the matseng root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../.."))

from core.piping import pipe_wall_thickness, stress_intensification_factor, thermal_expansion
from core.fracture import critical_crack_size, stress_intensity
from core.fitness_for_service import fad_assessment, fad_level1_kr


# ──────────────────────────────────────────────────────────────────────────────
# 1.  BYPASS PIPE STRESS ANALYSIS
# ──────────────────────────────────────────────────────────────────────────────

def bypass_pipe_analysis() -> dict:
    """
    Analyse the 20-inch Schedule 40 bypass pipe installed at Flixborough.

    Geometry
    --------
    - OD  : 508.0 mm  (20-inch nominal)
    - Wall: 9.53 mm   (Schedule 40 per ASME B36.10)
    - ID  : 508.0 - 2*9.53 = 488.94 mm → inside radius 244.47 mm
    - Span: ~6.0 m between reactor nozzles (approximate, sloped at ~45°)

    Operating conditions
    --------------------
    - Internal pressure : 8.8 bar = 0.88 MPa (gauge)
    - Design temperature: 155 °C
    - Fluid             : cyclohexane (C6H12, MW = 84.16 g/mol)
    - Material          : carbon steel, API 5L Grade B equivalent
      - Yield strength at 155 °C : ~207 MPa  (conservatively 240 MPa at ambient)
      - Allowable stress S       : 103.4 MPa (ASME B31.3 Table A-1, carbon steel at 150 °C)

    Bellows instability load
    ------------------------
    Each expansion bellows exerts a spring-back force. For this bypass the
    investigators estimated the effective lateral (shear) load as roughly
    equal to the pressure-end-thrust on the bellows effective area:
        F = P * A_eff
    Using the bellows mean diameter ≈ 530 mm (slightly larger than pipe):
        A_eff = π/4 × (0.530)² = 0.221 m²
        F = 0.88 MPa × 0.221 m² = 194 kN
    This force was applied at mid-span of the ~6 m unsupported bypass.

    The bypass was modelled as a simply-supported beam of length L with
    a central point load P (from the bellows force). This is conservative
    but directionally correct.
        M_max = F × L / 4  (central point load, simple supports)
        σ_bend = M_max / Z  where Z = π/32 × (OD⁴ - ID⁴) / OD

    Returns
    -------
    dict with hoop_stress_mpa, min_wall_asme_mm, actual_wall_mm,
    bending_stress_estimate_mpa, combined_stress_mpa, design_margin,
    passed_original, notes.
    """
    # ── Pipe geometry ──────────────────────────────────────────────────────────
    OD_mm = 508.0
    t_actual_mm = 9.53        # Schedule 40 wall
    P_mpa = 0.88              # operating pressure
    T_op_c = 155.0            # operating temperature

    # Material (carbon steel, ASME B31.3 Table A-1, ~150 °C)
    S_allowable_mpa = 103.4   # MPa  allowable stress
    E_yield_mpa = 207.0       # MPa  yield strength at 155 °C (reduced from 240 MPa ambient)
    E_modulus_gpa = 200.0     # GPa  elastic modulus (steel)

    ID_mm = OD_mm - 2 * t_actual_mm      # 488.94 mm
    r_inside_mm = ID_mm / 2              # 244.47 mm
    r_mid_mm = (OD_mm / 2) - (t_actual_mm / 2)  # mid-wall radius

    # ── 1a.  Hoop stress (thin-wall, Barlow): σ_h = P·r_mid / t ───────────────
    hoop_stress_mpa = P_mpa * r_mid_mm / t_actual_mm

    # ── 1b.  ASME B31.3 minimum wall thickness ─────────────────────────────────
    # Clause 304.1.2: t_min = P*D / [2*(S*E + P*Y)]  Y=0.4 for carbon steel
    #
    # Using the module function for the exact code-compliant value:
    pwr = pipe_wall_thickness(
        design_pressure_mpa=P_mpa,
        od_mm=OD_mm,
        allowable_stress_mpa=S_allowable_mpa,
        quality_factor=1.0,          # seamless pipe
        corrosion_allowance_mm=1.5,  # 1.5 mm CA for carbon steel hydrocarbon service
        mill_tolerance_pct=12.5,
        nominal_thickness_mm=t_actual_mm,
    )
    t_min_asme_mm = pwr.required_thickness_mm

    # ── 1c.  Bending stress from bellows lateral force ─────────────────────────
    # Bypass span (approx, from historical accounts)
    L_span_mm = 6000.0  # 6 m

    # Bellows effective pressure area (mean bore ≈ 530 mm)
    d_bellows_mm = 530.0
    A_bellows_m2 = math.pi / 4 * (d_bellows_mm / 1000) ** 2
    F_bellows_N = P_mpa * 1e6 * A_bellows_m2   # lateral thrust (N)

    # Simply-supported beam, central point load
    M_max_N_mm = F_bellows_N * L_span_mm / 4   # N·mm

    # Section modulus Z = π/32 × (OD⁴ - ID⁴) / OD
    OD_m4 = OD_mm ** 4
    ID_m4 = ID_mm ** 4
    Z_mm3 = (math.pi / 32.0) * (OD_m4 - ID_m4) / OD_mm  # mm³

    sigma_bend_mpa = M_max_N_mm / Z_mm3  # MPa

    # ── 1d.  Thermal expansion stress ─────────────────────────────────────────
    # Bellows are supposed to absorb thermal growth; if they are locked or
    # misaligned they impose additional axial load. Here we compute the
    # constrained thermal stress for reference.
    T_install_c = 20.0
    delta_T = T_op_c - T_install_c
    cross_section_mm2 = math.pi / 4 * (OD_mm ** 2 - ID_mm ** 2)
    te = thermal_expansion(
        length_mm=L_span_mm,
        delta_temp_c=delta_T,
        alpha_per_c=12e-6,
        elastic_modulus_gpa=E_modulus_gpa,
        cross_section_mm2=cross_section_mm2,
        fixed_ends=True,
    )
    sigma_thermal_mpa = te.thermal_stress_mpa

    # ── 1e.  Combined stress (von-Mises simplified) ───────────────────────────
    # Primary membrane (hoop) + bending; thermal adds to axial
    # σ_combined = √(σ_h² + σ_bend²)
    # Note: in practice the hoop and bending stresses are at 90°; however the
    # bending stress is superimposed on the axial (longitudinal) component.
    # A conservative combined stress uses SRSS of dominant terms.
    sigma_axial_mpa = sigma_bend_mpa + 0.3 * sigma_thermal_mpa  # partial thermal
    sigma_combined_mpa = math.sqrt(hoop_stress_mpa ** 2 + sigma_axial_mpa ** 2)

    # ── 1f.  Design margin ────────────────────────────────────────────────────
    design_margin = S_allowable_mpa / sigma_combined_mpa

    # ASME B31.3 §302.3.2 sustained loads: iM/Z + P*D/(4t) ≤ S_h
    # The bending-induced stress alone may exceed the code allowable.
    code_sustained_stress = sigma_bend_mpa + (P_mpa * OD_mm) / (4 * t_actual_mm)
    passed_original = code_sustained_stress <= S_allowable_mpa

    notes = [
        f"Hoop stress {hoop_stress_mpa:.1f} MPa << yield {E_yield_mpa} MPa — pressure alone is safe.",
        f"Bellows lateral thrust estimated at {F_bellows_N/1000:.1f} kN (pressure × effective bellows area).",
        f"Bending stress from bellows: {sigma_bend_mpa:.1f} MPa — significantly amplified by ~6 m unsupported span.",
        f"Combined stress {sigma_combined_mpa:.1f} MPa vs allowable {S_allowable_mpa} MPa → margin = {design_margin:.2f}.",
        f"ASME B31.3 code check on sustained loads: {code_sustained_stress:.1f} MPa "
        + ("PASSES" if passed_original else "FAILS") + f" (limit {S_allowable_mpa} MPa).",
        "No flexibility analysis (ASME B31.3 §319) was performed at Flixborough.",
        "The dogleg bend geometry created a net torsional moment that was never calculated.",
        "Bellows rated for axial compression only; lateral load exceeded design envelope.",
    ]

    return {
        "od_mm": OD_mm,
        "id_mm": round(ID_mm, 2),
        "actual_wall_mm": t_actual_mm,
        "operating_pressure_mpa": P_mpa,
        "operating_temperature_c": T_op_c,
        "hoop_stress_mpa": round(hoop_stress_mpa, 2),
        "min_wall_asme_mm": round(t_min_asme_mm, 3),
        "bellows_thrust_kn": round(F_bellows_N / 1000, 1),
        "bending_stress_estimate_mpa": round(sigma_bend_mpa, 2),
        "thermal_stress_reference_mpa": round(sigma_thermal_mpa, 2),
        "combined_stress_mpa": round(sigma_combined_mpa, 2),
        "allowable_stress_mpa": S_allowable_mpa,
        "design_margin": round(design_margin, 3),
        "code_sustained_stress_mpa": round(code_sustained_stress, 2),
        "passed_original": passed_original,
        "notes": notes,
    }


# ──────────────────────────────────────────────────────────────────────────────
# 2.  CRITICAL CRACK SIZE — LEFM
# ──────────────────────────────────────────────────────────────────────────────

def critical_crack_analysis(applied_stress_mpa: float) -> dict:
    """
    Linear-elastic fracture mechanics assessment of the bypass pipe wall.

    Material data
    -------------
    Carbon steel similar to ASTM A516 Grade 60 at 155 °C:
    - Yield strength Sy   : 240 MPa (ambient, reduced ~207 MPa at 155 °C)
    - Fracture toughness  : Kic = 55 MPa√m  (lower shelf for C-Mn steel at 155 °C)
      Note: at 155 °C carbon steel is above the DBTT so toughness is adequate
            for normal loads, BUT the dynamic loading from bellows vibration
            could drive effective Kic toward lower values.

    Crack geometry
    --------------
    The initial defect is assumed to be a surface semi-elliptical crack
    (half-depth a, half-width c with a/c ≈ 1) oriented circumferentially.
    Geometry factor F = 1.12 (surface crack, edge-crack correction).

    Critical crack half-depth:
        a_c = (1/π) × [Kic / (F × σ)]²

    The through-wall condition is reached when a_c ≥ t/2 = 4.765 mm.
    Once the crack penetrates the wall, rapid unstable fracture follows.

    Parameters
    ----------
    applied_stress_mpa : combined stress from bypass_pipe_analysis()

    Returns
    -------
    dict
    """
    t_wall_mm = 9.53
    Kic = 55.0       # MPa√m
    F = 1.12         # surface crack geometry factor
    Sy = 240.0       # MPa, ambient yield (conservative)
    Sy_operating = 207.0  # MPa at 155 °C

    # a_c = (1/π)(Kic / (F·σ))²
    sigma = applied_stress_mpa
    a_c_m = (1.0 / math.pi) * (Kic / (F * sigma)) ** 2
    a_c_mm = a_c_m * 1000.0  # half-crack depth

    # Full through-wall crack (2 * half-depth)
    a_c_full_mm = 2 * a_c_mm

    # Confirmation via the core module (edge_crack geometry, Y=1.12)
    ccr = critical_crack_size(
        K_Ic_mpa_m05=Kic,
        applied_stress_mpa=sigma,
        geometry="edge_crack",
    )

    # Stress intensity at the 5 mm initial flaw (for FAD use)
    a_flaw_mm = 5.0
    ki = stress_intensity(
        stress_mpa=sigma,
        crack_mm=a_flaw_mm,
        geometry="edge_crack",
    )

    # Small-scale yielding check: (Kic/Sy)² should be >> crack size
    ssy_length_mm = (Kic / Sy) ** 2 * 1000  # mm

    failed_wall = a_c_mm >= (t_wall_mm / 2)

    notes = [
        f"Critical half-crack depth a_c = {a_c_mm:.1f} mm vs wall t = {t_wall_mm} mm.",
        f"{'THROUGH-WALL fracture predicted — pipe rupture expected.' if failed_wall else 'Crack contained within wall — LBB possible.'}",
        f"At the initial 5 mm flaw: K_I = {ki.K_I_mpa_m05:.1f} MPa√m vs Kic = {Kic} MPa√m.",
        f"Small-scale yielding length = {ssy_length_mm:.1f} mm — LEFM validity {'OK' if ssy_length_mm < 10 else 'marginal'}.",
        "Dynamic/cyclic loads from bellows vibration could reduce effective Kic substantially.",
        "Weld heat-affected zones (pipe-to-bellows welds) are the most probable crack initiation sites.",
        "No pre-service inspection was required under the 1974 UK regulatory regime.",
    ]

    return {
        "kic_mpa_sqrtm": Kic,
        "yield_strength_mpa": Sy,
        "geometry_factor_F": F,
        "applied_stress_mpa": round(sigma, 2),
        "critical_half_crack_mm": round(a_c_mm, 3),
        "critical_full_crack_mm": round(a_c_full_mm, 3),
        "wall_thickness_mm": t_wall_mm,
        "k_applied_at_5mm_flaw": round(ki.K_I_mpa_m05, 2),
        "failed_wall": failed_wall,
        "module_check_critical_mm": round(ccr.critical_crack_mm, 3),
        "notes": notes,
    }


# ──────────────────────────────────────────────────────────────────────────────
# 3.  FAD ASSESSMENT — BS 7910 / API 579
# ──────────────────────────────────────────────────────────────────────────────

def fad_assessment_study(applied_stress_mpa: float, flaw_depth_mm: float = 5.0) -> dict:
    """
    Level 1 FAD (Failure Assessment Diagram) per BS 7910 / API 579-1/ASME FFS-1.

    This represents what a competent engineer should have done prior to
    commissioning the bypass.  A 5 mm surface flaw is assumed — this is a
    realistic "acceptance threshold" defect that could survive a visual/MPI
    examination but would escape RT/UT if not specifically targeted.

    FAD co-ordinates
    ----------------
    Lr = σ_applied / σ_yield   (load ratio; proximity to plastic collapse)
    Kr = K_I / Kic             (toughness ratio; proximity to brittle fracture)

    Level 1 failure assessment line (BS 7910 §7.3.3):
        Kr_lim = (1 - 0.14 Lr²)(0.3 + 0.7 exp(-0.65 Lr⁶))

    A point (Lr, Kr) above the FAL is UNSAFE.

    Parameters
    ----------
    applied_stress_mpa : combined stress from bypass_pipe_analysis()
    flaw_depth_mm      : assumed surface flaw half-depth (default 5 mm)

    Returns
    -------
    dict
    """
    Kic = 55.0        # MPa√m
    Sy = 207.0        # MPa at operating temperature
    Su = 380.0        # MPa tensile strength (A516 Gr60 equiv)
    F = 1.12          # edge/surface crack geometry factor

    a_m = flaw_depth_mm / 1000.0  # convert mm → m
    K_applied = F * applied_stress_mpa * math.sqrt(math.pi * a_m)  # MPa√m

    Kr = K_applied / Kic
    Lr = applied_stress_mpa / Sy

    # BS 7910 Level 1 FAL
    Kr_lim = fad_level1_kr(Lr)
    safe = Kr <= Kr_lim

    # Safety factor: distance to FAL along Kr axis
    safety_factor = Kr_lim / Kr if Kr > 0 else float("inf")

    # Use the full fitness_for_service module for cross-check
    ffs = fad_assessment(
        crack_mm=flaw_depth_mm,
        applied_stress_mpa=applied_stress_mpa,
        K_Ic_mpa_m05=Kic,
        yield_mpa=Sy,
        tensile_mpa=Su,
        geometry="edge_crack",
        level=1,
        weld_residual_mpa=0.0,
    )

    if safe:
        conclusion = (
            f"FAD SAFE: point ({Lr:.3f}, {Kr:.3f}) lies BELOW the assessment line "
            f"(Kr_lim = {Kr_lim:.3f}). Safety factor = {safety_factor:.2f}. "
            "Under normal operating loads the 5 mm flaw is just tolerable — "
            "however the dynamic bellows loads shift the point above the FAL."
        )
    else:
        conclusion = (
            f"FAD UNSAFE: point ({Lr:.3f}, {Kr:.3f}) lies ABOVE the assessment line "
            f"(Kr_lim = {Kr_lim:.3f}). Safety factor = {safety_factor:.2f}. "
            "The combination of bending stress and a 5 mm flaw exceeds the fracture "
            "criterion — immediate risk of catastrophic fracture."
        )

    return {
        "flaw_depth_mm": flaw_depth_mm,
        "kic_mpa_sqrtm": Kic,
        "yield_strength_mpa": Sy,
        "K_applied_mpa_sqrtm": round(K_applied, 3),
        "Kr": round(Kr, 4),
        "Lr": round(Lr, 4),
        "Kr_limit": round(Kr_lim, 4),
        "safe": safe,
        "safety_factor": round(safety_factor, 3),
        "ffs_module_check": {
            "Kr": ffs.Kr,
            "Lr": ffs.Lr,
            "passed": ffs.passed,
            "margin": ffs.margin,
        },
        "conclusion": conclusion,
    }


# ──────────────────────────────────────────────────────────────────────────────
# 4.  BLEVE / VCE OVERPRESSURE ESTIMATE — TNT EQUIVALENCE
# ──────────────────────────────────────────────────────────────────────────────

def bleve_analysis() -> dict:
    """
    Estimate peak overpressure at various distances using TNT equivalence.

    Flixborough inventory
    ---------------------
    The plant held approximately 120 tonnes of cyclohexane at the time of
    the accident. Investigators (HSE report, 1975) estimated that ~40 tonnes
    formed the flammable vapour cloud, of which ~15 tonnes participated in the
    explosion. The total TNT-equivalent was assessed at ~15-16 tonnes.

    Cyclohexane combustion
    ----------------------
    C6H12 + 9 O2 → 6 CO2 + 6 H2O
    - Molar mass M          : 84.16 g/mol
    - Lower heat of combustion Hc : 3920 kJ/mol  (LHV)
    - Specific energy hc          : Hc / M = 3920 / 0.08416 = 46,578 kJ/kg

    TNT equivalence
    ---------------
    - TNT specific energy (QCFD)  : 4520 kJ/kg
    - Combustion efficiency η     : 3 % (typical for unconfined VCE, CCPS methods)
    - Participating mass          : 40 tonnes (vapour cloud fraction)

    W_TNT = η × m_cloud × hc / Q_TNT

    Hopkinson-Cranz scaling (Baker et al.)
    ----------------------------------------
    Scaled distance:  Z = R / W_TNT^(1/3)   [m/kg^(1/3)]
    Empirical overpressure (Brode approximation for Z > 0.5):
        ΔP = 0.84/Z + 3.0/Z² + 0.975 + 6.19/Z³   (bar, Z in m/kg^(1/3))
        (Kingery-Bulmash / Brode combined; valid Z = 0.5 – 40 m/kg^(1/3))

    Simplified overpressure correlation (ConWep / UFC 3-340-02):
        For hemispherical surface burst (VCE approximation):
        U_s ≈ 6.7/Z³ + 1.0/Z²  (MPa, approximate)
    We use the Brode polynomial form as it matches historical VCE data better.

    Returns
    -------
    dict
    """
    # ── Inventory and energetics ───────────────────────────────────────────────
    m_total_tonnes = 120.0          # total plant cyclohexane
    m_cloud_tonnes = 40.0           # vapour cloud (HSE estimate)
    M_mol = 84.16e-3                # kg/mol
    H_c_kJ_mol = 3920.0            # kJ/mol (LHV)
    Q_tnt_kJ_kg = 4520.0           # kJ/kg TNT
    eta = 0.03                      # 3% combustion efficiency (unconfined VCE)

    h_c_kJ_kg = H_c_kJ_mol / M_mol                      # 46,578 kJ/kg
    m_cloud_kg = m_cloud_tonnes * 1000.0

    W_tnt_kg = eta * m_cloud_kg * h_c_kJ_kg / Q_tnt_kJ_kg

    # ── Brode / Baker-Strehlow overpressure at distance R ─────────────────────
    def brode_overpressure_kpa(R_m: float, W_kg: float) -> float:
        """
        Brode (1955) polynomial for free-air burst, converted to kPa.
        ΔP_bar = 0.84/Z + 3.0/Z^2 + 6.19/Z^3 - 0.975  (far field, Z > 2)
        For Z < 2 (near field): ΔP_bar = 6.7/Z^3 + 1.0/Z^2
        Z = R / W^(1/3)  [m / kg^(1/3)]
        """
        Z = R_m / (W_kg ** (1.0 / 3.0))
        if Z <= 0:
            return float("inf")
        if Z < 2.0:
            # Near field
            dP_bar = 6.7 / Z ** 3 + 1.0 / Z ** 2
        else:
            # Far field Brode
            dP_bar = 0.84 / Z + 3.0 / Z ** 2 + 6.19 / Z ** 3 - 0.0975
        dP_kpa = max(0.0, dP_bar * 100.0)  # bar → kPa
        return round(dP_kpa, 1)

    op_100m = brode_overpressure_kpa(100.0, W_tnt_kg)
    op_200m = brode_overpressure_kpa(200.0, W_tnt_kg)
    op_400m = brode_overpressure_kpa(400.0, W_tnt_kg)
    op_800m = brode_overpressure_kpa(800.0, W_tnt_kg)

    # ── Damage thresholds (historical / Strehlow & Baker) ─────────────────────
    damage_thresholds = {
        "glass_breakage_kpa": 3.0,
        "minor_structural_damage_kpa": 7.0,
        "serious_structural_damage_kpa": 35.0,
        "total_building_destruction_kpa": 70.0,
        "severe_lung_damage_kpa": 200.0,
    }

    notes = [
        f"Cyclohexane specific energy: {h_c_kJ_kg:.0f} kJ/kg (LHV).",
        f"TNT equivalent mass: {W_tnt_kg:.0f} kg ({W_tnt_kg/1000:.2f} tonnes) "
        f"at η = {eta*100:.0f}% VCE efficiency.",
        f"Historical HSE estimate: ~15,000–16,000 kg TNT equivalent (our model: {W_tnt_kg:.0f} kg).",
        f"Overpressure at 100 m: {op_100m} kPa — {'exceeds lethal threshold (>200 kPa)' if op_100m > 200 else 'severe structural damage'}.",
        f"Overpressure at 200 m: {op_200m} kPa — historical observation ~70 kPa severe damage.",
        f"Overpressure at 400 m: {op_400m} kPa — {'building destruction expected' if op_400m > 35 else 'serious structural damage'}.",
        "Model accuracy: TNT equivalence over-predicts near-field, under-predicts far-field for VCEs.",
        "Baker-Strehlow-Tang (BST) model recommended for detailed VCE studies.",
        "No consequence analysis was performed prior to the Flixborough modification.",
    ]

    return {
        "inventory_tonnes": m_total_tonnes,
        "cloud_mass_tonnes": m_cloud_tonnes,
        "cyclohexane_energy_kj_kg": round(h_c_kJ_kg, 0),
        "combustion_efficiency_pct": eta * 100,
        "tnt_equivalent_kg": round(W_tnt_kg, 1),
        "tnt_equivalent_tonnes": round(W_tnt_kg / 1000, 3),
        "overpressure_at_100m_kpa": op_100m,
        "overpressure_at_200m_kpa": op_200m,
        "overpressure_at_400m_kpa": op_400m,
        "overpressure_at_800m_kpa": op_800m,
        "damage_thresholds": damage_thresholds,
        "historical_observation": "~70 kPa severe structural damage at 200 m (Flixborough Disaster Report, HSE 1975)",
        "notes": notes,
    }


# ──────────────────────────────────────────────────────────────────────────────
# 5.  LESSONS LEARNED
# ──────────────────────────────────────────────────────────────────────────────

def lessons_learned() -> list:
    """
    Engineering lessons from the Flixborough disaster (June 1974).
    Each entry covers category, lesson, applicable standard, and modern requirement.

    Returns
    -------
    list of dict
    """
    return [
        {
            "id": 1,
            "category": "Management of Change (MOC)",
            "lesson": (
                "The bypass was installed in a matter of days, approved verbally "
                "by the Works Engineer (not a qualified mechanical engineer). "
                "No written engineering analysis was prepared. The modification "
                "changed fundamental pipe loads, support conditions, and "
                "flexibility — none of which were re-evaluated."
            ),
            "standard_requirement": "ASME B31.3 §319 — flexibility and stress analysis required for piping modifications",
            "modern_requirement": (
                "API 510 §6.3 / OSHA 29 CFR 1910.119 PSM element 'MOC': "
                "Any modification to pressure-containing equipment requires written "
                "engineering review, hazard assessment, and sign-off by a competent "
                "mechanical engineer before implementation."
            ),
        },
        {
            "id": 2,
            "category": "Pipe Flexibility Analysis",
            "lesson": (
                "The 20-inch bypass was installed with bellows at each end to "
                "accommodate thermal movement. However, the dogleg geometry created "
                "an in-plane bending moment that was transmitted directly to the "
                "bellows — which were not designed or rated for lateral loads. "
                "No flexibility calculation (Caesar II-equivalent or manual) was performed."
            ),
            "standard_requirement": "ASME B31.3 §319.4.1 — piping systems shall have sufficient flexibility",
            "modern_requirement": (
                "ASME B31.3 §319 / EN 13480-3 §12: Formal Caesar II or equivalent "
                "pipe stress analysis mandatory for all process piping modifications. "
                "Bellows manufacturers' lateral load ratings must not be exceeded."
            ),
        },
        {
            "id": 3,
            "category": "Structural Integrity / Bellows Design",
            "lesson": (
                "The expansion bellows used were standard axial-compression units "
                "rated for axial movement only. The calculated lateral (shear) force "
                "on each bellows — approximately 194 kN — vastly exceeded the design "
                "envelope of these components. Bellows failure, not pipe rupture, "
                "may have been the initiating event."
            ),
            "standard_requirement": "EJMA (Expansion Joint Manufacturers Association) standards — lateral deflection limits",
            "modern_requirement": (
                "ASME B31.3 §319.2.2 / EJMA 9th edition: Expansion joints must be "
                "selected for the actual combined load case (axial + lateral + angular). "
                "Pressure thrust must be restrained by tie-rods or adjacent pipe supports."
            ),
        },
        {
            "id": 4,
            "category": "Material Selection and Geometry",
            "lesson": (
                "The bypass used 20-inch pipe to connect reactor nozzles designed "
                "for 28-inch (711 mm) connections. The pipe section ratio and "
                "unsupported span were completely different from the design intent. "
                "No formal stress-intensification factor was calculated for the bends."
            ),
            "standard_requirement": "BS 5500 (1972) — geometric mismatch analysis; ASME B31.3 Appendix D — SIF for fittings",
            "modern_requirement": (
                "ASME B31.3 Appendix D / EN 13480-3 Annex C: Stress intensification "
                "factors (SIF) are mandatory for all bends, elbows, and reducers. "
                "Geometric transitions must be reviewed against fatigue and flexibility criteria."
            ),
        },
        {
            "id": 5,
            "category": "Inspection and Defect Detection",
            "lesson": (
                "A vertical crack was discovered in reactor No. 5 in March 1974. "
                "Rather than investigating the root cause (stress-corrosion cracking "
                "from nitrate contamination), the reactor was simply bypassed. "
                "The bypass pipe itself received no pre-service NDE inspection."
            ),
            "standard_requirement": "BS PD 5500 Appendix D — in-service inspection of pressure vessels",
            "modern_requirement": (
                "API 510 §6.5 / API 579-1 Part 3: Defect fitness-for-service assessment "
                "required before continued operation. Root cause analysis mandatory. "
                "Pre-service RT/UT of all new welded joints ≥ 150 mm nominal pipe size."
            ),
        },
        {
            "id": 6,
            "category": "HAZOP / Process Hazard Analysis",
            "lesson": (
                "No HAZOP or quantitative risk assessment was carried out on the "
                "bypass modification. The explosion risks associated with releasing "
                "cyclohexane inventory (flash point −17 °C, boiling point 81 °C) "
                "at 155 °C and 8.8 bar were never formally evaluated."
            ),
            "standard_requirement": "IChemE HAZOP Guidelines (1977 — published after the disaster); the methodology existed",
            "modern_requirement": (
                "OSHA PSM 29 CFR 1910.119 / SEVESO III Directive: HAZOP required for "
                "all modifications to covered processes. Consequence modelling (VCE, "
                "BLEVE, fireball) required where flammable inventories exceed OSHA "
                "threshold quantities (cyclohexane TQ = 15,000 lb = 6,800 kg)."
            ),
        },
        {
            "id": 7,
            "category": "Consequence Analysis — VCE / BLEVE",
            "lesson": (
                "No overpressure modelling was performed. Had a TNT-equivalence "
                "calculation (or Baker-Strehlow-Tang VCE model) been applied, "
                "the 15-tonne TNT equivalent would have shown that the plant "
                "control room and site office — located within 100 m — could "
                "be totally destroyed. Fatalities could have been anticipated."
            ),
            "standard_requirement": "No UK regulatory requirement for consequence analysis existed in 1974",
            "modern_requirement": (
                "CCPS 'Guidelines for Chemical Process Quantitative Risk Analysis' / "
                "HSE 'Reducing Risks, Protecting People' (R2P2): Consequence modelling "
                "required for siting decisions. Congested process areas impose 3× "
                "higher VCE efficiency than open-air release."
            ),
        },
        {
            "id": 8,
            "category": "Regulatory Framework",
            "lesson": (
                "In 1974 the UK had no equivalent of a modern Process Safety "
                "Management (PSM) standard. The Factories Act 1961 required "
                "equipment to be 'safe' but did not mandate written engineering "
                "analysis, independent design review, or formal MOC procedures. "
                "The Flixborough disaster directly prompted the Health and Safety "
                "at Work Act 1974 (enacted just weeks later) and the subsequent "
                "CIMAH regulations (1984)."
            ),
            "standard_requirement": "Factories Act 1961 (UK) — general duty of care; no specific process safety requirements",
            "modern_requirement": (
                "UK COMAH Regulations 2015 / EU SEVESO III Directive 2012/18/EU: "
                "Major hazard sites must prepare Safety Reports, demonstrate ALARP, "
                "and have independent review by the Competent Authority (HSE + EA). "
                "Written MOC, HAZOP, and quantitative risk assessment are now legal duties."
            ),
        },
        {
            "id": 9,
            "category": "Emergency Response and Siting",
            "lesson": (
                "The plant control room and offices were within the blast-damage "
                "zone. 18 of the 28 fatalities occurred in the control room, which "
                "was demolished by the explosion. No emergency shutdown was possible "
                "as the control room personnel were killed in the initial blast."
            ),
            "standard_requirement": "No formal blast-resistant control room standard existed in UK industry in 1974",
            "modern_requirement": (
                "API 752 'Management of Hazards Associated with Location of Process "
                "Plant Buildings' / ASCE blast-resistant design standards: Occupied "
                "buildings must be sited and designed using QRA. Blast-resistant "
                "construction required where 1-in-10,000 probability of overpressure "
                "> 0.5 psi. Emergency shutdown must be operable from a safe location."
            ),
        },
        {
            "id": 10,
            "category": "Competent Person / Engineering Qualification",
            "lesson": (
                "The decision to install the bypass was made by the Works Engineer, "
                "who held a chemistry degree, not a mechanical engineering qualification. "
                "No independent mechanical engineering review was sought. The drawing "
                "for the bypass was reportedly sketched on a piece of paper the evening "
                "before fabrication began."
            ),
            "standard_requirement": "No statutory requirement for a chartered mechanical engineer to approve piping modifications in UK (1974)",
            "modern_requirement": (
                "UK Engineering Council / IMechE: Modifications to pressure systems "
                "must be designed, reviewed, and approved by a Chartered Engineer "
                "with appropriate mechanical/process engineering competence. "
                "Pressure Systems Safety Regulations 2000 (PSSR 2000) now require "
                "a 'Written Scheme of Examination' approved by a competent person."
            ),
        },
    ]


# ──────────────────────────────────────────────────────────────────────────────
# 6.  MAIN — RUN ALL ANALYSES
# ──────────────────────────────────────────────────────────────────────────────

def run_case_study() -> dict:
    """
    Execute the complete Flixborough engineering case study.

    Runs all five analyses in sequence (pipe stress → fracture → FAD → BLEVE → lessons)
    and assembles a consolidated results dictionary suitable for JSON serialisation.

    Returns
    -------
    dict — combined results with event metadata and engineering conclusions.
    """
    pipe = bypass_pipe_analysis()
    crack = critical_crack_analysis(pipe["combined_stress_mpa"])
    fad = fad_assessment_study(pipe["combined_stress_mpa"])
    bleve = bleve_analysis()
    lessons = lessons_learned()

    # ── Headline engineering verdict ──────────────────────────────────────────
    # Determine overall risk colour
    margin = pipe["design_margin"]
    if margin < 0.8:
        risk_level = "CRITICAL — stress exceeds code allowable"
    elif margin < 1.0:
        risk_level = "HIGH — marginal code compliance"
    elif margin < 1.2:
        risk_level = "MODERATE — limited safety margin"
    else:
        risk_level = "LOW — adequate margin under static loads"

    conclusion = (
        "MatSEng retroactive analysis confirms that the Flixborough bypass assembly "
        f"was critically under-designed under combined loading (design margin = {margin:.2f}). "
        "The hoop stress alone was within allowable limits, but the lateral bellows "
        f"thrust imposed a bending stress of {pipe['bending_stress_estimate_mpa']:.1f} MPa, "
        f"driving the combined stress to {pipe['combined_stress_mpa']:.1f} MPa "
        f"(allowable {pipe['allowable_stress_mpa']} MPa). "
        f"LEFM analysis shows that a surface crack of {crack['critical_half_crack_mm']:.1f} mm "
        f"depth ({crack['wall_thickness_mm']} mm wall) would be critical at this stress level. "
        f"The FAD assessment is {'UNSAFE' if not fad['safe'] else 'SAFE'} for a 5 mm flaw. "
        f"The resulting VCE (TNT equivalent {bleve['tnt_equivalent_kg']:.0f} kg) would "
        f"generate {bleve['overpressure_at_200m_kpa']} kPa at 200 m, consistent with "
        "the observed total destruction of the Nypro plant. "
        "All these outcomes would have been predictable using the engineering tools "
        "and standards that existed in 1974."
    )

    return {
        "event": "Flixborough Disaster",
        "date": "1 June 1974",
        "location": "Nypro (UK) Ltd, Flixborough, Lincolnshire, England",
        "casualties": {"fatalities": 28, "injuries": 36},
        "risk_level": risk_level,
        "pipe_analysis": pipe,
        "fracture_analysis": crack,
        "fad_assessment": fad,
        "bleve_analysis": bleve,
        "lessons_learned": lessons,
        "conclusion": conclusion,
        "references": [
            "HSE (1975) The Flixborough Disaster: Report of the Court of Inquiry. HMSO London.",
            "Lees, F.P. (1996) Loss Prevention in the Process Industries, 2nd ed. Butterworth-Heinemann.",
            "ASME B31.3-2022 Process Piping.",
            "BS 7910:2019 Guide to methods for assessing the acceptability of flaws in metallic structures.",
            "API 579-1/ASME FFS-1 (2021) Fitness-For-Service.",
            "Baker, W.E. et al. (1983) Explosion Hazards and Evaluation. Elsevier.",
            "CCPS (1994) Guidelines for Evaluating the Characteristics of Vapor Cloud Explosions, Flash Fires and BLEVEs.",
        ],
    }


# ──────────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import json

    print("=" * 70)
    print("  FLIXBOROUGH DISASTER — MatSEng Engineering Case Study")
    print("  1 June 1974 | Nypro (UK) Ltd | 28 fatalities")
    print("=" * 70)

    results = run_case_study()

    # Print a readable summary before the full JSON
    p = results["pipe_analysis"]
    c = results["fracture_analysis"]
    f = results["fad_assessment"]
    b = results["bleve_analysis"]

    print(f"\n[1] BYPASS PIPE STRESS ANALYSIS")
    print(f"    Hoop stress       : {p['hoop_stress_mpa']:.1f} MPa")
    print(f"    Bending stress    : {p['bending_stress_estimate_mpa']:.1f} MPa")
    print(f"    Combined stress   : {p['combined_stress_mpa']:.1f} MPa")
    print(f"    Allowable (ASME)  : {p['allowable_stress_mpa']} MPa")
    print(f"    Design margin     : {p['design_margin']:.3f}")
    print(f"    Code PASS/FAIL    : {'PASS' if p['passed_original'] else 'FAIL'}")

    print(f"\n[2] CRITICAL CRACK SIZE (LEFM)")
    print(f"    Applied stress    : {c['applied_stress_mpa']:.1f} MPa")
    print(f"    Critical a_c      : {c['critical_half_crack_mm']:.2f} mm (half-depth)")
    print(f"    Wall thickness    : {c['wall_thickness_mm']} mm")
    print(f"    Through-wall?     : {c['failed_wall']}")

    print(f"\n[3] FAD ASSESSMENT (BS 7910 Level 1)")
    print(f"    Flaw depth        : {f['flaw_depth_mm']} mm")
    print(f"    Lr                : {f['Lr']:.4f}")
    print(f"    Kr                : {f['Kr']:.4f}  (limit {f['Kr_limit']:.4f})")
    print(f"    SAFE?             : {f['safe']}  (factor {f['safety_factor']:.3f})")

    print(f"\n[4] VCE OVERPRESSURE (TNT EQUIVALENCE)")
    print(f"    TNT equivalent    : {b['tnt_equivalent_kg']:.0f} kg  ({b['tnt_equivalent_tonnes']:.2f} t)")
    print(f"    ΔP at 100 m       : {b['overpressure_at_100m_kpa']} kPa")
    print(f"    ΔP at 200 m       : {b['overpressure_at_200m_kpa']} kPa  (hist. ~70 kPa)")
    print(f"    ΔP at 400 m       : {b['overpressure_at_400m_kpa']} kPa")

    print(f"\n[5] LESSONS LEARNED: {len(results['lessons_learned'])} items")

    print(f"\n[CONCLUSION]")
    print(f"    {results['conclusion']}")

    print(f"\n{'='*70}")
    print("Full JSON output:")
    print(json.dumps(results, indent=2, default=str))
