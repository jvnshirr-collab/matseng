"""
FastAPI router: Research endpoints (PINN creep + active-learning alloy design).
"""
from __future__ import annotations
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

router = APIRouter()

# Global model cache to avoid re-training on every request
_pinn_models: dict = {}
_alloy_optimizer: Optional[object] = None


class PINNTrainReq(BaseModel):
    alloy: str = Field("P91", description="Alloy key: P22, P91, P92, 304SS, IN617")
    epochs: int = Field(300, ge=50, le=2000)


class PINNPredictReq(BaseModel):
    alloy: str = "P91"
    temp_c: float = Field(600.0, ge=400.0, le=1000.0)
    stress_mpa: float = Field(100.0, ge=10.0, le=300.0)
    times_hours: list = Field(default=[100, 1000, 10000, 100000])


class PINNRuptureReq(BaseModel):
    alloy: str = "P91"
    temp_c: float = Field(600.0)
    stress_mpa: float = Field(100.0)
    failure_strain: float = Field(0.02, ge=0.001, le=0.10)


class AlloyOptReq(BaseModel):
    target: str = Field("yield", description="Property to maximise: yield, uts, hv")
    n_iterations: int = Field(5, ge=1, le=20)
    seed_n: int = Field(10, ge=5, le=16, description="Number of seed alloys from training set")


@router.post("/pinn/train")
def train_pinn(req: PINNTrainReq):
    from core.research.pinn_creep import PINNCreepModel, NORTON_BAILEY
    if req.alloy not in NORTON_BAILEY:
        raise HTTPException(400, f"Unknown alloy '{req.alloy}'. Options: {list(NORTON_BAILEY.keys())}")
    model = PINNCreepModel(alloy=req.alloy)
    losses = model.train(epochs=req.epochs)
    _pinn_models[req.alloy] = model
    return {
        "alloy": req.alloy,
        "epochs": req.epochs,
        "trained": True,
        "initial_loss": round(losses[0], 6) if losses else None,
        "final_loss": round(losses[-1], 6) if losses else None,
        "n_loss_checkpoints": len(losses),
    }


@router.post("/pinn/predict-creep")
def predict_creep(req: PINNPredictReq):
    from core.research.pinn_creep import PINNCreepModel, NORTON_BAILEY
    if req.alloy not in NORTON_BAILEY:
        raise HTTPException(400, f"Unknown alloy '{req.alloy}'")
    if req.alloy not in _pinn_models:
        model = PINNCreepModel(alloy=req.alloy)
        model.train(epochs=300)
        _pinn_models[req.alloy] = model
    return _pinn_models[req.alloy].predict_strain_curve(req.temp_c, req.stress_mpa, req.times_hours)


@router.post("/pinn/rupture-life")
def predict_rupture(req: PINNRuptureReq):
    from core.research.pinn_creep import PINNCreepModel, NORTON_BAILEY
    if req.alloy not in NORTON_BAILEY:
        raise HTTPException(400, f"Unknown alloy '{req.alloy}'")
    if req.alloy not in _pinn_models:
        model = PINNCreepModel(alloy=req.alloy)
        model.train(epochs=300)
        _pinn_models[req.alloy] = model
    return _pinn_models[req.alloy].predict_rupture_life(req.temp_c, req.stress_mpa, req.failure_strain)


@router.post("/alloy-design/optimize")
def alloy_design(req: AlloyOptReq):
    from core.research.active_learning_alloy import AlloyDesignOptimizer, TRAINING_ALLOYS
    opt = AlloyDesignOptimizer(target_property=req.target)
    opt.initialize(seed_alloys=TRAINING_ALLOYS[:req.seed_n])
    return opt.run_optimization_loop(n_iterations=req.n_iterations)


@router.post("/alloy-design/suggest")
def alloy_suggest(req: AlloyOptReq):
    from core.research.active_learning_alloy import AlloyDesignOptimizer, TRAINING_ALLOYS
    opt = AlloyDesignOptimizer(target_property=req.target)
    opt.initialize(seed_alloys=TRAINING_ALLOYS[:req.seed_n])
    suggestion = opt.suggest_next_composition()
    return {"target": req.target, "suggestion": suggestion, "gp_r2": round(opt.gp_r2(), 3)}
