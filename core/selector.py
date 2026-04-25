"""
Ashby performance-index material selection backed by the database.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

from core.database import get_session
from core.exceptions import InvalidInputError, MaterialNotFoundError
from core.logging import get_logger
from core.models import Material, MechanicalProperty
from core.repository import MaterialRepository

log = get_logger(__name__)

ASHBY_INDICES = {
    "specific_strength":      lambda y, d: float(y) / float(d) if d else 0.0,
    "specific_stiffness":     lambda e, d: float(e) / float(d) if d else 0.0,
    "strength_per_cost":      lambda y, c: float(y) / float(c) if c else 0.0,
    "yield_strength":         lambda y, _: float(y),
    "tensile_strength":       lambda t, _: float(t),
}


@dataclass
class SelectionCriteria:
    min_yield_mpa: Optional[float] = None
    max_yield_mpa: Optional[float] = None
    min_tensile_mpa: Optional[float] = None
    max_tensile_mpa: Optional[float] = None
    min_elongation_pct: Optional[float] = None
    max_density_kg_m3: Optional[float] = None
    min_density_kg_m3: Optional[float] = None
    performance_index: str = "specific_strength"
    limit: int = 10


@dataclass
class SelectionResult:
    material_id: int
    name: str
    uns_number: Optional[str]
    yield_mpa: Optional[float]
    tensile_mpa: Optional[float]
    density_kg_m3: Optional[float]
    performance_value: float
    rank: int


class MaterialSelector:
    """Select materials from DB using Ashby performance indices."""

    def select(self, criteria: SelectionCriteria) -> list[SelectionResult]:
        if criteria.performance_index not in ASHBY_INDICES:
            raise InvalidInputError(
                f"Unknown performance index: {criteria.performance_index}. "
                f"Valid: {list(ASHBY_INDICES)}"
            )

        with get_session() as session:
            repo = MaterialRepository(session)
            all_mats = repo.list_all()

        results: list[SelectionResult] = []
        for mat in all_mats:
            mech = next(
                (p for p in mat.mechanical_properties if p.condition == "RT"),
                None,
            )
            if mech is None:
                continue

            y = mech.yield_strength_mpa or 0.0
            t = mech.tensile_strength_mpa or 0.0
            d = mech.density_kg_m3 or 0.0
            e = (mech.elastic_modulus_gpa or 0.0) * 1000

            # Apply filters
            if criteria.min_yield_mpa and y < criteria.min_yield_mpa:
                continue
            if criteria.max_yield_mpa and y > criteria.max_yield_mpa:
                continue
            if criteria.min_tensile_mpa and t < criteria.min_tensile_mpa:
                continue
            if criteria.max_tensile_mpa and t > criteria.max_tensile_mpa:
                continue
            if criteria.min_elongation_pct:
                el = mech.elongation_pct or 0.0
                if el < criteria.min_elongation_pct:
                    continue
            if criteria.max_density_kg_m3 and d > criteria.max_density_kg_m3:
                continue
            if criteria.min_density_kg_m3 and d < criteria.min_density_kg_m3:
                continue

            idx_fn = ASHBY_INDICES[criteria.performance_index]
            if criteria.performance_index == "specific_strength":
                perf = idx_fn(y, d)
            elif criteria.performance_index == "specific_stiffness":
                perf = idx_fn(e, d)
            elif criteria.performance_index == "strength_per_cost":
                perf = float(y)  # cost not in DB; use yield as proxy
            elif criteria.performance_index == "yield_strength":
                perf = idx_fn(y, None)
            elif criteria.performance_index == "tensile_strength":
                perf = idx_fn(t, None)
            else:
                perf = 0.0

            results.append(
                SelectionResult(
                    material_id=mat.id,
                    name=mat.name,
                    uns_number=mat.uns_number,
                    yield_mpa=y or None,
                    tensile_mpa=t or None,
                    density_kg_m3=d or None,
                    performance_value=round(perf, 4),
                    rank=0,
                )
            )

        results.sort(key=lambda r: r.performance_value, reverse=True)
        for i, r in enumerate(results[: criteria.limit], start=1):
            r.rank = i

        log.info(
            "Material selection complete",
            index=criteria.performance_index,
            candidates=len(results),
            returned=min(len(results), criteria.limit),
        )
        return results[: criteria.limit]
