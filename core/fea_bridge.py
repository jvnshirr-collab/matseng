"""
FEA Bridge — Analytical stress analysis and ASME VIII Div 2 stress linearization.

Implements:
1. Closed-form stress solutions for common pressure vessel geometries
   (cylinder, sphere, nozzle, flat head, cone)
2. Stress linearization per ASME VIII Div 2 Annex 5.A (SCL method)
3. Stress classification: Pm, Pb, PL, Q, F categories
4. Code compliance checks per §5.2.2

For production FEA (Calculix/FEniCSx), the linearize_stress_path() function
accepts arrays of raw FEA stress components along a classification line (SCL).

References:
  ASME VIII Div 2 §4.3, §5.2, Annex 5.A (2021 edition)
  WRC 429 — Stress classification in pressure vessels
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Optional

from core.exceptions import InvalidInputError, CalculationError
from core.logging import get_logger

log = get_logger(__name__)


# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------

@dataclass
class StressState:
    """3D stress state at a point."""
    sigma_x: float = 0.0   # MPa
    sigma_y: float = 0.0
    sigma_z: float = 0.0
    tau_xy:  float = 0.0
    tau_yz:  float = 0.0
    tau_xz:  float = 0.0

    def principal_stresses(self) -> tuple[float, float, float]:
        """Compute 3 principal stresses via cubic eigenvalue (simplified for axisymmetric)."""
        # For axisymmetric (sigma_x=hoop, sigma_y=axial, sigma_z=radial, shear≈0)
        # use direct eigenvalue of symmetric 3x3
        import numpy as np
        mat = [
            [self.sigma_x, self.tau_xy, self.tau_xz],
            [self.tau_xy, self.sigma_y, self.tau_yz],
            [self.tau_xz, self.tau_yz, self.sigma_z],
        ]
        eigs = sorted(float(e) for e in __import__('numpy').linalg.eigvalsh(mat))
        return eigs[2], eigs[1], eigs[0]  # S1 >= S2 >= S3

    def von_mises(self) -> float:
        """Von Mises equivalent stress."""
        s1, s2, s3 = self.principal_stresses()
        return math.sqrt(0.5 * ((s1-s2)**2 + (s2-s3)**2 + (s3-s1)**2))

    def tresca(self) -> float:
        """Tresca (max shear stress intensity = S1 - S3)."""
        s1, _, s3 = self.principal_stresses()
        return s1 - s3


@dataclass
class LinearizedStress:
    """
    Linearized stress result from ASME VIII Div 2 Annex 5.A.
    """
    Pm_mpa:   float          # General primary membrane
    Pb_mpa:   float          # Primary bending
    PL_mpa:   float          # Local primary membrane
    Q_mpa:    float          # Secondary stress range
    F_mpa:    float = 0.0    # Peak (for fatigue only)
    path_length_mm: float = 0.0
    n_points: int = 0


@dataclass
class StressAssessmentResult:
    """ASME VIII Div 2 §5.2.2 stress assessment result."""
    # Computed stress intensities
    Pm_intensity: float
    PmPb_intensity: float
    PmPbQ_intensity: float

    # Allowable limits
    S_allowable: float        # S (basic allowable stress at temperature)
    S_1_5: float              # 1.5 × S  (membrane + bending limit)
    S_3:   float              # 3 × S = SPS (secondary stress range limit)

    # Pass/fail
    Pm_pass:    bool
    PmPb_pass:  bool
    PmPbQ_pass: bool

    # Component metadata
    component: str = ""
    notes: list[str] = field(default_factory=list)

    @property
    def all_pass(self) -> bool:
        return self.Pm_pass and self.PmPb_pass and self.PmPbQ_pass

    @property
    def governing_safety_factor(self) -> float:
        """Minimum safety factor across all checks."""
        sf_Pm   = self.S_allowable / max(self.Pm_intensity, 1e-9)
        sf_PmPb = self.S_1_5       / max(self.PmPb_intensity, 1e-9)
        sf_PmPbQ= self.S_3          / max(self.PmPbQ_intensity, 1e-9)
        return round(min(sf_Pm, sf_PmPb, sf_PmPbQ), 3)


@dataclass
class GeometryStressResult:
    """Stress result for an analytical geometry."""
    geometry: str
    location: str
    hoop_stress_mpa:   float
    axial_stress_mpa:  float
    radial_stress_mpa: float
    von_mises_mpa:     float
    stress_intensity_mpa: float   # Tresca = S1 - S3
    classification:    str        # "Pm", "PL", "Pb"
    formula_used:      str = ""
    notes:             str = ""


# ---------------------------------------------------------------------------
# Part 1: Analytical stress solutions
# ---------------------------------------------------------------------------

def cylindrical_shell_stress(
    P_mpa:       float,
    Ri_mm:       float,
    t_mm:        float,
    include_thermal: bool = False,
    delta_T_c:   float = 0.0,
    alpha_per_c: float = 12e-6,
    E_gpa:       float = 200.0,
    nu:          float = 0.3,
) -> dict[str, GeometryStressResult]:
    """
    Lame equations for a thick-walled cylinder under internal pressure.

    Computes stresses at:
    - Inside surface (r = Ri)   → highest hoop stress (Pm or PL)
    - Mid-wall  (r = Ri + t/2)  → representative Pm
    - Outside surface (r = Ro)  → lowest hoop stress

    Args:
        P_mpa:       Internal pressure (MPa)
        Ri_mm:       Inside radius (mm)
        t_mm:        Wall thickness (mm)
        include_thermal: Add thermal hoop stress (optional)
        delta_T_c:   Temperature gradient across wall (°C), outer - inner
        alpha_per_c: Coefficient of thermal expansion (1/°C)
        E_gpa:       Elastic modulus (GPa)
        nu:          Poisson's ratio
    """
    if t_mm <= 0 or Ri_mm <= 0:
        raise InvalidInputError("Ri and t must be positive")
    if P_mpa < 0:
        raise InvalidInputError("Pressure must be non-negative")

    Ro = Ri_mm + t_mm
    K  = Ro / Ri_mm   # ratio

    results = {}
    locations = {
        "inside":  Ri_mm,
        "mid":     (Ri_mm + Ro) / 2.0,
        "outside": Ro,
    }

    for loc_name, r in locations.items():
        # Lame thick-wall formulas
        sigma_hoop   = P_mpa * Ri_mm**2 / (Ro**2 - Ri_mm**2) * (1 + Ro**2 / r**2)
        sigma_radial = P_mpa * Ri_mm**2 / (Ro**2 - Ri_mm**2) * (1 - Ro**2 / r**2)
        sigma_axial  = P_mpa * Ri_mm**2 / (Ro**2 - Ri_mm**2)   # closed-end axial

        # Thermal stress (if requested): linear gradient assumption
        if include_thermal and delta_T_c != 0:
            E = E_gpa * 1000  # MPa
            # Simplified: thermal hoop = -E*alpha*dT/(2*(1-nu)) for linear gradient
            sigma_thermal = -E * alpha_per_c * delta_T_c / (2 * (1 - nu))
            # Sign: negative dT (outer cooler) → compressive at inside
            sigma_hoop  += sigma_thermal
            sigma_axial += sigma_thermal * 0.5

        # Von Mises & Tresca
        s1 = sigma_hoop
        s2 = sigma_axial
        s3 = sigma_radial
        vm = math.sqrt(0.5 * ((s1-s2)**2 + (s2-s3)**2 + (s3-s1)**2))
        tresca = max(s1, s2, s3) - min(s1, s2, s3)

        classification = "Pm"
        if loc_name == "inside":
            classification = "PL"   # Peak at inside surface → local primary

        results[loc_name] = GeometryStressResult(
            geometry="Thick-walled cylinder",
            location=f"{loc_name} surface (r={r:.1f} mm)",
            hoop_stress_mpa=round(sigma_hoop, 2),
            axial_stress_mpa=round(sigma_axial, 2),
            radial_stress_mpa=round(sigma_radial, 2),
            von_mises_mpa=round(vm, 2),
            stress_intensity_mpa=round(tresca, 2),
            classification=classification,
            formula_used="Lame (ASME VIII Div 2 §4.3.3)",
            notes=(
                f"K={K:.3f} (Ro/Ri). "
                + ("Thick wall (K>1.1)" if K > 1.1 else "Thin wall approximation valid")
            ),
        )

    return results


def nozzle_junction_stress(
    P_mpa:       float,
    vessel_Ri_mm: float,
    vessel_t_mm: float,
    nozzle_Ri_mm: float,
    nozzle_t_mm: float,
) -> dict[str, float]:
    """
    Approximate stress concentration at a nozzle-to-shell junction.
    Uses the WRC-107 stress indices (simplified, for quick screening).

    Returns peak stress intensity at the nozzle-shell junction.
    """
    if vessel_Ri_mm <= 0 or nozzle_Ri_mm <= 0:
        raise InvalidInputError("Radii must be positive")

    # Vessel membrane stress (hoop)
    sigma_m = P_mpa * vessel_Ri_mm / vessel_t_mm  # thin-wall

    # Stress concentration factor at nozzle (Bijlaard / WRC-107 simplified)
    # SCF ≈ 1 + 2*(d/D)^0.5  where d = nozzle OD, D = vessel OD
    d_D_ratio = nozzle_Ri_mm / vessel_Ri_mm
    scf = 1.0 + 2.0 * math.sqrt(d_D_ratio)

    peak_stress = sigma_m * scf

    # Area replacement check (ASME VIII UG-37)
    # Required area A = d * t_req (= d * PR/(SE-0.6P) simplified)
    t_req = P_mpa * vessel_Ri_mm / (138.0 * 1.0 - 0.6 * P_mpa)  # S=138 MPa, E=1
    area_required = 2 * nozzle_Ri_mm * t_req
    # Area available: vessel thickening + nozzle neck
    area_available = (vessel_t_mm - t_req) * 2 * nozzle_Ri_mm + nozzle_t_mm * 2 * nozzle_Ri_mm
    area_ratio = area_available / max(area_required, 1e-9)

    return {
        "vessel_membrane_stress_mpa": round(sigma_m, 2),
        "stress_concentration_factor": round(scf, 3),
        "peak_stress_mpa": round(peak_stress, 2),
        "area_required_mm2": round(area_required, 1),
        "area_available_mm2": round(area_available, 1),
        "area_ratio": round(area_ratio, 3),
        "reinforcement_adequate": area_ratio >= 1.0,
        "classification": "PL + Pb (local junction)",
        "notes": "WRC-107 simplified; use full FEA for Class 1/safety-related components",
    }


def flat_head_stress(
    P_mpa: float,
    D_mm:  float,
    t_mm:  float,
    C:     float = 0.33,
) -> dict[str, float]:
    """
    Flat plate / flat head bending stress (ASME VIII UG-34).
    sigma_max = C * P * (D/t)²
    C = 0.33 for simply-supported, 0.20 for clamped-edge head.
    """
    if D_mm <= 0 or t_mm <= 0:
        raise InvalidInputError("D and t must be positive")

    sigma_max = C * P_mpa * (D_mm / t_mm) ** 2
    # Required thickness: t = d * sqrt(C*P/S)
    S = 138.0  # assume 138 MPa allowable
    t_req = D_mm * math.sqrt(C * P_mpa / S)

    return {
        "max_bending_stress_mpa": round(sigma_max, 2),
        "required_thickness_mm": round(t_req, 2),
        "actual_thickness_mm": t_mm,
        "t_ratio": round(t_mm / t_req, 3),
        "classification": "Pb (primary bending)",
        "formula": f"sigma = C*P*(D/t)² = {C}*{P_mpa}*({D_mm}/{t_mm})²",
        "notes": f"C={C} ({'simply-supported' if C == 0.33 else 'clamped'} edge)",
        "passes": t_mm >= t_req,
    }


def conical_transition_stress(
    P_mpa: float,
    D_mm:  float,
    t_mm:  float,
    half_angle_deg: float,
) -> dict[str, float]:
    """
    Conical section stress (ASME VIII UG-32(g)).
    sigma_hoop = P * D / (2 * t * cos(alpha))
    """
    if half_angle_deg >= 60:
        raise InvalidInputError("Half-angle must be < 60° for conical section")
    alpha_rad = math.radians(half_angle_deg)
    cos_a = math.cos(alpha_rad)

    sigma_hoop = P_mpa * D_mm / (2 * t_mm * cos_a)
    # Required thickness
    S, E = 138.0, 1.0
    t_req = P_mpa * D_mm / (2 * cos_a * (S * E - 0.6 * P_mpa))

    return {
        "hoop_stress_mpa": round(sigma_hoop, 2),
        "half_angle_deg": half_angle_deg,
        "cos_alpha": round(cos_a, 4),
        "required_thickness_mm": round(t_req, 2),
        "actual_thickness_mm": t_mm,
        "passes": t_mm >= t_req,
        "formula": "t = P*D / (2*cos(α)*(S*E - 0.6*P))  [ASME UG-32(g)]",
    }


# ---------------------------------------------------------------------------
# Part 2: Stress classification along SCL (Stress Classification Line)
# ---------------------------------------------------------------------------

def linearize_stress_path(
    stresses_along_path: list[dict],
    path_length_mm: float,
) -> LinearizedStress:
    """
    Linearize stresses along a Stress Classification Line (SCL) per ASME VIII Div 2 Annex 5.A.

    Args:
        stresses_along_path: List of dicts at equally-spaced points along the path,
                              each dict must have keys: 'sigma_x', 'sigma_y', 'sigma_z',
                              optionally 'tau_xy', 'tau_yz', 'tau_xz'.
                              Convention: x = through-thickness, y = hoop, z = axial.
        path_length_mm: Total SCL length (wall thickness, mm).

    Returns:
        LinearizedStress with Pm, Pb, Q components.

    Method:
        Membrane stress  = (1/t) * integral(sigma, 0, t)  — numerically
        Bending stress   = (6/t²) * integral(sigma * (x - t/2), 0, t)
        Q (secondary)    = peak_stress - membrane - bending
    """
    import numpy as np

    n = len(stresses_along_path)
    if n < 3:
        raise InvalidInputError("Need at least 3 points along SCL path")

    t = path_length_mm
    x = np.linspace(0, t, n)  # positions along path (0=inside, t=outside)

    def to_arr(key: str) -> np.ndarray:
        return np.array([p.get(key, 0.0) for p in stresses_along_path])

    sx = to_arr("sigma_x")
    sy = to_arr("sigma_y")
    sz = to_arr("sigma_z")

    # Membrane (average through thickness)
    def membrane(arr):
        return float(np.trapz(arr, x)) / t

    sx_m = membrane(sx)
    sy_m = membrane(sy)
    sz_m = membrane(sz)

    # Bending (linear part of distribution)
    xi = x - t / 2.0   # centred coordinate

    def bending_at_surface(arr, arr_m):
        # bending = (12/t³) * integral((sigma - sigma_m) * xi, 0, t) * (t/2)
        integrand = (arr - arr_m) * xi
        coeff = 12.0 / t**3
        bending_coeff = coeff * float(np.trapz(integrand, x))
        return bending_coeff * (t / 2.0)  # value at surface

    sx_b = bending_at_surface(sx, sx_m)
    sy_b = bending_at_surface(sy, sy_m)
    sz_b = bending_at_surface(sz, sz_m)

    # Stress intensities (Tresca-based, per ASME Annex 5.A)
    def intensity(sig_x, sig_y, sig_z):
        s1, s2, s3 = sorted([sig_x, sig_y, sig_z], reverse=True)
        return s1 - s3

    Pm_intensity = intensity(sx_m, sy_m, sz_m)
    PmPb_intensity = intensity(sx_m + sx_b, sy_m + sy_b, sz_m + sz_b)

    # Q = peak stress - (membrane + bending)
    Q_vals = [
        intensity(
            stresses_along_path[i].get("sigma_x", 0) - (sx_m + sx_b * (2*x[i]/t - 1)),
            stresses_along_path[i].get("sigma_y", 0) - (sy_m + sy_b * (2*x[i]/t - 1)),
            stresses_along_path[i].get("sigma_z", 0) - (sz_m + sz_b * (2*x[i]/t - 1)),
        )
        for i in range(n)
    ]
    Q_max = float(max(Q_vals))

    return LinearizedStress(
        Pm_mpa=round(Pm_intensity, 2),
        Pb_mpa=round(PmPb_intensity - Pm_intensity, 2),
        PL_mpa=round(Pm_intensity, 2),  # for local primary, use Pm as lower bound
        Q_mpa=round(Q_max, 2),
        path_length_mm=t,
        n_points=n,
    )


# ---------------------------------------------------------------------------
# Part 3: ASME VIII Div 2 §5.2.2 stress checks
# ---------------------------------------------------------------------------

def assess_stress_asme_div2(
    lin: LinearizedStress,
    S_allowable_mpa: float,
    component: str = "vessel",
    is_local: bool = False,
) -> StressAssessmentResult:
    """
    ASME VIII Div 2 §5.2.2 stress category checks.

    Stress limits:
        Pm          ≤ S
        Pm + Pb     ≤ 1.5 × S
        PL          ≤ 1.5 × S  (if local)
        Pm + Pb + Q ≤ 3 × S   (SPS range)

    Args:
        lin:             LinearizedStress from linearize_stress_path()
        S_allowable_mpa: Basic allowable stress S at design temperature (MPa)
        component:       Component description
        is_local:        True → use PL limit (1.5S) instead of general Pm limit (S)
    """
    if S_allowable_mpa <= 0:
        raise InvalidInputError("S_allowable must be positive")

    S    = S_allowable_mpa
    S15  = 1.5 * S
    SPS  = 3.0 * S

    Pm_intensity   = lin.Pm_mpa
    PmPb_intensity = lin.Pm_mpa + lin.Pb_mpa
    PmPbQ_intensity= lin.Pm_mpa + lin.Pb_mpa + lin.Q_mpa

    # If local, use 1.5S for PL check
    if is_local:
        Pm_limit  = S15
        Pm_note   = f"PL ≤ 1.5×S = {S15:.1f} MPa (local primary membrane)"
    else:
        Pm_limit  = S
        Pm_note   = f"Pm ≤ S = {S:.1f} MPa (general primary membrane)"

    Pm_pass    = Pm_intensity    <= Pm_limit
    PmPb_pass  = PmPb_intensity  <= S15
    PmPbQ_pass = PmPbQ_intensity <= SPS

    notes = [Pm_note,
             f"Pm+Pb ≤ 1.5×S = {S15:.1f} MPa (primary + bending)",
             f"Pm+Pb+Q ≤ 3×S = {SPS:.1f} MPa (SPS secondary range)"]
    if not Pm_pass:
        notes.append(f"FAIL: Pm ({Pm_intensity:.1f}) exceeds limit ({Pm_limit:.1f})")
    if not PmPb_pass:
        notes.append(f"FAIL: Pm+Pb ({PmPb_intensity:.1f}) exceeds 1.5S ({S15:.1f})")
    if not PmPbQ_pass:
        notes.append(f"FAIL: Pm+Pb+Q ({PmPbQ_intensity:.1f}) exceeds 3S ({SPS:.1f})")

    return StressAssessmentResult(
        Pm_intensity=round(Pm_intensity, 2),
        PmPb_intensity=round(PmPb_intensity, 2),
        PmPbQ_intensity=round(PmPbQ_intensity, 2),
        S_allowable=S,
        S_1_5=round(S15, 2),
        S_3=round(SPS, 2),
        Pm_pass=Pm_pass,
        PmPb_pass=PmPb_pass,
        PmPbQ_pass=PmPbQ_pass,
        component=component,
        notes=notes,
    )


# ---------------------------------------------------------------------------
# Part 4: Complete analytical FEA-equivalent analysis
# ---------------------------------------------------------------------------

def analyse_pressure_vessel(
    P_mpa:           float,
    Ri_mm:           float,
    t_mm:            float,
    S_allowable_mpa: float,
    component:       str = "cylindrical shell",
    n_points:        int = 20,
) -> dict:
    """
    Complete analytical stress analysis of a cylindrical pressure vessel.

    Mimics an FEA workflow:
    1. Compute stress distribution through the wall (Lame)
    2. Build SCL stress path
    3. Linearize
    4. Assess per ASME VIII Div 2 §5.2.2

    Args:
        P_mpa:           Design pressure (MPa)
        Ri_mm:           Inside radius (mm)
        t_mm:            Wall thickness (mm)
        S_allowable_mpa: Allowable stress at design temperature (MPa)
        n_points:        Number of integration points through wall

    Returns:
        Dict with geometry stresses, linearized result, and assessment.
    """
    import numpy as np

    if t_mm <= 0 or Ri_mm <= 0:
        raise InvalidInputError("Geometry parameters must be positive")

    Ro = Ri_mm + t_mm
    r_values = np.linspace(Ri_mm, Ro, n_points)

    # Lame stress at each radial position
    stress_path = []
    for r in r_values:
        sigma_hoop   = P_mpa * Ri_mm**2 / (Ro**2 - Ri_mm**2) * (1 + Ro**2 / r**2)
        sigma_radial = P_mpa * Ri_mm**2 / (Ro**2 - Ri_mm**2) * (1 - Ro**2 / r**2)
        sigma_axial  = P_mpa * Ri_mm**2 / (Ro**2 - Ri_mm**2)
        # SCL convention: x=radial (through-thickness), y=hoop, z=axial
        stress_path.append({
            "sigma_x": float(sigma_radial),
            "sigma_y": float(sigma_hoop),
            "sigma_z": float(sigma_axial),
        })

    # Linearize
    lin = linearize_stress_path(stress_path, t_mm)

    # Assess
    assessment = assess_stress_asme_div2(lin, S_allowable_mpa, component)

    # Surface stresses for reporting
    surface = cylindrical_shell_stress(P_mpa, Ri_mm, t_mm)

    return {
        "geometry": {
            "type": "Cylindrical shell",
            "Ri_mm": Ri_mm,
            "t_mm": t_mm,
            "Ro_mm": round(Ro, 2),
            "K_ratio": round(Ro / Ri_mm, 4),
            "P_mpa": P_mpa,
        },
        "surface_stresses": {
            "inside": {
                "hoop_mpa":   surface["inside"].hoop_stress_mpa,
                "axial_mpa":  surface["inside"].axial_stress_mpa,
                "radial_mpa": surface["inside"].radial_stress_mpa,
                "von_mises":  surface["inside"].von_mises_mpa,
                "tresca":     surface["inside"].stress_intensity_mpa,
            },
            "outside": {
                "hoop_mpa":   surface["outside"].hoop_stress_mpa,
                "axial_mpa":  surface["outside"].axial_stress_mpa,
                "radial_mpa": surface["outside"].radial_stress_mpa,
                "von_mises":  surface["outside"].von_mises_mpa,
                "tresca":     surface["outside"].stress_intensity_mpa,
            },
        },
        "linearized": {
            "Pm_mpa":   lin.Pm_mpa,
            "Pb_mpa":   lin.Pb_mpa,
            "Q_mpa":    lin.Q_mpa,
            "n_points": lin.n_points,
        },
        "assessment": {
            "S_mpa":              assessment.S_allowable,
            "Pm_intensity_mpa":   assessment.Pm_intensity,
            "PmPb_intensity_mpa": assessment.PmPb_intensity,
            "PmPbQ_intensity_mpa":assessment.PmPbQ_intensity,
            "limit_S_mpa":        assessment.S_allowable,
            "limit_1_5S_mpa":     assessment.S_1_5,
            "limit_3S_mpa":       assessment.S_3,
            "Pm_pass":    assessment.Pm_pass,
            "PmPb_pass":  assessment.PmPb_pass,
            "PmPbQ_pass": assessment.PmPbQ_pass,
            "all_pass":   assessment.all_pass,
            "safety_factor": assessment.governing_safety_factor,
            "notes": assessment.notes,
        },
    }


# ---------------------------------------------------------------------------
# Part 5: API-friendly wrapper functions
# ---------------------------------------------------------------------------

def stress_analysis_summary(
    geometry_type:   str,
    P_mpa:           float,
    Ri_mm:           float,
    t_mm:            float,
    S_allowable_mpa: float,
    additional_params: Optional[dict] = None,
) -> dict:
    """
    Unified stress analysis entry point for API use.

    geometry_type: "cylinder", "flat_head", "cone"
    """
    if additional_params is None:
        additional_params = {}

    if geometry_type == "cylinder":
        return analyse_pressure_vessel(P_mpa, Ri_mm, t_mm, S_allowable_mpa)

    elif geometry_type == "flat_head":
        D_mm = 2 * Ri_mm
        C    = additional_params.get("C", 0.33)
        result = flat_head_stress(P_mpa, D_mm, t_mm, C)
        sigma  = result["max_bending_stress_mpa"]
        lin = LinearizedStress(Pm_mpa=0, Pb_mpa=sigma, PL_mpa=0, Q_mpa=0,
                               path_length_mm=t_mm, n_points=2)
        assessment = assess_stress_asme_div2(lin, S_allowable_mpa, "flat head")
        return {**result, "linearized": {"Pm_mpa": 0, "Pb_mpa": sigma, "Q_mpa": 0},
                "assessment": {
                    "all_pass": assessment.all_pass,
                    "safety_factor": assessment.governing_safety_factor,
                    "notes": assessment.notes,
                }}

    elif geometry_type == "cone":
        half_angle = additional_params.get("half_angle_deg", 30.0)
        D_mm = 2 * Ri_mm
        return conical_transition_stress(P_mpa, D_mm, t_mm, half_angle)

    else:
        raise InvalidInputError(
            f"Unknown geometry '{geometry_type}'. Use: cylinder, flat_head, cone")
