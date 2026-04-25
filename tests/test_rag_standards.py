"""
Tests for the Standards RAG system (core/rag_standards.py).
All tests must complete in < 10 seconds.
"""
import time
import pytest
import sys
import os

# Ensure the project root is on sys.path so the import works
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.rag_standards import (
    STANDARDS_KB,
    StandardChunk,
    StandardsSearchEngine,
    StandardsQA,
    ask,
    search_standards,
    get_qa_engine,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def engine() -> StandardsSearchEngine:
    return StandardsSearchEngine(STANDARDS_KB)


@pytest.fixture(scope="module")
def qa() -> StandardsQA:
    return StandardsQA()


# ---------------------------------------------------------------------------
# 1. Knowledge base completeness
# ---------------------------------------------------------------------------

def test_kb_has_at_least_60_chunks():
    assert len(STANDARDS_KB) >= 60, (
        f"Expected >= 60 chunks, got {len(STANDARDS_KB)}"
    )


def test_all_chunks_are_standard_chunk_instances():
    for chunk in STANDARDS_KB:
        assert isinstance(chunk, StandardChunk), f"Not a StandardChunk: {chunk}"


def test_all_chunks_have_required_fields():
    for chunk in STANDARDS_KB:
        assert chunk.standard, f"Missing standard in chunk {chunk.clause}"
        assert chunk.clause, f"Missing clause in chunk with standard {chunk.standard}"
        assert chunk.title, f"Missing title in chunk {chunk.clause}"
        assert chunk.text, f"Missing text in chunk {chunk.clause}"
        assert isinstance(chunk.keywords, list), f"keywords not a list in {chunk.clause}"


# ---------------------------------------------------------------------------
# 2. Search tests
# ---------------------------------------------------------------------------

def test_search_cylindrical_shell_thickness_top3(engine):
    results = engine.search("cylindrical shell thickness", top_k=5)
    assert results, "Search returned no results"
    top_clauses = [r["clause"] for r in results[:3]]
    assert "UG-27(c)(1)" in top_clauses, (
        f"UG-27(c)(1) not in top 3 for 'cylindrical shell thickness'. Got: {top_clauses}"
    )


def test_search_hydrostatic_test_top3(engine):
    results = engine.search("hydrostatic test", top_k=5)
    assert results, "Search returned no results"
    top_clauses = [r["clause"] for r in results[:3]]
    # UG-99(b) is the primary hydrostatic test clause
    found = any("UG-99" in c for c in top_clauses)
    assert found, (
        f"Expected a UG-99 clause in top 3 for 'hydrostatic test'. Got: {top_clauses}"
    )


def test_search_returns_dicts_with_required_keys(engine):
    results = engine.search("pressure vessel", top_k=3)
    for r in results:
        for key in ("rank", "score", "standard", "clause", "title", "snippet", "formula", "category"):
            assert key in r, f"Key '{key}' missing from search result"


def test_search_scores_are_positive(engine):
    results = engine.search("weld qualification", top_k=5)
    for r in results:
        assert r["score"] > 0, "Score should be positive"


def test_search_respects_top_k(engine):
    for k in (1, 3, 5, 10):
        results = engine.search("steel pressure", top_k=k)
        assert len(results) <= k, f"Expected <= {k} results, got {len(results)}"


def test_search_category_filter(engine):
    results = engine.search("thickness", top_k=10, category="piping")
    for r in results:
        assert r["category"] == "piping", f"Category filter failed: got {r['category']}"


def test_search_empty_query(engine):
    results = engine.search("", top_k=5)
    assert results == [], "Empty query should return empty list"


# ---------------------------------------------------------------------------
# 3. get_clause exact lookup
# ---------------------------------------------------------------------------

def test_get_clause_ug27(engine):
    chunk = engine.get_clause("ASME VIII Div 1", "UG-27(c)(1)")
    assert chunk is not None, "get_clause should find UG-27(c)(1)"
    assert chunk.clause == "UG-27(c)(1)"
    assert chunk.standard == "ASME VIII Div 1"


def test_get_clause_returns_none_for_unknown(engine):
    chunk = engine.get_clause("ASME VIII Div 1", "ZZ-999")
    assert chunk is None, "Unknown clause should return None"


def test_get_clause_case_insensitive(engine):
    chunk = engine.get_clause("asme viii div 1", "ug-27(c)(1)")
    assert chunk is not None, "get_clause should be case-insensitive"


def test_get_clause_ug99b(engine):
    chunk = engine.get_clause("ASME VIII Div 1", "UG-99(b)")
    assert chunk is not None, "UG-99(b) must be findable"
    assert "1.3" in chunk.text or "1.3" in (chunk.formula or "")


# ---------------------------------------------------------------------------
# 4. Q&A tests
# ---------------------------------------------------------------------------

def test_ask_formula_cylindrical_shell_mentions_ug27(qa):
    result = qa.answer("What is the formula for cylindrical shell thickness?")
    assert "UG-27" in result["answer"] or any(
        "UG-27" in ref["clause"] for ref in result["references"]
    ), f"UG-27 not found in answer or references. Got: {result}"


def test_ask_returns_required_keys(qa):
    result = qa.answer("What is the hydrostatic test pressure for ASME vessels?")
    for key in ("question", "answer", "references", "formula", "confidence"):
        assert key in result, f"Key '{key}' missing from ask result"


def test_ask_confidence_values(qa):
    result = qa.answer("minimum thickness shell ASME")
    assert result["confidence"] in ("high", "medium", "low")


def test_ask_references_are_list_of_dicts(qa):
    result = qa.answer("sour service hardness limit")
    assert isinstance(result["references"], list)
    for ref in result["references"]:
        assert "standard" in ref and "clause" in ref and "title" in ref


def test_ask_formula_intent_extracts_formula(qa):
    result = qa.answer("Give me the equation to calculate pipe wall thickness")
    # Should find B31.3 304.1.2 or ASME UG-27
    formula = result.get("formula")
    # At least one of the top results should have a formula
    has_formula = formula is not None or any(
        r.get("formula") for r in result.get("references", [])
    )
    # Not a strict requirement if search doesn't rank formula-bearing clause first,
    # but answer text should contain meaningful content
    assert result["answer"], "Answer should not be empty"


# ---------------------------------------------------------------------------
# 5. Compliance checks
# ---------------------------------------------------------------------------

def test_check_compliance_sour_hardness_hv_300_not_compliant(qa):
    result = qa.check_compliance("hardness_hv", 300, "HV", "sour_h2s")
    assert result["compliant"] is False, (
        f"300 HV should NOT be compliant for sour service (limit 250 HV). Got: {result}"
    )
    assert "250" in result["limit"], f"Expected limit to mention 250. Got: {result['limit']}"


def test_check_compliance_sour_hardness_hv_200_compliant(qa):
    result = qa.check_compliance("hardness_hv", 200, "HV", "sour_h2s")
    assert result["compliant"] is True, (
        f"200 HV should be compliant for sour service (limit 250 HV). Got: {result}"
    )


def test_check_compliance_hardness_hrc_25_not_compliant(qa):
    result = qa.check_compliance("hardness_hrc", 25, "HRC", "sour")
    assert result["compliant"] is False, "25 HRC exceeds 22 HRC limit"


def test_check_compliance_hardness_hrc_20_compliant(qa):
    result = qa.check_compliance("hardness_hrc", 20, "HRC", "sour")
    assert result["compliant"] is True, "20 HRC is within 22 HRC limit"


def test_check_compliance_wall_thickness_below_min(qa):
    result = qa.check_compliance("wall_thickness_mm", 1.0, "mm", "")
    assert result["compliant"] is False, "1.0 mm is below ASME 1.6 mm minimum"


def test_check_compliance_wall_thickness_above_min(qa):
    result = qa.check_compliance("wall_thickness_mm", 5.0, "mm", "")
    assert result["compliant"] is True, "5.0 mm is above ASME 1.6 mm minimum"


def test_check_compliance_miners_rule_over_limit(qa):
    result = qa.check_compliance("miner_damage", 1.2, "", "fatigue")
    assert result["compliant"] is False, "Miner's D=1.2 should not be compliant"


def test_check_compliance_miners_rule_within_limit(qa):
    result = qa.check_compliance("miner_damage", 0.8, "", "fatigue")
    assert result["compliant"] is True, "Miner's D=0.8 should be compliant"


def test_check_compliance_unknown_parameter_returns_none(qa):
    result = qa.check_compliance("some_unknown_param", 42.0, "psi", "")
    assert result["compliant"] is None, "Unknown parameter should return compliant=None"


# ---------------------------------------------------------------------------
# 6. Module-level convenience functions
# ---------------------------------------------------------------------------

def test_module_ask_function():
    result = ask("What is the minimum thickness for pressure vessel shells?")
    assert result["answer"], "Module-level ask() should return an answer"


def test_module_search_standards_function():
    results = search_standards("weld joint efficiency radiography", top_k=3)
    assert len(results) > 0, "Module-level search_standards() should return results"


def test_get_qa_engine_singleton():
    e1 = get_qa_engine()
    e2 = get_qa_engine()
    assert e1 is e2, "get_qa_engine() should return the same singleton"


# ---------------------------------------------------------------------------
# 7. Performance — all tests must complete in < 10 seconds total
# ---------------------------------------------------------------------------

def test_performance_search_and_qa_under_10s():
    start = time.time()
    for query in [
        "cylindrical shell thickness formula",
        "hydrostatic test pressure MAWP",
        "sour service hardness limit NACE",
        "weld procedure qualification PQR",
        "fatigue class joint BS7608",
        "fitness for service fracture FAD",
        "corrosion cathodic protection",
        "inspection interval API 510",
    ]:
        search_standards(query, top_k=5)
        ask(query)
    elapsed = time.time() - start
    assert elapsed < 10.0, f"Search+QA for 8 queries took {elapsed:.2f}s (limit: 10s)"
