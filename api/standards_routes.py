"""
FastAPI router: Engineering Standards RAG endpoints.
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional

router = APIRouter()


class SearchReq(BaseModel):
    query: str
    top_k: int = 5
    category: str = ""


class AskReq(BaseModel):
    question: str


class ComplianceCheckReq(BaseModel):
    parameter: str   # e.g. "hardness_hv", "wall_thickness_mm"
    value: float
    unit: str = ""
    service: str = ""  # e.g. "sour_h2s", "cyclic_fatigue"


@router.post("/search")
def search_standards(req: SearchReq):
    from core.rag_standards import search_standards as _search
    results = _search(req.query, top_k=req.top_k)
    if req.category:
        results = [r for r in results if r["category"] == req.category]
    return {"query": req.query, "results": results}


@router.post("/ask")
def ask_standard(req: AskReq):
    from core.rag_standards import ask
    return ask(req.question)


@router.get("/clause/{standard_code}/{clause_id}")
def get_clause(standard_code: str, clause_id: str):
    from core.rag_standards import get_qa_engine
    engine = get_qa_engine().engine
    std = standard_code.replace("_", " ")
    chunk = engine.get_clause(std, clause_id)
    if chunk is None:
        raise HTTPException(404, f"Clause {clause_id} not found in {std}")
    return {
        "standard": chunk.standard,
        "clause": chunk.clause,
        "title": chunk.title,
        "text": chunk.text,
        "formula": chunk.formula,
        "keywords": chunk.keywords,
    }


@router.post("/check-compliance")
def check_compliance_endpoint(req: ComplianceCheckReq):
    from core.rag_standards import get_qa_engine
    qa = get_qa_engine()
    return qa.check_compliance(req.parameter, req.value, req.unit, req.service)


@router.get("/categories")
def list_categories():
    from core.rag_standards import STANDARDS_KB
    cats = sorted(set(c.category for c in STANDARDS_KB if c.category))
    stds = sorted(set(c.standard for c in STANDARDS_KB))
    return {
        "categories": cats,
        "standards": stds,
        "total_chunks": len(STANDARDS_KB),
    }
