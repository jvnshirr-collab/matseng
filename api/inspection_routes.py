"""
FastAPI router: Bayesian Inspection Planning & Risk-Based Inspection endpoints.

POST /calc/pod-curve
POST /calc/remaining-life-bayesian
POST /calc/rbi-assessment
POST /calc/inspection-optimizer
GET  /calc/pod-methods
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class PODCurveReq(BaseModel):
    method: str = Field("PAUT", description="NDE method key, e.g. PAUT, UT_manual, TOFD, RT")
    crack_sizes_mm: list[float] = Field(default=[0.5, 1.0, 2.0, 3.0, 5.0, 10.0])


class InspectionHistoryItem(BaseModel):
    date: str = Field(..., description="Inspection date, e.g. '2020-01'")
    method: str = Field("UT_manual")
    found: bool = Field(False)
    size_mm: Optional[float] = None


class RemainingLifeBayesReq(BaseModel):
    wall_mm: float = Field(..., gt=0, description="Current measured wall thickness (mm)")
    min_wall_mm: float = Field(..., gt=0, description="Minimum allowable thickness (mm)")
    rate_mean: float = Field(..., gt=0, description="Mean corrosion rate (mm/yr)")
    rate_std: float = Field(..., gt=0, description="Std dev of corrosion rate (mm/yr)")
    inspection_history: list[InspectionHistoryItem] = Field(default_factory=list)
    target_pof: float = Field(0.01, description="Target probability of failure for inspection planning")


class RBIAssessmentReq(BaseModel):
    tag: str = Field("V-1001")
    mechanism: str = Field("general_corrosion",
        description="Damage mechanism: general_corrosion, pitting, SCC, erosion, HIC")
    wall_mm: float = Field(..., gt=0)
    min_wall_mm: float = Field(..., gt=0)
    years_in_service: int = Field(..., ge=0)
    last_inspection_year: Optional[int] = None
    fluid: str = Field("flammable_liquid",
        description="Fluid type: toxic, flammable_gas, flammable_liquid, non_flammable")
    release_rate_kg_s: float = Field(1.0, gt=0, description="Estimated release rate (kg/s)")
    equipment_type: str = Field("pressure_vessel",
        description="pressure_vessel, heat_exchanger, pipe_small, pipe_large, pump, tank")


class InspectionOptimizerReq(BaseModel):
    wall_mm: float = Field(..., gt=0)
    min_wall_mm: float = Field(..., gt=0)
    rate_mean: float = Field(..., gt=0, description="Mean corrosion rate (mm/yr)")
    rate_std: float = Field(..., gt=0, description="Std dev of corrosion rate (mm/yr)")
    method: str = Field("UT_manual", description="NDE method for inspection")
    target_pof: float = Field(0.01, description="Acceptable P(failure) threshold")
    planning_horizon_years: int = Field(20, ge=1, le=50)
    n_samples: int = Field(3000, ge=100, le=20000)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/pod-methods")
def list_pod_methods():
    """List available NDE POD curve methods."""
    from core.bayesian_inspection import POD_CURVES
    return {
        "methods": {
            k: {"display": v.method, "a50_mm": v.a50, "a90_mm": v.a90}
            for k, v in POD_CURVES.items()
        }
    }


@router.post("/pod-curve")
def get_pod_curve(req: PODCurveReq):
    """Return POD values for a list of crack sizes using a given NDE method."""
    from core.bayesian_inspection import POD_CURVES
    if req.method not in POD_CURVES:
        raise HTTPException(400, f"Unknown NDE method '{req.method}'. "
                            f"Available: {list(POD_CURVES.keys())}")
    curve = POD_CURVES[req.method]
    pod_values = curve.pod_curve(req.crack_sizes_mm)
    return {
        "method": req.method,
        "display_name": curve.method,
        "a50_mm": curve.a50,
        "a90_mm": curve.a90,
        "crack_sizes_mm": req.crack_sizes_mm,
        "pod_values": [round(p, 4) for p in pod_values],
    }


@router.post("/remaining-life-bayesian")
def remaining_life_bayesian(req: RemainingLifeBayesReq):
    """
    Bayesian remaining life estimation with optional inspection history.
    Posterior corrosion rate updated after each 'no-find' inspection.
    """
    from core.bayesian_inspection import (
        RemainingLifeModel, DefectDistribution, POD_CURVES,
        optimize_inspection_interval,
    )
    from core.exceptions import InvalidInputError

    if req.min_wall_mm >= req.wall_mm:
        raise HTTPException(400, "min_wall_mm must be less than wall_mm")

    try:
        # Build corrosion rate distribution
        rate_dist = DefectDistribution(
            mean_mm=req.rate_mean,
            std_mm=req.rate_std,
        )

        # Build remaining life model
        model = RemainingLifeModel(
            wall_thickness_mm=req.wall_mm,
            min_allowable_mm=req.min_wall_mm,
            corrosion_rate_prior=rate_dist,
        )

        # Apply inspection history updates
        for insp in req.inspection_history:
            model.update_with_inspection(
                method=insp.method,
                found=insp.found,
                size_mm=insp.size_mm,
            )

        life = model.remaining_life_distribution()

        # Optimal inspection interval
        opt = optimize_inspection_interval(
            wall_mm=req.wall_mm,
            min_wall_mm=req.min_wall_mm,
            corrosion_rate_mean=req.rate_mean,
            corrosion_rate_std=req.rate_std,
            target_pof=req.target_pof,
            n_samples=2000,
        )

        return {
            "wall_mm": req.wall_mm,
            "min_wall_mm": req.min_wall_mm,
            "available_margin_mm": round(req.wall_mm - req.min_wall_mm, 3),
            "corrosion_rate_mean_mm_yr": req.rate_mean,
            "n_inspections_in_history": len(req.inspection_history),
            "remaining_life": {
                "mean_years": life.get("mean_years"),
                "p10_years": life.get("p10_years"),
                "p50_years": life.get("p50_years"),
                "p90_years": life.get("p90_years"),
                "p_expired": life.get("p_expired", 0.0),
            },
            "inspection_planning": {
                "first_inspection_years": opt.get("first_inspection_years"),
                "recommended_interval_years": opt.get("recommended_interval_years"),
                "schedule": opt.get("schedule", []),
                "rationale": opt.get("rationale", ""),
            },
        }
    except (ValueError, InvalidInputError) as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Calculation error: {e}")


@router.post("/rbi-assessment")
def rbi_assessment(req: RBIAssessmentReq):
    """
    API 580/581 Risk-Based Inspection assessment.
    Returns PoF, CoF, risk score, risk matrix position, and inspection priority.
    """
    from core.bayesian_inspection import RBIAssessment

    try:
        rbi = RBIAssessment.from_condition_monitoring(
            tag=req.tag,
            mechanism=req.mechanism,
            wall_mm=req.wall_mm,
            min_wall_mm=req.min_wall_mm,
            years_in_service=req.years_in_service,
            last_inspection_year=req.last_inspection_year,
        )
        # Override fluid and release rate
        rbi.fluid_category = req.fluid
        rbi.release_rate_kg_s = req.release_rate_kg_s

        pof = rbi.pof()
        cof = rbi.cof_financial()
        risk = rbi.risk_score()
        lik, cons = rbi.risk_matrix_position()
        priority = rbi.inspection_priority()

        return {
            "tag": req.tag,
            "mechanism": req.mechanism,
            "pof_per_year": round(pof, 8),
            "cof_usd": round(cof, 0),
            "risk_score": round(risk, 4),
            "risk_matrix": {
                "likelihood_category": lik,
                "consequence_category": cons,
            },
            "inspection_priority": priority,
            "notes": (
                "PoF per API 581 Table 4.1 damage factor methodology. "
                "CoF simplified financial model. Risk = PoF × CoF."
            ),
        }
    except Exception as e:
        raise HTTPException(500, f"RBI assessment error: {e}")


@router.post("/inspection-optimizer")
def inspection_optimizer(req: InspectionOptimizerReq):
    """
    Monte Carlo inspection interval optimiser.
    Returns the schedule that keeps P(failure) ≤ target_pof.
    """
    from core.bayesian_inspection import optimize_inspection_interval

    if req.min_wall_mm >= req.wall_mm:
        raise HTTPException(400, "min_wall_mm must be less than wall_mm")

    try:
        result = optimize_inspection_interval(
            wall_mm=req.wall_mm,
            min_wall_mm=req.min_wall_mm,
            corrosion_rate_mean=req.rate_mean,
            corrosion_rate_std=req.rate_std,
            nde_method=req.method,
            target_pof=req.target_pof,
            planning_horizon_years=req.planning_horizon_years,
            n_samples=req.n_samples,
        )
        return result
    except Exception as e:
        raise HTTPException(500, f"Optimisation error: {e}")
