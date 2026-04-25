"""
Database access layer: MaterialRepository and PropertyRepository.
"""
from __future__ import annotations

from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from core.database import get_session
from core.exceptions import DatabaseError, MaterialNotFoundError
from core.logging import get_logger
from core.models import (
    ChemicalComposition,
    Material,
    MaterialFamily,
    MechanicalProperty,
    ThermalProperty,
)

log = get_logger(__name__)


class MaterialRepository:
    """CRUD operations for Material records."""

    def __init__(self, session: Session):
        self._s = session

    # ── Read ──────────────────────────────────────────────────────────────────

    def get_by_id(self, material_id: int) -> Material:
        mat = (
            self._s.query(Material)
            .options(
                joinedload(Material.mechanical_properties),
                joinedload(Material.thermal_properties),
                joinedload(Material.chemical_compositions),
                joinedload(Material.standard_references),
                joinedload(Material.family),
            )
            .filter(Material.id == material_id)
            .first()
        )
        if mat is None:
            raise MaterialNotFoundError(str(material_id))
        return mat

    def get_by_uns(self, uns: str) -> Material:
        mat = (
            self._s.query(Material)
            .filter(Material.uns_number == uns.upper())
            .first()
        )
        if mat is None:
            raise MaterialNotFoundError(uns)
        return mat

    def search(self, query: str) -> list[Material]:
        q = f"%{query}%"
        return (
            self._s.query(Material)
            .filter(
                or_(
                    Material.name.ilike(q),
                    Material.uns_number.ilike(q),
                    Material.common_name.ilike(q),
                )
            )
            .all()
        )

    def list_all(self) -> list[Material]:
        return (
            self._s.query(Material)
            .options(joinedload(Material.family))
            .all()
        )

    def get_or_none(self, name: str) -> Optional[Material]:
        """Return material by common_name or None."""
        return (
            self._s.query(Material)
            .filter(
                or_(
                    Material.common_name.ilike(f"%{name}%"),
                    Material.name.ilike(f"%{name}%"),
                    Material.uns_number.ilike(name),
                )
            )
            .first()
        )

    # ── Write ─────────────────────────────────────────────────────────────────

    def create(self, name: str, uns: Optional[str] = None,
               common_name: Optional[str] = None,
               family_id: Optional[int] = None,
               description: Optional[str] = None) -> Material:
        mat = Material(
            name=name,
            uns_number=uns.upper() if uns else None,
            common_name=common_name,
            family_id=family_id,
            description=description,
        )
        self._s.add(mat)
        self._s.flush()
        log.info("Material created", mat_id=mat.id, name=name)
        return mat

    def delete(self, material_id: int) -> None:
        mat = self.get_by_id(material_id)
        self._s.delete(mat)
        log.info("Material deleted", mat_id=material_id)


class PropertyRepository:
    """Lookup helpers for material properties."""

    def __init__(self, session: Session):
        self._s = session

    def get_mechanical(self, material_id: int,
                       condition: str = "RT") -> Optional[MechanicalProperty]:
        return (
            self._s.query(MechanicalProperty)
            .filter(
                MechanicalProperty.material_id == material_id,
                MechanicalProperty.condition == condition,
            )
            .first()
        )

    def get_thermal_at_temp(self, material_id: int,
                            temp_c: float) -> Optional[ThermalProperty]:
        """Return thermal property closest to requested temperature."""
        rows = (
            self._s.query(ThermalProperty)
            .filter(ThermalProperty.material_id == material_id)
            .all()
        )
        if not rows:
            return None
        return min(rows, key=lambda r: abs(r.temp_c - temp_c))

    def get_composition(self, material_id: int) -> list[ChemicalComposition]:
        return (
            self._s.query(ChemicalComposition)
            .filter(ChemicalComposition.material_id == material_id)
            .all()
        )


def get_material_repo() -> tuple[MaterialRepository, object]:
    """Context-manager helper — yields (repo, session)."""
    with get_session() as session:
        yield MaterialRepository(session), session
