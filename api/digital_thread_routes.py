"""
FastAPI router: Digital Thread endpoint.

POST /calc/digital-thread

Chains all major calculations in a single request:
  1. Material lookup  (DB)
  2. ASME allowable stress  (ASME II-D table)
  3. Corrosion check  (PREN / NACE if applicable)
  4. Shell thickness  (ASME UG-27)
  5. FAD assessment   (BS 7910 Level 1, if flaw provided)
  6. Remaining life   (API 510 half-life rule)
  7. Fatigue estimate (S-N curve, hoop stress)
  8. Next inspection date
  9. Monte Carlo uncertainty (optional)
"""
from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Optional, Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter()


# ---------------------------------------------------------------------------
# Request model
# ---------------------------------------------------------------------------

class DigitalThreadReq(BaseModel):
    material_uns: str = Field("K02501", description="UNS number, e.g. K02501 = ASTM A516-70")
    design_pressure_mpa: float = Field(..., gt=0)
    inner_radius_mm: float = Field(..., gt=0)
    design_temp_c: float = Field(25.0)
    corrosion_allowance_mm: float = Field(3.0, ge=0)
    joint_efficiency: float = Field(1.0, gt=0, le=1.0)
    service_fluid: str = Field("general", description="e.g. wet_h2s, crude_oil, steam")
    operating_hours_per_year: float = Field(8760.0, gt=0)
    flaw_depth_mm: float = Field(0.0, ge=0, description="Flaw depth for FAD; 0 = skip FAD")
    flaw_length_mm: float = Field(0.0, ge=0)
    include_uncertainty: bool = Field(True)
    n_mc_samples: int = Field(5000, ge=100, le=50_000)


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@router.post("/digital-thread", summary="Chain all major calculations (digital thread)")
def digital_thread(req: DigitalThreadReq):  # noqa: C901
    """
    Execute the full engineering digital thread in one call.

    Steps executed in sequence:
      1. material_lookup        – DB query by UNS
      2. allowable_stress       – ASME II-D table lookup with temperature
      3. corrosion_check        – PREN / NACE hardness limits (if data available)
      4. shell_thickness        – ASME UG-27 cylindrical shell
      5. fad                    – BS 7910 Level 1 (if flaw_depth_mm > 0)
      6. remaining_life         – API 510 linear remaining-life
      7. fatigue                – S-N curve with hoop stress amplitude
      8. inspection_date        – Next inspection = today + remaining_life/2
      9. uncertainty            – MC for wall thickness (if include_uncertainty)
    """
    warnings: list[str] = []
    thread_steps: list[str] = []

    # ── 1. Material lookup ──────────────────────────────────────────────────
    mat_info: dict[str, Any] = {
        "uns": req.material_uns,
        "name": "Unknown",
        "yield_mpa": None,
        "tensile_mpa": None,
        "elastic_gpa": None,
        "density_kg_m3": None,
        "hardness_hv": None,
    }
    comp: dict[str, float] = {}

    try:
        from core.database import get_session
        from core.repository import MaterialRepository, PropertyRepository
        from core.exceptions import MaterialNotFoundError

        with get_session() as session:
            mat_repo = MaterialRepository(session)
            prop_repo = PropertyRepository(session)
            try:
                mat = mat_repo.get_by_uns(req.material_uns)
                mat_info["name"] = mat.name
                mat_info["id"] = mat.id

                mech = prop_repo.get_mechanical(mat.id)
                if mech:
                    mat_info["yield_mpa"] = mech.yield_strength_mpa
                    mat_info["tensile_mpa"] = mech.tensile_strength_mpa
                    mat_info["elastic_gpa"] = mech.elastic_modulus_gpa
                    mat_info["density_kg_m3"] = mech.density_kg_m3
                    mat_info["hardness_hv"] = mech.hardness_hv

                compositions = prop_repo.get_composition(mat.id)
                comp = {c.element: c.nominal_pct for c in compositions}

            except MaterialNotFoundError:
                warnings.append(
                    f"Material UNS '{req.material_uns}' not found in DB — "
                    "using fallback defaults for ASTM A516-70."
                )
                mat_info["name"] = "ASTM A516 Grade 70 (fallback)"
                mat_info["yield_mpa"] = 260.0
                mat_info["tensile_mpa"] = 485.0
                mat_info["elastic_gpa"] = 200.0

    except Exception as exc:  # noqa: BLE001
        warnings.append(f"DB unavailable: {exc}. Using A516-70 defaults.")
        mat_info["name"] = "ASTM A516 Grade 70 (fallback)"
        mat_info["yield_mpa"] = 260.0
        mat_info["tensile_mpa"] = 485.0
        mat_info["elastic_gpa"] = 200.0

    thread_steps.append("material_lookup")

    yield_mpa: float = mat_info.get("yield_mpa") or 260.0
    tensile_mpa: float = mat_info.get("tensile_mpa") or 485.0

    # ── 2. ASME allowable stress ────────────────────────────────────────────
    allowable_stress_mpa: float
    try:
        from standards.asme_iid import get_allowable_stress

        # Try SA-516 Gr. 70 first (most common carbon-steel PV plate)
        s_asme = get_allowable_stress("SA-516", "Gr. 70", req.design_temp_c)
        if s_asme is not None:
            allowable_stress_mpa = s_asme
        else:
            allowable_stress_mpa = yield_mpa / 1.5
            warnings.append(
                f"No ASME II-D entry for SA-516 Gr. 70 at {req.design_temp_c} °C; "
                "falling back to Sy/1.5."
            )
    except Exception as exc:  # noqa: BLE001
        allowable_stress_mpa = yield_mpa / 1.5
        warnings.append(f"ASME II-D lookup failed ({exc}); using Sy/1.5.")

    thread_steps.append("allowable_stress")

    # ── 3. Corrosion / NACE check ──────────────────────────────────────────
    corrosion_check: dict[str, Any] = {"skipped": True}
    if comp:
        cr = comp.get("Cr", 0.0)
        mo = comp.get("Mo", 0.0)
        n_pct = comp.get("N", 0.0)
        if cr > 0:
            pren = cr + 3.3 * mo + 16 * n_pct
            corrosion_check = {
                "skipped": False,
                "pren": round(pren, 2),
                "wet_h2s_suitable": pren >= 25,
            }
            if req.service_fluid == "wet_h2s" and pren < 25:
                warnings.append(
                    f"PREN={pren:.1f} < 25 — material may be unsuitable for wet H2S service."
                )

    hv = mat_info.get("hardness_hv")
    if hv and req.service_fluid in ("wet_h2s", "sour"):
        nace_limit_hv = 250
        corrosion_check["hardness_hv"] = hv
        corrosion_check["nace_mr0175_pass"] = hv <= nace_limit_hv
        if hv > nace_limit_hv:
            warnings.append(
                f"Hardness {hv} HV exceeds NACE MR0175 limit of {nace_limit_hv} HV for sour service."
            )

    thread_steps.append("corrosion_check")

    # ── 4. Shell thickness (ASME UG-27) ────────────────────────────────────
    try:
        from core.asme_viii import cylindrical_shell

        shell_result = cylindrical_shell(
            design_pressure_mpa=req.design_pressure_mpa,
            inside_radius_mm=req.inner_radius_mm,
            allowable_stress_mpa=allowable_stress_mpa,
            joint_efficiency=req.joint_efficiency,
            corrosion_allowance_mm=0.0,   # compute both t_min and t_with_CA
        )
        t_min_mm = shell_result.required_thickness_mm
        t_with_ca_mm = round(t_min_mm + req.corrosion_allowance_mm, 3)

    except Exception as exc:
        raise HTTPException(400, f"Shell thickness calculation failed: {exc}")

    shell_info = {
        "t_min_mm": t_min_mm,
        "t_with_ca_mm": t_with_ca_mm,
        "mawp_mpa": shell_result.mawp_mpa,
    }
    thread_steps.append("shell_thickness")

    # ── 5. FAD assessment ───────────────────────────────────────────────────
    fad_info: dict[str, Any] = {"skipped": True, "reason": "No flaw depth provided"}

    if req.flaw_depth_mm > 0:
        try:
            from core.fitness_for_service import fad_level1_kr

            # Simplified assessment per task specification:
            # Kr = flaw_depth / wall_thickness   (depth ratio proxy)
            # Lr = design_pressure / allowable_stress
            Kr = req.flaw_depth_mm / t_with_ca_mm
            Lr = req.design_pressure_mpa / allowable_stress_mpa

            Kr_lim = fad_level1_kr(Lr)
            fad_safe = (Kr < Kr_lim) and (Lr < 1.0)
            safety_factor = (Kr_lim / Kr) if Kr > 0 else float("inf")

            fad_info = {
                "skipped": False,
                "Kr": round(Kr, 4),
                "Lr": round(Lr, 4),
                "Kr_limit": round(Kr_lim, 4),
                "status": "SAFE" if fad_safe else "UNSAFE",
                "safety_factor": round(safety_factor, 2),
            }
            if not fad_safe:
                warnings.append(
                    f"FAD assessment: UNSAFE — Kr={Kr:.3f} >= Kr_limit={Kr_lim:.3f}. "
                    "Immediate engineering review required."
                )
        except Exception as exc:
            fad_info = {"skipped": True, "reason": str(exc)}
            warnings.append(f"FAD assessment failed: {exc}")

        thread_steps.append("fad")

    # ── 6. Remaining life ───────────────────────────────────────────────────
    # Estimate corrosion rate as 0.1 mm/yr (typical for carbon steel in moderate service)
    # Use t_with_ca as the current available wall; t_min as retirement.
    estimated_corr_rate_mm_yr = 0.1  # conservative default
    t_available_mm = t_with_ca_mm

    try:
        from core.inspection import remaining_life as insp_remaining_life

        rl_result = insp_remaining_life(
            current_thickness_mm=t_available_mm,
            min_thickness_mm=t_min_mm,
            corrosion_rate_mm_yr=estimated_corr_rate_mm_yr,
        )
        remaining_life_yr = rl_result.remaining_life_yr
    except Exception as exc:
        # Fallback: simple arithmetic
        if estimated_corr_rate_mm_yr > 0:
            remaining_life_yr = (t_available_mm - t_min_mm) / estimated_corr_rate_mm_yr
        else:
            remaining_life_yr = float("inf")
        warnings.append(f"Remaining life fallback calculation used: {exc}")

    thread_steps.append("remaining_life")

    # ── 7. Fatigue estimate ─────────────────────────────────────────────────
    # Hoop stress amplitude: sigma = P * R / t_min  (nominal hoop stress)
    hoop_stress_mpa = req.design_pressure_mpa * req.inner_radius_mm / t_min_mm
    fatigue_cycles: float = 0.0
    fatigue_curve_used = "asme_carbon_steel"

    try:
        from core.fatigue import SN_CURVES

        curve = SN_CURVES.get(fatigue_curve_used) or SN_CURVES.get("steel_smooth")
        if curve is None:
            raise ValueError("No suitable S-N curve found")

        sn_result = curve.cycles(hoop_stress_mpa)
        fatigue_cycles = (
            sn_result.cycles_to_failure if not sn_result.infinite_life else float("inf")
        )
    except Exception as exc:
        warnings.append(f"Fatigue estimate failed: {exc}")

    thread_steps.append("fatigue")

    # ── 8. Next inspection date (API 510 half-life rule) ───────────────────
    if remaining_life_yr == float("inf"):
        half_life_yr = 10.0  # default max inspection interval
    else:
        half_life_yr = min(10.0, remaining_life_yr / 2.0)

    next_inspection_date = (
        date.today() + timedelta(days=int(half_life_yr * 365.25))
    ).isoformat()

    thread_steps.append("inspection_date")

    # ── 9. Monte Carlo uncertainty ─────────────────────────────────────────
    uncertainty_info: dict[str, Any] = {"skipped": True}

    if req.include_uncertainty:
        try:
            from core.uncertainty import mc_pressure_vessel_thickness, UncertainParam

            mc_result = mc_pressure_vessel_thickness(
                P=UncertainParam(nominal=req.design_pressure_mpa, cov=0.05),
                R=UncertainParam(nominal=req.inner_radius_mm, cov=0.02),
                S=UncertainParam(nominal=allowable_stress_mpa, cov=0.08),
                E=req.joint_efficiency,
                n_samples=req.n_mc_samples,
                failure_limit_mm=t_min_mm * 0.9,  # P(t < 90% of t_min)
            )
            uncertainty_info = {
                "skipped": False,
                "p_wall_failure": mc_result.p_failure,
                "t_mean_mm": round(mc_result.mean, 3),
                "t_std_mm": round(mc_result.std, 3),
                "t_p05_mm": round(mc_result.p05, 3),
                "t_p95_mm": round(mc_result.p95, 3),
                "cov": round(mc_result.cov, 4),
                "n_samples": mc_result.n_samples,
            }
        except ImportError:
            uncertainty_info = {"skipped": True, "reason": "numpy not installed"}
            warnings.append("MC uncertainty skipped — numpy not available")
        except Exception as exc:
            uncertainty_info = {"skipped": True, "reason": str(exc)}
            warnings.append(f"MC uncertainty failed: {exc}")

        thread_steps.append("uncertainty")

    # ── Assemble response ──────────────────────────────────────────────────
    return {
        "material": {
            "uns": mat_info["uns"],
            "name": mat_info["name"],
            "yield_mpa": mat_info.get("yield_mpa"),
            "tensile_mpa": mat_info.get("tensile_mpa"),
            "elastic_gpa": mat_info.get("elastic_gpa"),
        },
        "allowable_stress_mpa": round(allowable_stress_mpa, 2),
        "corrosion_check": corrosion_check,
        "shell": shell_info,
        "fad": fad_info,
        "remaining_life_years": (
            round(remaining_life_yr, 2)
            if remaining_life_yr != float("inf")
            else "infinite"
        ),
        "hoop_stress_mpa": round(hoop_stress_mpa, 2),
        "fatigue_cycles_to_failure": (
            round(fatigue_cycles, 0)
            if fatigue_cycles != float("inf")
            else "infinite"
        ),
        "fatigue_curve": fatigue_curve_used,
        "next_inspection_date": next_inspection_date,
        "uncertainty": uncertainty_info,
        "thread_steps": thread_steps,
        "warnings": warnings,
    }
