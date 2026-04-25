"""
FastAPI router: FEA Bridge — analytical stress analysis and ASME VIII Div 2 linearization.

POST /calc/fea/cylinder
POST /calc/fea/nozzle
POST /calc/fea/flat-head
POST /calc/fea/cone
POST /calc/fea/linearize
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

router = APIRouter()


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class CylinderReq(BaseModel):
    P_mpa: float = Field(..., gt=0, description="Internal design pressure (MPa)")
    Ri_mm: float = Field(..., gt=0, description="Inside radius (mm)")
    t_mm:  float = Field(..., gt=0, description="Wall thickness (mm)")
    S_allowable_mpa: float = Field(138.0, gt=0, description="Allowable stress at design temp (MPa)")
    n_points: int = Field(20, ge=5, le=100, description="Linearization integration points")
    include_thermal: bool = Field(False)
    delta_T_c: float = Field(0.0, description="Temperature gradient across wall (°C)")


class NozzleReq(BaseModel):
    P_mpa:          float = Field(..., gt=0)
    vessel_Ri_mm:   float = Field(..., gt=0)
    vessel_t_mm:    float = Field(..., gt=0)
    nozzle_Ri_mm:   float = Field(..., gt=0)
    nozzle_t_mm:    float = Field(..., gt=0)


class FlatHeadReq(BaseModel):
    P_mpa: float = Field(..., gt=0)
    D_mm:  float = Field(..., gt=0, description="Inside diameter (mm)")
    t_mm:  float = Field(..., gt=0)
    C:     float = Field(0.33, description="Constraint factor: 0.33=simply-supported, 0.20=clamped")


class ConeReq(BaseModel):
    P_mpa:          float = Field(..., gt=0)
    D_mm:           float = Field(..., gt=0, description="Large end inside diameter (mm)")
    t_mm:           float = Field(..., gt=0)
    half_angle_deg: float = Field(..., gt=0, lt=60)


class SCLPoint(BaseModel):
    sigma_x: float = 0.0
    sigma_y: float = 0.0
    sigma_z: float = 0.0
    tau_xy:  float = 0.0
    tau_yz:  float = 0.0
    tau_xz:  float = 0.0


class LinearizeReq(BaseModel):
    path_length_mm: float = Field(..., gt=0, description="SCL wall thickness (mm)")
    S_allowable_mpa: float = Field(138.0, gt=0)
    points: list[SCLPoint] = Field(..., min_length=3,
        description="Stress components at equally-spaced SCL points (inner→outer)")
    is_local: bool = Field(False)
    component: str = Field("vessel")


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/fea/cylinder")
def fea_cylinder(req: CylinderReq):
    """
    Analytical FEA for a thick-walled cylinder under internal pressure.
    Returns Lame surface stresses, linearized Pm/Pb/Q, and ASME VIII Div 2 §5.2.2 assessment.
    """
    from core.fea_bridge import analyse_pressure_vessel, cylindrical_shell_stress
    from core.exceptions import InvalidInputError

    try:
        result = analyse_pressure_vessel(
            req.P_mpa, req.Ri_mm, req.t_mm,
            req.S_allowable_mpa, n_points=req.n_points,
        )
        # Add thin-wall equivalent for comparison
        thin_wall_hoop = req.P_mpa * req.Ri_mm / req.t_mm
        result["thin_wall_comparison"] = {
            "hoop_stress_mpa": round(thin_wall_hoop, 2),
            "thick_to_thin_ratio": round(result["surface_stresses"]["inside"]["hoop_mpa"] / max(thin_wall_hoop, 1e-9), 3),
            "note": "Thick-wall Lame vs thin-wall P*R/t comparison",
        }
        return result
    except InvalidInputError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Analysis error: {e}")


@router.post("/fea/nozzle")
def fea_nozzle(req: NozzleReq):
    """
    Nozzle-to-shell junction stress concentration (WRC-107 simplified).
    Returns SCF, peak stress, and ASME UG-37 reinforcement check.
    """
    from core.fea_bridge import nozzle_junction_stress
    from core.exceptions import InvalidInputError

    try:
        return nozzle_junction_stress(
            req.P_mpa, req.vessel_Ri_mm, req.vessel_t_mm,
            req.nozzle_Ri_mm, req.nozzle_t_mm,
        )
    except InvalidInputError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, str(e))


@router.post("/fea/flat-head")
def fea_flat_head(req: FlatHeadReq):
    """
    Flat plate / flat head bending analysis per ASME VIII UG-34.
    sigma_max = C * P * (D/t)²
    """
    from core.fea_bridge import flat_head_stress
    from core.exceptions import InvalidInputError

    try:
        return flat_head_stress(req.P_mpa, req.D_mm, req.t_mm, req.C)
    except InvalidInputError as e:
        raise HTTPException(400, str(e))


@router.post("/fea/cone")
def fea_cone(req: ConeReq):
    """
    Conical section stress per ASME VIII UG-32(g).
    t = P*D / (2*cos(alpha)*(S*E - 0.6*P))
    """
    from core.fea_bridge import conical_transition_stress
    from core.exceptions import InvalidInputError

    try:
        return conical_transition_stress(req.P_mpa, req.D_mm, req.t_mm, req.half_angle_deg)
    except InvalidInputError as e:
        raise HTTPException(400, str(e))


@router.post("/fea/linearize")
def fea_linearize(req: LinearizeReq):
    """
    ASME VIII Div 2 Annex 5.A stress linearization along a Stress Classification Line (SCL).

    Accepts raw stress components at equally-spaced points through the wall thickness.
    Returns linearized Pm (membrane), Pb (bending), Q (secondary) and code compliance.

    Typical workflow: extract stress path from FEA results → POST here → get Pm/Pb/Q → pass/fail.
    """
    from core.fea_bridge import linearize_stress_path, assess_stress_asme_div2
    from core.exceptions import InvalidInputError

    try:
        path_data = [
            {
                "sigma_x": p.sigma_x, "sigma_y": p.sigma_y, "sigma_z": p.sigma_z,
                "tau_xy": p.tau_xy, "tau_yz": p.tau_yz, "tau_xz": p.tau_xz,
            }
            for p in req.points
        ]
        lin = linearize_stress_path(path_data, req.path_length_mm)
        assessment = assess_stress_asme_div2(
            lin, req.S_allowable_mpa, req.component, req.is_local
        )
        return {
            "linearized": {
                "Pm_mpa": lin.Pm_mpa,
                "Pb_mpa": lin.Pb_mpa,
                "PL_mpa": lin.PL_mpa,
                "Q_mpa":  lin.Q_mpa,
                "n_points": lin.n_points,
                "path_length_mm": lin.path_length_mm,
            },
            "assessment": {
                "component": req.component,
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
    except InvalidInputError as e:
        raise HTTPException(400, str(e))
    except Exception as e:
        raise HTTPException(500, f"Linearization error: {e}")
