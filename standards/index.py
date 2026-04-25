"""
Standards library: StandardRequirement, StandardsIndex, STANDARDS_LIBRARY.
Phase 1 standards (5 standards).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

from core.exceptions import StandardNotFoundError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class StandardRequirement:
    key: str
    standard: str
    grade: str
    min_yield_mpa: Optional[float] = None
    min_tensile_mpa: Optional[float] = None
    max_tensile_mpa: Optional[float] = None
    min_elongation_pct: Optional[float] = None
    max_hardness_hv: Optional[float] = None
    max_hardness_hrc: Optional[float] = None
    min_charpy_j: Optional[float] = None
    charpy_temp_c: Optional[float] = None
    composition: dict[str, tuple[float, float]] = field(default_factory=dict)
    thickness_range_mm: Optional[tuple[float, float]] = None
    notes: str = ""


STANDARDS_LIBRARY: dict[str, StandardRequirement] = {}


def _register(req: StandardRequirement) -> None:
    STANDARDS_LIBRARY[req.key] = req


# ── Phase 1 standards ────────────────────────────────────────────────────────

_register(StandardRequirement(
    key="ASTM_A240_316L", standard="ASTM A240", grade="316L",
    min_yield_mpa=170, min_tensile_mpa=485, max_tensile_mpa=None,
    min_elongation_pct=40, max_hardness_hv=217,
    composition={"C": (0, 0.03), "Cr": (16.0, 18.0), "Ni": (10.0, 14.0),
                 "Mo": (2.0, 3.0), "Mn": (0, 2.0)},
    notes="Austenitic stainless plate/sheet"))

_register(StandardRequirement(
    key="ASTM_A36", standard="ASTM A36", grade="A36",
    min_yield_mpa=250, min_tensile_mpa=400, max_tensile_mpa=550,
    min_elongation_pct=23, max_hardness_hv=None,
    composition={"C": (0, 0.26), "Mn": (0, 1.40), "Si": (0, 0.40)},
    notes="Structural carbon steel"))

_register(StandardRequirement(
    key="EN10025_S355JR", standard="EN 10025-2", grade="S355JR",
    min_yield_mpa=355, min_tensile_mpa=470, max_tensile_mpa=630,
    min_elongation_pct=22,
    min_charpy_j=27, charpy_temp_c=20,
    notes="European structural steel"))

_register(StandardRequirement(
    key="ASTM_A105", standard="ASTM A105", grade="A105",
    min_yield_mpa=250, min_tensile_mpa=485, max_tensile_mpa=None,
    min_elongation_pct=22, max_hardness_hv=187,
    composition={"C": (0, 0.35), "Mn": (0.60, 1.05), "Si": (0.10, 0.35)},
    notes="Carbon steel forgings for piping"))

_register(StandardRequirement(
    key="ISO_3506_A2_70", standard="ISO 3506-1", grade="A2-70",
    min_yield_mpa=450, min_tensile_mpa=700, max_tensile_mpa=None,
    min_elongation_pct=20,
    notes="Austenitic SS fasteners, property class 70"))


class StandardsIndex:
    """Query standards by key."""

    def get(self, key: str) -> StandardRequirement:
        if key not in STANDARDS_LIBRARY:
            raise StandardNotFoundError(key)
        return STANDARDS_LIBRARY[key]

    def list_all(self) -> list[str]:
        return sorted(STANDARDS_LIBRARY.keys())

    def search(self, query: str) -> list[StandardRequirement]:
        q = query.lower()
        return [s for s in STANDARDS_LIBRARY.values()
                if q in s.key.lower() or q in s.standard.lower() or q in s.grade.lower()]


def check_compliance(
    key: str,
    yield_mpa: Optional[float] = None,
    tensile_mpa: Optional[float] = None,
    elongation_pct: Optional[float] = None,
    hardness_hv: Optional[float] = None,
) -> dict:
    """Quick compliance check against a standard."""
    idx = StandardsIndex()
    req = idx.get(key)
    failures = []

    if yield_mpa is not None and req.min_yield_mpa is not None:
        if yield_mpa < req.min_yield_mpa:
            failures.append(f"Yield {yield_mpa} < {req.min_yield_mpa} MPa")
    if tensile_mpa is not None:
        if req.min_tensile_mpa and tensile_mpa < req.min_tensile_mpa:
            failures.append(f"Tensile {tensile_mpa} < {req.min_tensile_mpa} MPa")
        if req.max_tensile_mpa and tensile_mpa > req.max_tensile_mpa:
            failures.append(f"Tensile {tensile_mpa} > {req.max_tensile_mpa} MPa")
    if elongation_pct is not None and req.min_elongation_pct is not None:
        if elongation_pct < req.min_elongation_pct:
            failures.append(f"Elongation {elongation_pct} < {req.min_elongation_pct}%")
    if hardness_hv is not None and req.max_hardness_hv is not None:
        if hardness_hv > req.max_hardness_hv:
            failures.append(f"Hardness {hardness_hv} > {req.max_hardness_hv} HV")

    return {"passed": len(failures) == 0, "failures": failures, "standard": key}
