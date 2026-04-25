"""
FastAPI router: Monte Carlo uncertainty propagation endpoints.

POST /calc/uncertainty/pressure-vessel
POST /calc/uncertainty/fad
POST /calc/uncertainty/fatigue-life
POST /calc/uncertainty/remaining-life
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class PVUncertaintyReq(BaseModel):
    P_mpa: float = Field(..., gt=0, description="Design pressure [MPa]")
    P_cov: float = Field(0.05, ge=0, le=1, description="Pressure CoV")
    R_mm: float = Field(..., gt=0, description="Inside radius [mm]")
    R_cov: float = Field(0.02, ge=0, le=1, description="Radius CoV")
    S_mpa: float = Field(..., gt=0, description="Allowable stress [MPa]")
    S_cov: float = Field(0.08, ge=0, le=1, description="Stress CoV")
    E: float = Field(1.0, gt=0, le=1.0, description="Joint efficiency")
    n_samples: int = Field(10_000, ge=100, le=100_000)


class PVUncertaintyResp(BaseModel):
    nominal_mm: float
    mean_mm: float
    std_mm: float
    p05_mm: float
    p50_mm: float
    p95_mm: float
    cov: float
    n_samples: int


class FADUncertaintyReq(BaseModel):
    Kr: float = Field(..., ge=0, description="Fracture ratio Kr (applied/limit)")
    Lr: float = Field(..., ge=0, description="Load ratio Lr (applied/yield)")
    Kr_cov: float = Field(0.10, ge=0, le=1)
    Lr_cov: float = Field(0.10, ge=0, le=1)
    n_samples: int = Field(10_000, ge=100, le=100_000)


class FADUncertaintyResp(BaseModel):
    p_failure: float
    mean_margin: float
    p05_margin: float
    p95_margin: float
    n_samples: int


class FatigueUncertaintyReq(BaseModel):
    stress_amplitude_mpa: float = Field(..., gt=0, description="Stress amplitude [MPa]")
    stress_cov: float = Field(0.10, ge=0, le=1)
    curve: str = Field("steel_smooth", description="S-N curve key from SN_CURVES")
    n_samples: int = Field(10_000, ge=100, le=100_000)


class FatigueUncertaintyResp(BaseModel):
    nominal_cycles: float
    mean_cycles: float
    std_cycles: float
    mean_log_cycles: float
    std_log_cycles: float
    p05_cycles: float
    p50_cycles: float
    p95_cycles: float
    cov: float
    n_samples: int


class RemainingLifeUncertaintyReq(BaseModel):
    wall_mm: float = Field(..., gt=0, description="Current wall thickness [mm]")
    wall_cov: float = Field(0.03, ge=0, le=1)
    rate_mm_yr: float = Field(..., gt=0, description="Corrosion rate [mm/yr]")
    rate_cov: float = Field(0.15, ge=0, le=1)
    min_wall_mm: float = Field(..., ge=0, description="Retirement thickness [mm]")
    n_samples: int = Field(10_000, ge=100, le=100_000)


class RemainingLifeUncertaintyResp(BaseModel):
    nominal_years: float
    mean_years: float
    std_years: float
    p05_years: float
    p50_years: float
    p95_years: float
    cov: float
    p_expired: float
    n_samples: int


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post(
    "/uncertainty/pressure-vessel",
    response_model=PVUncertaintyResp,
    summary="MC uncertainty for ASME UG-27 shell thickness",
)
def mc_pv_thickness(req: PVUncertaintyReq):
    """
    Run Monte Carlo propagation on the UG-27 cylindrical shell thickness formula.

        t = P * R / (S * E - 0.6 * P)

    Returns percentile bounds and coefficient of variation for the wall thickness.
    """
    try:
        from core.uncertainty import mc_pressure_vessel_thickness, UncertainParam

        result = mc_pressure_vessel_thickness(
            P=UncertainParam(nominal=req.P_mpa, cov=req.P_cov),
            R=UncertainParam(nominal=req.R_mm, cov=req.R_cov),
            S=UncertainParam(nominal=req.S_mpa, cov=req.S_cov),
            E=req.E,
            n_samples=req.n_samples,
        )
    except ImportError as exc:
        raise HTTPException(500, f"numpy not available: {exc}")
    except Exception as exc:
        raise HTTPException(400, str(exc))

    return PVUncertaintyResp(
        nominal_mm=round(result.nominal_result, 3),
        mean_mm=round(result.mean, 3),
        std_mm=round(result.std, 3),
        p05_mm=round(result.p05, 3),
        p50_mm=round(result.p50, 3),
        p95_mm=round(result.p95, 3),
        cov=round(result.cov, 4),
        n_samples=result.n_samples,
    )


@router.post(
    "/uncertainty/fad",
    response_model=FADUncertaintyResp,
    summary="MC uncertainty for FAD assessment",
)
def mc_fad(req: FADUncertaintyReq):
    """
    Monte Carlo FAD assessment using the BS 7910 Level 1 failure assessment line.
    Returns the probability of the assessment point being outside the FAD envelope.
    """
    try:
        from core.uncertainty import mc_fad_assessment

        result = mc_fad_assessment(
            Kr_nominal=req.Kr,
            Lr_nominal=req.Lr,
            Kr_cov=req.Kr_cov,
            Lr_cov=req.Lr_cov,
            n_samples=req.n_samples,
        )
    except ImportError as exc:
        raise HTTPException(500, f"numpy not available: {exc}")
    except Exception as exc:
        raise HTTPException(400, str(exc))

    return FADUncertaintyResp(**result)


@router.post(
    "/uncertainty/fatigue-life",
    response_model=FatigueUncertaintyResp,
    summary="MC uncertainty for fatigue life from S-N curve",
)
def mc_fatigue(req: FatigueUncertaintyReq):
    """
    Monte Carlo fatigue life.  Stress amplitude is treated as uncertain; the
    S-N curve is evaluated for each sample to produce a distribution of cycles.
    """
    try:
        from core.uncertainty import mc_fatigue_life, UncertainParam
        import numpy as np

        result = mc_fatigue_life(
            stress_amplitude=UncertainParam(
                nominal=req.stress_amplitude_mpa,
                cov=req.stress_cov,
                min_val=1e-3,
            ),
            curve_name=req.curve,
            n_samples=req.n_samples,
        )
    except ImportError as exc:
        raise HTTPException(500, f"numpy not available: {exc}")
    except ValueError as exc:
        raise HTTPException(404, str(exc))
    except Exception as exc:
        raise HTTPException(400, str(exc))

    try:
        import numpy as np
        # Reconstruct samples for log stats — approximate via percentiles
        log_mean = math.log10(max(result.mean, 1.0))
        log_std = (
            (math.log10(max(result.p95, 1.0)) - math.log10(max(result.p05, 1.0))) / (2 * 1.645)
        )
    except Exception:
        log_mean = 0.0
        log_std = 0.0

    return FatigueUncertaintyResp(
        nominal_cycles=round(result.nominal_result, 0),
        mean_cycles=round(result.mean, 0),
        std_cycles=round(result.std, 0),
        mean_log_cycles=round(log_mean, 4),
        std_log_cycles=round(log_std, 4),
        p05_cycles=round(result.p05, 0),
        p50_cycles=round(result.p50, 0),
        p95_cycles=round(result.p95, 0),
        cov=round(result.cov, 4),
        n_samples=result.n_samples,
    )


@router.post(
    "/uncertainty/remaining-life",
    response_model=RemainingLifeUncertaintyResp,
    summary="MC uncertainty for remaining corrosion life",
)
def mc_rem_life(req: RemainingLifeUncertaintyReq):
    """
    Monte Carlo remaining life: life = (wall - t_min) / corrosion_rate.
    Returns p_expired = P(already at or past retirement thickness).
    """
    try:
        from core.uncertainty import mc_remaining_life, UncertainParam

        result = mc_remaining_life(
            wall_thickness_mm=UncertainParam(
                nominal=req.wall_mm, cov=req.wall_cov, min_val=0.0
            ),
            corrosion_rate_mm_yr=UncertainParam(
                nominal=req.rate_mm_yr, cov=req.rate_cov, min_val=1e-9
            ),
            min_thickness_mm=req.min_wall_mm,
            n_samples=req.n_samples,
        )
    except ImportError as exc:
        raise HTTPException(500, f"numpy not available: {exc}")
    except Exception as exc:
        raise HTTPException(400, str(exc))

    return RemainingLifeUncertaintyResp(
        nominal_years=round(result.nominal_result, 2),
        mean_years=round(result.mean, 2),
        std_years=round(result.std, 2),
        p05_years=round(result.p05, 2),
        p50_years=round(result.p50, 2),
        p95_years=round(result.p95, 2),
        cov=round(result.cov, 4),
        p_expired=round(result.p_failure, 8),
        n_samples=result.n_samples,
    )


# math needed for log stats in mc_fatigue
import math
