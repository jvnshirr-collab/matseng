"""
FastAPI REST API for MatSEng — 40+ endpoints covering all modules.
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional

import config
from core.database import get_session
from core.repository import MaterialRepository, PropertyRepository
from core.exceptions import (
    MatSEngError, MaterialNotFoundError, InvalidInputError, StandardNotFoundError,
)

app = FastAPI(
    title="MatSEng API",
    version=config.API_VERSION,
    description="Materials Engineering Calculation Platform",
)


# ── Pydantic models ──────────────────────────────────────────────────────────

class UnitConvertReq(BaseModel):
    value: float
    from_unit: str
    to_unit: str

class ComplianceReq(BaseModel):
    standard_key: str
    yield_mpa: Optional[float] = None
    tensile_mpa: Optional[float] = None
    elongation_pct: Optional[float] = None
    hardness_hv: Optional[float] = None

class MTCCheckReq(BaseModel):
    material_name: str
    heat_number: str
    standard_key: str
    yield_mpa: Optional[float] = None
    tensile_mpa: Optional[float] = None
    elongation_pct: Optional[float] = None
    hardness_hv: Optional[float] = None

class SelectionReq(BaseModel):
    min_yield_mpa: Optional[float] = None
    max_density_kg_m3: Optional[float] = None
    min_elongation_pct: Optional[float] = None
    performance_index: str = "specific_strength"
    limit: int = 10

class ShellReq(BaseModel):
    design_pressure_mpa: float
    inside_radius_mm: float
    allowable_stress_mpa: float
    joint_efficiency: float = 1.0
    corrosion_allowance_mm: float = 0.0

class PipeWallReq(BaseModel):
    design_pressure_mpa: float
    od_mm: float
    allowable_stress_mpa: float
    corrosion_allowance_mm: float = 0.0

class FADReq(BaseModel):
    crack_mm: float
    applied_stress_mpa: float
    K_Ic_mpa_m05: float
    yield_mpa: float
    tensile_mpa: float
    level: int = 1

class CreepReq(BaseModel):
    curve_key: str
    stress_mpa: float
    temp_c: float

class SourCSReq(BaseModel):
    uns: str
    hardness_hv: float
    h2s_pp_kpa: float
    total_pressure_bar: float
    temperature_c: float

class SourCRAReq(BaseModel):
    uns: str
    hardness_hv: float
    h2s_pp_kpa: float
    total_pressure_bar: float
    temperature_c: float
    chlorides_ppm: float = 0.0

class WeldingReq(BaseModel):
    C: float
    Mn: float = 0
    Si: float = 0
    Cr: float = 0
    Mo: float = 0
    V: float = 0
    Ni: float = 0
    Cu: float = 0
    thickness_mm: float = 25
    hydrogen_level: str = "medium"

class FillerReq(BaseModel):
    base_metal_uns: str
    proc: str = "GTAW"

class NelsonReq(BaseModel):
    material: str
    temperature_c: float
    operating_pressure_bar: float

class HeaterTubeReq(BaseModel):
    material: str
    od_mm: float
    design_temp_c: float
    design_pressure_mpa: float

class CUIReq(BaseModel):
    temperature_c: float
    material: str = "carbon_steel"
    insulation_type: str = "mineral_wool"

class SulfidationReq(BaseModel):
    material: str
    temperature_c: float
    sulfur_pct: float = 1.0

class NapAcidReq(BaseModel):
    tan: float
    temperature_c: float
    velocity_m_s: float = 1.0
    material: str = "Carbon_Steel"

class RemainingLifeReq(BaseModel):
    current_thickness_mm: float
    min_thickness_mm: float
    corrosion_rate_mm_yr: float

class CorrosionTrendReq(BaseModel):
    readings: list[list[float]]  # [[year, thickness], ...]

class NDESelectReq(BaseModel):
    damage_type: str
    material_type: str = "ferromagnetic"
    access: str = "external"

class AdvancedSelectReq(BaseModel):
    min_yield_mpa: float = 0
    max_density: float = 99999
    max_cost: float = 999
    max_temp_c: float = 20
    corrosion_min: str = "D"
    sort_by: str = "specific_strength"
    limit: int = 20

class PhaseDiagramReq(BaseModel):
    system: str
    composition: float
    temperature_c: float

class SchaefflerReq(BaseModel):
    Cr: float
    Ni: float
    Mo: float = 0
    Mn: float = 0
    Si: float = 0
    Nb: float = 0
    C: float = 0
    N: float = 0

class FailureIDReq(BaseModel):
    symptoms: list[str]
    material_uns: str = ""
    temperature_c: float = 20.0

class FMEAReq(BaseModel):
    equipment_tag: str
    service: str = "general"
    material_uns: str = "K02501"
    temperature_c: float = 100.0
    sour: bool = False


# ── Error handler ─────────────────────────────────────────────────────────────

@app.exception_handler(MatSEngError)
async def matseng_error_handler(request, exc: MatSEngError):
    return HTTPException(status_code=400, detail=str(exc))


# ── Health ────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {"status": "ok", "version": config.API_VERSION, "modules": 30}


# ── Materials (DB-backed) ────────────────────────────────────────────────────

@app.get("/materials")
def list_materials():
    with get_session() as s:
        repo = MaterialRepository(s)
        mats = repo.list_all()
        return [{"id": m.id, "name": m.name, "uns": m.uns_number,
                 "common_name": m.common_name} for m in mats]

@app.get("/materials/search")
def search_materials(q: str = Query(...)):
    with get_session() as s:
        repo = MaterialRepository(s)
        mats = repo.search(q)
        return [{"id": m.id, "name": m.name, "uns": m.uns_number} for m in mats]

@app.get("/materials/{material_id}")
def get_material(material_id: int):
    try:
        with get_session() as s:
            repo = MaterialRepository(s)
            m = repo.get_by_id(material_id)
            props = PropertyRepository(s)
            mech = props.get_mechanical(m.id)
            comp = props.get_composition(m.id)
            return {
                "id": m.id, "name": m.name, "uns": m.uns_number,
                "mechanical": {
                    "yield_mpa": mech.yield_strength_mpa if mech else None,
                    "tensile_mpa": mech.tensile_strength_mpa if mech else None,
                    "elongation_pct": mech.elongation_pct if mech else None,
                    "hardness_hv": mech.hardness_hv if mech else None,
                    "E_gpa": mech.elastic_modulus_gpa if mech else None,
                    "density": mech.density_kg_m3 if mech else None,
                } if mech else None,
                "composition": {c.element: c.nominal_pct for c in comp},
            }
    except MaterialNotFoundError:
        raise HTTPException(404, f"Material {material_id} not found")

@app.get("/materials/{material_id}/corrosion")
def material_corrosion(material_id: int):
    from core.corrosion import CorrosionDatabase
    with get_session() as s:
        repo = MaterialRepository(s)
        m = repo.get_by_id(material_id)
    db = CorrosionDatabase()
    try:
        ratings = db.get_all_ratings(m.uns_number)
        return {env: {"rating": r.rating, "desc": r.description}
                for env, r in ratings.items()}
    except Exception:
        raise HTTPException(404, "No corrosion data for this alloy")

@app.post("/materials/select")
def select_materials(req: SelectionReq):
    from core.selector import MaterialSelector, SelectionCriteria
    sel = MaterialSelector()
    criteria = SelectionCriteria(
        min_yield_mpa=req.min_yield_mpa,
        max_density_kg_m3=req.max_density_kg_m3,
        min_elongation_pct=req.min_elongation_pct,
        performance_index=req.performance_index,
        limit=req.limit,
    )
    results = sel.select(criteria)
    return [{"rank": r.rank, "name": r.name, "uns": r.uns_number,
             "yield_mpa": r.yield_mpa, "performance": r.performance_value}
            for r in results]


# ── Standards & Compliance ───────────────────────────────────────────────────

@app.get("/standards")
def list_standards():
    from standards.index import StandardsIndex
    import standards.phase2  # noqa: F401
    idx = StandardsIndex()
    return {"standards": idx.list_all()}

@app.post("/standards/check")
def check_standard(req: ComplianceReq):
    from standards.index import check_compliance
    import standards.phase2  # noqa: F401
    try:
        return check_compliance(
            req.standard_key, yield_mpa=req.yield_mpa,
            tensile_mpa=req.tensile_mpa, elongation_pct=req.elongation_pct,
            hardness_hv=req.hardness_hv)
    except StandardNotFoundError as e:
        raise HTTPException(404, str(e))

@app.post("/mtc/check")
def check_mtc(req: MTCCheckReq):
    from core.mtc import MTCParser, MTCComplianceRunner
    from standards.index import STANDARDS_LIBRARY
    import standards.phase2  # noqa: F401
    parser = MTCParser()
    record = parser.parse_dict(req.model_dump())
    runner = MTCComplianceRunner(STANDARDS_LIBRARY)
    result = runner.check(record)
    return {"passed": result.passed, "failures": result.failures,
            "standard": result.standard_key}


# ── Unit Conversion ──────────────────────────────────────────────────────────

@app.post("/units/convert")
def convert_units(req: UnitConvertReq):
    from core.units import convert
    try:
        result = convert(req.value, req.from_unit, req.to_unit)
        return {"value": req.value, "from": req.from_unit,
                "to": req.to_unit, "result": round(result, 6)}
    except Exception as e:
        raise HTTPException(400, str(e))


# ── ASME VIII ────────────────────────────────────────────────────────────────

@app.post("/calc/asme-viii/shell")
def calc_shell(req: ShellReq):
    from core.asme_viii import cylindrical_shell
    r = cylindrical_shell(req.design_pressure_mpa, req.inside_radius_mm,
                          req.allowable_stress_mpa, req.joint_efficiency,
                          req.corrosion_allowance_mm)
    return {"required_thickness_mm": r.required_thickness_mm, "mawp_mpa": r.mawp_mpa}

@app.post("/calc/asme-viii/sphere")
def calc_sphere(req: ShellReq):
    from core.asme_viii import spherical_shell
    r = spherical_shell(req.design_pressure_mpa, req.inside_radius_mm,
                        req.allowable_stress_mpa, req.joint_efficiency,
                        req.corrosion_allowance_mm)
    return {"required_thickness_mm": r.required_thickness_mm, "mawp_mpa": r.mawp_mpa}


# ── B31.3 Pipe ───────────────────────────────────────────────────────────────

@app.post("/calc/b31-3/pipe-wall")
def calc_pipe(req: PipeWallReq):
    from core.piping import pipe_wall_thickness
    r = pipe_wall_thickness(req.design_pressure_mpa, req.od_mm,
                            req.allowable_stress_mpa,
                            corrosion_allowance_mm=req.corrosion_allowance_mm)
    return {"required_thickness_mm": r.required_thickness_mm, "mawp_mpa": r.mawp_mpa,
            "schedule": r.schedule}


# ── Fracture / FAD ───────────────────────────────────────────────────────────

@app.post("/calc/fracture/fad")
def calc_fad(req: FADReq):
    from core.fitness_for_service import fad_assessment
    r = fad_assessment(req.crack_mm, req.applied_stress_mpa, req.K_Ic_mpa_m05,
                       req.yield_mpa, req.tensile_mpa, level=req.level)
    return {"Lr": r.Lr, "Kr": r.Kr, "Kr_limit": r.Kr_limit,
            "passed": r.passed, "margin": r.margin}


# ── Creep ────────────────────────────────────────────────────────────────────

@app.post("/calc/creep/rupture-life")
def calc_creep(req: CreepReq):
    from core.creep import LM_CURVES
    if req.curve_key not in LM_CURVES:
        raise HTTPException(404, f"Curve '{req.curve_key}' not found")
    r = LM_CURVES[req.curve_key].rupture_life(req.stress_mpa, req.temp_c)
    return {"alloy": r.alloy, "rupture_hours": r.rupture_hours,
            "lmp": r.lmp, "regime": r.creep_regime}

@app.get("/calc/creep/curves")
def list_creep_curves():
    from core.creep import LM_CURVES
    return {"curves": list(LM_CURVES.keys())}


# ── Sour Service ─────────────────────────────────────────────────────────────

@app.post("/calc/sour/check-carbon-steel")
def sour_cs(req: SourCSReq):
    from core.sour_service import check_sour_service_carbon_steel, SourEnvironment
    env = SourEnvironment(req.h2s_pp_kpa, req.total_pressure_bar, req.temperature_c)
    r = check_sour_service_carbon_steel(req.uns, req.hardness_hv, env)
    return {"acceptable": r.acceptable, "failures": r.failures,
            "warnings": r.warnings, "notes": r.notes}

@app.post("/calc/sour/check-cra")
def sour_cra(req: SourCRAReq):
    from core.sour_service import check_sour_service_cra, SourEnvironment
    env = SourEnvironment(req.h2s_pp_kpa, req.total_pressure_bar, req.temperature_c,
                          chlorides_ppm=req.chlorides_ppm)
    r = check_sour_service_cra(req.uns, req.hardness_hv, env)
    return {"acceptable": r.acceptable, "failures": r.failures,
            "warnings": r.warnings, "notes": r.notes}


# ── Welding ──────────────────────────────────────────────────────────────────

@app.post("/calc/welding/assessment")
def weld_assessment(req: WeldingReq):
    from core.welding import carbon_equivalent, preheat_temperature, haz_hardness, pwht_requirement
    ce = carbon_equivalent(req.C, req.Mn, req.Si, req.Cr, req.Mo, req.V, req.Ni, req.Cu)
    ph = preheat_temperature(ce.CE_IIW, req.thickness_mm, req.hydrogen_level)
    haz = haz_hardness(ce.CE_IIW, req.C)
    pw = pwht_requirement(req.thickness_mm, ce.CE_IIW)
    return {"CE_IIW": ce.CE_IIW, "Pcm": ce.Pcm,
            "preheat_c": ph.preheat_c, "HAZ_max_HV": haz.max_hardness_hv,
            "sour_acceptable": haz.acceptable_for_sour,
            "PWHT_required": pw.required, "PWHT_temp_c": pw.min_temp_c}

@app.post("/calc/welding/filler")
def weld_filler(req: FillerReq):
    from core.weld_procedures import recommend_filler
    r = recommend_filler(req.base_metal_uns, req.proc)
    return {"base_metal": r.base_metal_uns,
            "fillers": [{"aws": f.aws_class, "name": f.name, "process": f.process}
                        for f in r.recommended],
            "notes": r.notes}


# ── Nelson Curves ────────────────────────────────────────────────────────────

@app.post("/calc/nelson/check")
def nelson_check(req: NelsonReq):
    from core.process_equipment import check_nelson_curve
    try:
        r = check_nelson_curve(req.material, req.temperature_c, req.operating_pressure_bar)
        return {"acceptable": r.acceptable, "max_pressure_bar": r.max_allowed_pressure_bar,
                "margin_pct": r.margin_pct}
    except MaterialNotFoundError as e:
        raise HTTPException(404, str(e))

@app.get("/calc/nelson/materials")
def nelson_materials():
    from core.process_equipment import NELSON_CURVES
    return {"materials": list(NELSON_CURVES.keys())}


# ── Heater Tube ──────────────────────────────────────────────────────────────

@app.post("/calc/heater-tube/design")
def heater_tube(req: HeaterTubeReq):
    from core.process_equipment import api530_tube_design
    try:
        r = api530_tube_design(req.material, req.od_mm, req.design_temp_c, req.design_pressure_mpa)
        return {"required_thickness_mm": r.required_thickness_mm,
                "allowable_stress_mpa": r.allowable_stress_mpa,
                "rupture_stress_mpa": r.rupture_stress_mpa}
    except MaterialNotFoundError as e:
        raise HTTPException(404, str(e))


# ── CUI ──────────────────────────────────────────────────────────────────────

@app.post("/calc/cui/risk")
def cui_risk(req: CUIReq):
    from core.process_equipment import cui_risk_assessment
    r = cui_risk_assessment(req.temperature_c, req.material, req.insulation_type)
    return {"risk_level": r.risk_level, "factors": r.factors,
            "recommendations": r.recommendations}


# ── Sulfidation ──────────────────────────────────────────────────────────────

@app.post("/calc/sulfidation/rate")
def sulfidation(req: SulfidationReq):
    from core.process_equipment import mcconomy_sulfidation_rate
    try:
        r = mcconomy_sulfidation_rate(req.material, req.temperature_c, req.sulfur_pct)
        return {"rate_mm_yr": r.rate_mm_yr, "notes": r.notes}
    except MaterialNotFoundError as e:
        raise HTTPException(404, str(e))


# ── Naphthenic Acid ──────────────────────────────────────────────────────────

@app.post("/calc/naphthenic-acid")
def naphthenic(req: NapAcidReq):
    from core.process_equipment import naphthenic_acid_corrosion
    r = naphthenic_acid_corrosion(req.tan, req.temperature_c, req.velocity_m_s, material=req.material)
    return {"rate_mm_yr": r.rate_mm_yr, "notes": r.notes}


# ── Remaining Life ───────────────────────────────────────────────────────────

@app.post("/calc/remaining-life")
def calc_remaining_life(req: RemainingLifeReq):
    from core.inspection import remaining_life
    r = remaining_life(req.current_thickness_mm, req.min_thickness_mm, req.corrosion_rate_mm_yr)
    return {"remaining_life_yr": r.remaining_life_yr,
            "next_inspection_yr": r.next_inspection_yr}


# ── Corrosion Trend ──────────────────────────────────────────────────────────

@app.post("/calc/corrosion-trend")
def calc_corrosion_trend(req: CorrosionTrendReq):
    from core.inspection import corrosion_trend
    readings = [(r[0], r[1]) for r in req.readings]
    r = corrosion_trend(readings)
    return {"short_term_rate": r.short_term_rate_mm_yr,
            "long_term_rate": r.long_term_rate_mm_yr,
            "recommended_rate": r.recommended_rate_mm_yr, "confidence": r.confidence}


# ── NDE Selection ────────────────────────────────────────────────────────────

@app.post("/calc/nde/select")
def nde_select(req: NDESelectReq):
    from core.inspection import select_nde_method
    r = select_nde_method(req.damage_type, req.material_type, req.access)
    return {"primary": r.primary.name, "secondary": r.secondary.name if r.secondary else None,
            "reason": r.reason}


# ── Advanced Material Selection ──────────────────────────────────────────────

@app.post("/calc/material-select/advanced")
def advanced_select(req: AdvancedSelectReq):
    from core.material_selection_advanced import select_materials
    r = select_materials(
        min_yield_mpa=req.min_yield_mpa, max_density=req.max_density,
        max_cost=req.max_cost, max_temp_c=req.max_temp_c,
        corrosion_min=req.corrosion_min, sort_by=req.sort_by, limit=req.limit)
    return {"total_candidates": r.total_candidates,
            "alloys": [{"uns": a.uns, "name": a.name, "yield_mpa": a.yield_mpa,
                         "density": a.density_kg_m3, "cost": a.relative_cost}
                        for a in r.alloys]}

@app.get("/calc/material-select/mds/{uns}")
def get_mds(uns: str):
    from core.material_selection_advanced import generate_mds
    try:
        r = generate_mds(uns)
        return {"uns": r.uns, "name": r.name, "family": r.family,
                "mechanical": r.mechanical, "thermal": r.thermal,
                "fabrication": r.fabrication, "applications": r.applications}
    except MaterialNotFoundError as e:
        raise HTTPException(404, str(e))

@app.get("/calc/material-select/database")
def material_database():
    from core.material_selection_advanced import MATERIAL_DB
    return {"count": len(MATERIAL_DB),
            "alloys": [{"uns": a.uns, "name": a.name, "family": a.family}
                        for a in MATERIAL_DB.values()]}


# ── Phase Diagrams ───────────────────────────────────────────────────────────

@app.get("/phase-diagrams")
def list_phase_diagrams():
    from core.phase_diagrams import _SYSTEMS
    return {"systems": list(_SYSTEMS.keys())}

@app.post("/phase-diagrams/query")
def query_phase(req: PhaseDiagramReq):
    from core.phase_diagrams import query_phase_diagram
    try:
        r = query_phase_diagram(req.system, req.composition, req.temperature_c)
        return {"system": r.system, "region": r.region_name,
                "phases": r.phases, "notes": r.notes}
    except InvalidInputError as e:
        raise HTTPException(400, str(e))

@app.post("/phase-diagrams/schaeffler")
def schaeffler(req: SchaefflerReq):
    from core.phase_diagrams import schaeffler_prediction
    r = schaeffler_prediction(req.Cr, req.Ni, req.Mo, req.Mn, req.Si, req.Nb, req.C, req.N)
    return {"cr_eq": r.cr_eq, "ni_eq": r.ni_eq, "microstructure": r.microstructure,
            "ferrite_number": r.ferrite_number, "notes": r.notes}


# ── Failure Analysis ─────────────────────────────────────────────────────────

@app.post("/calc/failure-analysis/identify")
def failure_identify(req: FailureIDReq):
    from core.failure_analysis import identify_failure_modes
    results = identify_failure_modes(req.symptoms, req.material_uns, req.temperature_c)
    return [{"code": r.mode.code, "name": r.mode.name, "confidence": r.confidence,
             "matching": r.matching_symptoms} for r in results[:10]]

@app.post("/calc/fmea/pressure-vessel")
def fmea_pv(req: FMEAReq):
    from core.failure_analysis import generate_fmea
    r = generate_fmea(req.equipment_tag, req.service, req.material_uns,
                      req.temperature_c, req.sour)
    return {"equipment": r.equipment_tag, "max_rpn": r.max_rpn,
            "critical_count": len(r.critical_items),
            "items": [{"component": i.component, "failure_mode": i.failure_mode,
                        "rpn": i.rpn, "recommendation": i.recommendation}
                       for i in r.items]}


# ── Reliability / POD ────────────────────────────────────────────────────────

@app.get("/calc/reliability/pod-curves")
def list_pod_curves():
    from core.probabilistic import POD_CURVES
    return {"methods": list(POD_CURVES.keys())}

@app.get("/calc/reliability/pod/{method}/{a}")
def get_pod(method: str, a: float):
    from core.probabilistic import POD_CURVES
    if method not in POD_CURVES:
        raise HTTPException(404, f"POD curve '{method}' not found")
    pod = POD_CURVES[method].pod_at(a)
    return {"method": method, "crack_mm": a, "pod": round(pod, 4)}


# ── Phase 3 routers ──────────────────────────────────────────────────────────

try:
    from api.uncertainty_routes import router as _uncertainty_router
    app.include_router(_uncertainty_router, prefix="/calc", tags=["uncertainty"])
except Exception as _e:
    import warnings; warnings.warn(f"uncertainty_routes not loaded: {_e}")

try:
    from api.digital_thread_routes import router as _dt_router
    app.include_router(_dt_router, prefix="/calc", tags=["digital-thread"])
except Exception as _e:
    import warnings; warnings.warn(f"digital_thread_routes not loaded: {_e}")

try:
    from api.inspection_routes import router as _insp_router
    app.include_router(_insp_router, prefix="/calc", tags=["inspection-rbi"])
except Exception as _e:
    import warnings; warnings.warn(f"inspection_routes not loaded: {_e}")

try:
    from api.standards_routes import router as _std_router
    app.include_router(_std_router, prefix="/standards", tags=["standards-rag"])
except Exception as _e:
    import warnings; warnings.warn(f"standards_routes not loaded: {_e}")

try:
    from api.research_routes import router as _res_router
    app.include_router(_res_router, prefix="/research", tags=["research"])
except Exception as _e:
    import warnings; warnings.warn(f"research_routes not loaded: {_e}")

try:
    from api.fea_routes import router as _fea_router
    app.include_router(_fea_router, prefix="/calc", tags=["fea"])
except Exception as _e:
    import warnings; warnings.warn(f"fea_routes not loaded: {_e}")


# ── New Pydantic models ───────────────────────────────────────────────────────

class ExternalPressureCylReq(BaseModel):
    external_pressure_mpa: float
    outside_diameter_mm: float
    unsupported_length_mm: float
    elastic_modulus_gpa: float = 200.0
    yield_strength_mpa: float = 250.0
    corrosion_allowance_mm: float = 0.0

class ExternalPressureSphReq(BaseModel):
    external_pressure_mpa: float
    outside_radius_mm: float
    elastic_modulus_gpa: float = 200.0
    yield_strength_mpa: float = 250.0
    corrosion_allowance_mm: float = 0.0

class NozzleFullReq(BaseModel):
    shell_thickness_mm: float
    shell_allowable_mpa: float
    nozzle_od_mm: float
    nozzle_thickness_mm: float
    nozzle_allowable_mpa: float
    design_pressure_mpa: float
    joint_efficiency: float = 1.0
    inward_projection_mm: float = 0.0
    pad_thickness_mm: float = 0.0
    pad_od_mm: float = 0.0

class PWHTReq(BaseModel):
    p_number: int
    thickness_mm: float

class FlangeReq(BaseModel):
    B_mm: float
    A_mm: float
    C_mm: float
    t_mm: float
    g0_mm: float
    g1_mm: float
    h_hub_mm: float
    gasket_type: str = "spiral_wound_ss"
    gasket_od_mm: float = 0.0
    gasket_id_mm: float = 0.0
    n_bolts: int = 8
    bolt_root_area_mm2: float = 150.0
    Sb_allowable_hot_mpa: float = 138.0
    Sa_allowable_cold_mpa: float = 172.0
    design_pressure_mpa: float = 1.0
    allowable_stress_mpa: float = 138.0
    allowable_stress_cold_mpa: float = 172.0

class BoltTorqueReq(BaseModel):
    target_bolt_load_n: float
    bolt_diameter_mm: float
    friction_condition: str = "lubricated"

class ZickReq(BaseModel):
    vessel_weight_n: float
    shell_od_mm: float
    shell_thickness_mm: float
    vessel_length_mm: float
    saddle_angle_deg: float = 120.0
    A_mm: float = 0.0
    head_depth_mm: float = 0.0
    allowable_stress_mpa: float = 138.0
    ring_stiffener: bool = False

class WindReq(BaseModel):
    vessel_height_m: float
    vessel_od_mm: float
    vessel_weight_n: float
    wind_speed_kmh: float = 160.0
    exposure_category: str = "B"
    importance_factor: float = 1.15
    skirt_thickness_mm: float = 12.0
    skirt_diameter_mm: float = 0.0
    n_anchor_bolts: int = 8
    allowable_stress_mpa: float = 138.0

class SeismicReq(BaseModel):
    vessel_weight_n: float
    vessel_height_m: float
    vessel_od_mm: float
    SDS: float = 0.5
    SD1: float = 0.3
    importance_factor: float = 1.25
    R_factor: float = 3.0
    skirt_thickness_mm: float = 12.0
    skirt_diameter_mm: float = 0.0
    allowable_stress_mpa: float = 138.0

class ErosionAPI14EReq(BaseModel):
    density_kg_m3: float
    flow_velocity_m_s: float
    c_factor: float = 100.0
    service_factor: float = 1.0

class ErosionDNVReq(BaseModel):
    velocity_m_s: float
    particle_diameter_mm: float = 0.3
    particle_density_kg_m3: float = 2650.0
    fluid_density_kg_m3: float = 900.0
    pipe_diameter_mm: float = 100.0
    geometry: str = "elbow_90"
    material_hardness_hv: float = 200.0
    sand_rate_kg_s: float = 0.001

class HeatExchangerReq(BaseModel):
    Q_duty_kw: float
    T_hot_in_c: float
    T_hot_out_c: float
    T_cold_in_c: float
    T_cold_out_c: float
    tube_od_mm: float = 25.4
    tube_thickness_mm: float = 2.11
    tube_length_m: float = 4.88
    n_tube_passes: int = 2
    shell_id_mm: float = 600.0
    shell_side_service: str = "cooling_water_tower"
    tube_side_service: str = "steam_non_oil_bearing"
    U_estimated_w_m2k: float = 600.0
    design_pressure_shell_mpa: float = 1.0
    allowable_stress_tubesheet_mpa: float = 138.0
    tubesheet_material_factor_F: float = 1.0

class TubeExpansionReq(BaseModel):
    tube_id_original_mm: float
    tube_id_expanded_mm: float
    tube_wall_thickness_mm: float
    tubesheet_hole_dia_mm: float = 0.0

class InhibitorReq(BaseModel):
    fluid_type: str = "oil"
    temperature_c: float
    pressure_bar: float
    co2_pct: float = 0.0
    h2s_ppm: float = 0.0
    chlorides_ppm: float = 0.0
    velocity_m_s: float = 1.0
    material: str = "carbon_steel"
    oxygen_ppb: float = 0.0


# ── External Pressure ─────────────────────────────────────────────────────────

@app.post("/calc/asme-viii/external-pressure/cylinder")
def calc_ext_pressure_cyl(req: ExternalPressureCylReq):
    from core.asme_viii import external_pressure_cylinder
    r = external_pressure_cylinder(
        req.external_pressure_mpa, req.outside_diameter_mm,
        req.unsupported_length_mm, req.elastic_modulus_gpa,
        req.yield_strength_mpa, req.corrosion_allowance_mm)
    return {
        "required_thickness_mm": r.required_thickness_mm,
        "allowable_pressure_mpa": r.allowable_pressure_mpa,
        "L_over_Do": r.L_over_Do,
        "Do_over_t": r.Do_over_t,
        "geometric_factor_A": r.geometric_factor_A,
        "adequate": r.adequate,
        "iterations": r.iterations,
        "notes": r.notes,
    }

@app.post("/calc/asme-viii/external-pressure/sphere")
def calc_ext_pressure_sph(req: ExternalPressureSphReq):
    from core.asme_viii import external_pressure_sphere
    r = external_pressure_sphere(
        req.external_pressure_mpa, req.outside_radius_mm,
        req.elastic_modulus_gpa, req.yield_strength_mpa,
        req.corrosion_allowance_mm)
    return {
        "required_thickness_mm": r.required_thickness_mm,
        "allowable_pressure_mpa": r.allowable_pressure_mpa,
        "Do_over_t": r.Do_over_t,
        "adequate": r.adequate,
        "notes": r.notes,
    }


# ── Nozzle Full UG-37 ─────────────────────────────────────────────────────────

@app.post("/calc/asme-viii/nozzle-full")
def calc_nozzle_full(req: NozzleFullReq):
    from core.asme_viii import nozzle_reinforcement_full
    r = nozzle_reinforcement_full(
        req.shell_thickness_mm, req.shell_allowable_mpa,
        req.nozzle_od_mm, req.nozzle_thickness_mm, req.nozzle_allowable_mpa,
        req.design_pressure_mpa, req.joint_efficiency,
        req.inward_projection_mm, req.pad_thickness_mm, req.pad_od_mm)
    return {
        "A_required_mm2": r.A_required_mm2,
        "A1_shell_mm2": r.A1_shell_mm2,
        "A2_nozzle_mm2": r.A2_nozzle_mm2,
        "A3_inward_mm2": r.A3_inward_mm2,
        "A5_pad_mm2": r.A5_pad_mm2,
        "A_total_mm2": r.A_total_mm2,
        "adequate": r.adequate,
        "nozzle_bore_mm": r.nozzle_bore_mm,
        "notes": r.notes,
    }


# ── PWHT Lookup ───────────────────────────────────────────────────────────────

@app.post("/calc/asme-viii/pwht")
def calc_pwht(req: PWHTReq):
    from core.asme_viii import pwht_lookup
    r = pwht_lookup(req.p_number, req.thickness_mm)
    return {
        "p_number": r.p_number,
        "thickness_mm": r.thickness_mm,
        "required": r.required,
        "temp_range_c": {"min": r.temp_range_c[0], "max": r.temp_range_c[1]},
        "min_hold_time_min": r.min_hold_time_min,
        "max_heating_rate_c_hr": r.max_heating_rate_c_hr,
        "max_cooling_rate_c_hr": r.max_cooling_rate_c_hr,
        "notes": r.notes,
    }

@app.get("/calc/asme-viii/pwht/p-numbers")
def list_p_numbers():
    from core.asme_viii import _PWHT_TABLE
    return {"p_numbers": sorted(_PWHT_TABLE.keys())}


# ── Flange Design App 2 ───────────────────────────────────────────────────────

@app.post("/calc/flange/app2")
def calc_flange(req: FlangeReq):
    from core.flange_design import asme_app2_flange
    try:
        r = asme_app2_flange(
            req.B_mm, req.A_mm, req.C_mm, req.t_mm,
            req.g0_mm, req.g1_mm, req.h_hub_mm,
            req.gasket_type, req.gasket_od_mm, req.gasket_id_mm,
            req.n_bolts, req.bolt_root_area_mm2,
            req.Sb_allowable_hot_mpa, req.Sa_allowable_cold_mpa,
            req.design_pressure_mpa, req.allowable_stress_mpa,
            req.allowable_stress_cold_mpa)
        return {
            "gasket_reaction_dia_mm": r.G_gasket_reaction_dia_mm,
            "Wm1_operating_n": r.Wm1_operating_n,
            "Wm2_seating_n": r.Wm2_seating_n,
            "Am_required_mm2": r.Am_required_mm2,
            "Ab_actual_mm2": r.Ab_actual_mm2,
            "bolts_adequate": r.bolts_adequate,
            "Mo_operating_nm": r.Mo_operating_nm,
            "Mg_seating_nm": r.Mg_seating_nm,
            "M_design_nm": r.M_design_nm,
            "operating_stresses": {
                "SH_hub_mpa": r.operating.SH_hub_mpa,
                "SR_radial_mpa": r.operating.SR_radial_mpa,
                "ST_tangential_mpa": r.operating.ST_tangential_mpa,
                "SH_allowable": r.operating.SH_allowable_mpa,
                "hub_ok": r.operating.hub_ok,
                "radial_ok": r.operating.radial_ok,
                "tangential_ok": r.operating.tangential_ok,
            },
            "seating_stresses": {
                "SH_hub_mpa": r.seating.SH_hub_mpa,
                "SR_radial_mpa": r.seating.SR_radial_mpa,
                "ST_tangential_mpa": r.seating.ST_tangential_mpa,
                "hub_ok": r.seating.hub_ok,
                "radial_ok": r.seating.radial_ok,
                "tangential_ok": r.seating.tangential_ok,
            },
            "notes": r.notes,
        }
    except Exception as e:
        raise HTTPException(400, str(e))

@app.get("/calc/flange/gasket-types")
def list_gasket_types():
    from core.flange_design import GASKET_DATA
    return {"gasket_types": [
        {"key": k, "m_factor": v[0], "y_mpa": v[1]}
        for k, v in GASKET_DATA.items()
    ]}

@app.post("/calc/flange/bolt-torque")
def calc_bolt_torque(req: BoltTorqueReq):
    from core.flange_design import bolt_torque
    try:
        return bolt_torque(req.target_bolt_load_n, req.bolt_diameter_mm,
                           req.friction_condition)
    except Exception as e:
        raise HTTPException(400, str(e))


# ── Vessel Supports ───────────────────────────────────────────────────────────

@app.post("/calc/supports/zick-saddle")
def calc_zick(req: ZickReq):
    from core.vessel_supports import zick_saddle_analysis
    try:
        r = zick_saddle_analysis(
            req.vessel_weight_n, req.shell_od_mm, req.shell_thickness_mm,
            req.vessel_length_mm, req.saddle_angle_deg, req.A_mm,
            req.head_depth_mm, req.allowable_stress_mpa, req.ring_stiffener)
        return {
            "Q_saddle_reaction_n": r.Q_saddle_reaction_n,
            "M_midspan_nm": r.M_midspan_nm,
            "M_saddle_nm": r.M_saddle_nm,
            "S1_longitudinal_bending_mpa": r.S1_longitudinal_bending_mpa,
            "S2_tangential_shear_mpa": r.S2_tangential_shear_mpa,
            "S3_circumferential_horn_mpa": r.S3_circumferential_bending_horn_mpa,
            "S5_axial_compression_mpa": r.S5_axial_compression_mpa,
            "longitudinal_ok": r.longitudinal_ok,
            "shear_ok": r.shear_ok,
            "horn_ok": r.horn_ok,
            "notes": r.notes,
        }
    except Exception as e:
        raise HTTPException(400, str(e))

@app.post("/calc/supports/wind-asce7")
def calc_wind(req: WindReq):
    from core.vessel_supports import wind_load_asce7
    try:
        r = wind_load_asce7(
            req.vessel_height_m, req.vessel_od_mm, req.vessel_weight_n,
            req.wind_speed_kmh, req.exposure_category, req.importance_factor,
            req.skirt_thickness_mm, req.skirt_diameter_mm,
            req.n_anchor_bolts, req.allowable_stress_mpa)
        return {
            "qz_velocity_pressure_pa": r.qz_pa,
            "F_wind_n": r.F_wind_n,
            "M_overturning_nm": r.M_overturning_nm,
            "skirt_shell_stress_mpa": r.skirt_shell_stress_mpa,
            "skirt_adequate": r.skirt_adequate,
            "anchor_bolt_tension_n": r.anchor_bolt_tension_n,
            "anchor_bolt_shear_n": r.anchor_bolt_shear_n,
            "notes": r.notes,
        }
    except Exception as e:
        raise HTTPException(400, str(e))

@app.post("/calc/supports/seismic-asce7")
def calc_seismic(req: SeismicReq):
    from core.vessel_supports import seismic_load_asce7
    try:
        r = seismic_load_asce7(
            req.vessel_weight_n, req.vessel_height_m, req.vessel_od_mm,
            req.SDS, req.SD1, req.importance_factor, req.R_factor,
            req.skirt_thickness_mm, req.skirt_diameter_mm,
            req.allowable_stress_mpa)
        return {
            "Cs_seismic_coeff": r.Cs_seismic_coeff,
            "V_base_shear_n": r.V_base_shear_n,
            "M_seismic_nm": r.M_seismic_nm,
            "skirt_stress_mpa": r.skirt_stress_mpa,
            "skirt_adequate": r.skirt_adequate,
            "notes": r.notes,
        }
    except Exception as e:
        raise HTTPException(400, str(e))


# ── Erosion-Corrosion ─────────────────────────────────────────────────────────

@app.post("/calc/erosion/api-14e")
def calc_erosion_api14e(req: ErosionAPI14EReq):
    from core.process_equipment import erosion_velocity_api14e
    try:
        r = erosion_velocity_api14e(
            req.density_kg_m3, req.flow_velocity_m_s,
            req.c_factor, req.service_factor)
        return {
            "velocity_limit_m_s": r.velocity_limit_m_s,
            "velocity_actual_m_s": r.velocity_actual_m_s,
            "acceptable": r.acceptable,
            "notes": r.notes,
        }
    except Exception as e:
        raise HTTPException(400, str(e))

@app.post("/calc/erosion/dnv-o501")
def calc_erosion_dnv(req: ErosionDNVReq):
    from core.process_equipment import erosion_rate_dnv_o501
    try:
        r = erosion_rate_dnv_o501(
            req.velocity_m_s, req.particle_diameter_mm,
            req.particle_density_kg_m3, req.fluid_density_kg_m3,
            1e-3, req.pipe_diameter_mm, req.geometry,
            req.material_hardness_hv, req.sand_rate_kg_s)
        return {
            "erosion_rate_mm_yr": r.erosion_rate_mm_yr,
            "velocity_limit_m_s": r.velocity_limit_m_s,
            "velocity_actual_m_s": r.velocity_actual_m_s,
            "acceptable": r.acceptable,
            "notes": r.notes,
        }
    except Exception as e:
        raise HTTPException(400, str(e))

@app.get("/calc/erosion/dnv-geometries")
def list_dnv_geometries():
    return {"geometries": ["elbow_90", "elbow_45", "tee", "straight",
                           "reducer", "valve_globe"]}


# ── Heat Exchanger TEMA ───────────────────────────────────────────────────────

@app.post("/calc/heat-exchanger/tema")
def calc_tema(req: HeatExchangerReq):
    from core.process_equipment import tema_heat_exchanger
    try:
        r = tema_heat_exchanger(
            req.Q_duty_kw, req.T_hot_in_c, req.T_hot_out_c,
            req.T_cold_in_c, req.T_cold_out_c,
            req.tube_od_mm, req.tube_thickness_mm, req.tube_length_m,
            req.n_tube_passes, req.shell_id_mm,
            req.shell_side_service, req.tube_side_service,
            req.U_estimated_w_m2k, req.design_pressure_shell_mpa,
            req.allowable_stress_tubesheet_mpa, req.tubesheet_material_factor_F)
        return {
            "Q_duty_kw": r.Q_duty_kw,
            "LMTD_c": r.LMTD_c,
            "U_overall_w_m2k": r.U_overall_w_m2k,
            "area_required_m2": r.area_required_m2,
            "tubesheet_thickness_mm": r.tubesheet_thickness_mm,
            "n_tubes": r.n_tubes,
            "tube_od_mm": r.tube_od_mm,
            "tube_length_m": r.tube_length_m,
            "fouling_factor_total_m2kw": r.fouling_factor_total,
            "notes": r.notes,
        }
    except Exception as e:
        raise HTTPException(400, str(e))

@app.get("/calc/heat-exchanger/fouling-services")
def list_fouling_services():
    from core.process_equipment import TEMA_FOULING
    return {"services": {k: v for k, v in TEMA_FOULING.items()}}


# ── Tube Expansion ────────────────────────────────────────────────────────────

@app.post("/calc/tube-expansion")
def calc_tube_expansion(req: TubeExpansionReq):
    from core.process_equipment import tube_expansion_ratio
    try:
        return tube_expansion_ratio(
            req.tube_id_original_mm, req.tube_id_expanded_mm,
            req.tube_wall_thickness_mm, req.tubesheet_hole_dia_mm)
    except Exception as e:
        raise HTTPException(400, str(e))


# ── Inhibitor Selection ───────────────────────────────────────────────────────

@app.post("/calc/inhibitor/select")
def calc_inhibitor(req: InhibitorReq):
    from core.process_equipment import inhibitor_selection
    try:
        r = inhibitor_selection(
            req.fluid_type, req.temperature_c, req.pressure_bar,
            req.co2_pct, req.h2s_ppm, req.chlorides_ppm,
            req.velocity_m_s, req.material, req.oxygen_ppb)
        return {
            "mechanism_identified": r.mechanism,
            "inhibitor_class": r.inhibitor_class,
            "recommended_inhibitor": r.recommended_inhibitor,
            "dosage_ppm": {"min": r.dosage_ppm[0], "max": r.dosage_ppm[1]},
            "compatibility_warnings": r.compatibility_warnings,
            "notes": r.notes,
        }
    except Exception as e:
        raise HTTPException(400, str(e))
