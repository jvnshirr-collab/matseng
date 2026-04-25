"""
ORM models — 8 tables for material data storage.
"""
from datetime import datetime

from sqlalchemy import (
    DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base


class MaterialFamily(Base):
    __tablename__ = "material_families"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    materials: Mapped[list["Material"]] = relationship(back_populates="family")


class Material(Base):
    __tablename__ = "materials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    uns_number: Mapped[str | None] = mapped_column(String(20), unique=True, index=True)
    common_name: Mapped[str | None] = mapped_column(String(100))
    family_id: Mapped[int | None] = mapped_column(ForeignKey("material_families.id"))
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )

    family: Mapped["MaterialFamily | None"] = relationship(back_populates="materials")
    mechanical_properties: Mapped[list["MechanicalProperty"]] = relationship(
        back_populates="material", cascade="all, delete-orphan"
    )
    thermal_properties: Mapped[list["ThermalProperty"]] = relationship(
        back_populates="material", cascade="all, delete-orphan"
    )
    chemical_compositions: Mapped[list["ChemicalComposition"]] = relationship(
        back_populates="material", cascade="all, delete-orphan"
    )
    standard_references: Mapped[list["StandardReference"]] = relationship(
        back_populates="material", cascade="all, delete-orphan"
    )


class MechanicalProperty(Base):
    __tablename__ = "mechanical_properties"
    __table_args__ = (
        UniqueConstraint("material_id", "condition", name="uq_mech_mat_cond"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"), nullable=False)
    condition: Mapped[str] = mapped_column(String(100), default="RT")  # room-temp
    yield_strength_mpa: Mapped[float | None] = mapped_column(Float)
    tensile_strength_mpa: Mapped[float | None] = mapped_column(Float)
    elongation_pct: Mapped[float | None] = mapped_column(Float)
    reduction_area_pct: Mapped[float | None] = mapped_column(Float)
    hardness_hv: Mapped[float | None] = mapped_column(Float)
    elastic_modulus_gpa: Mapped[float | None] = mapped_column(Float)
    poisson_ratio: Mapped[float | None] = mapped_column(Float)
    density_kg_m3: Mapped[float | None] = mapped_column(Float)
    charpy_j: Mapped[float | None] = mapped_column(Float)

    material: Mapped["Material"] = relationship(back_populates="mechanical_properties")


class ThermalProperty(Base):
    __tablename__ = "thermal_properties"
    __table_args__ = (
        UniqueConstraint("material_id", "temp_c", name="uq_thermal_mat_temp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"), nullable=False)
    temp_c: Mapped[float] = mapped_column(Float, nullable=False)
    conductivity_w_mk: Mapped[float | None] = mapped_column(Float)
    expansion_per_c: Mapped[float | None] = mapped_column(Float)
    specific_heat_j_kgk: Mapped[float | None] = mapped_column(Float)

    material: Mapped["Material"] = relationship(back_populates="thermal_properties")


class ChemicalComposition(Base):
    __tablename__ = "chemical_compositions"
    __table_args__ = (
        UniqueConstraint("material_id", "element", name="uq_chem_mat_elem"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"), nullable=False)
    element: Mapped[str] = mapped_column(String(10), nullable=False)
    min_pct: Mapped[float | None] = mapped_column(Float)
    max_pct: Mapped[float | None] = mapped_column(Float)
    nominal_pct: Mapped[float | None] = mapped_column(Float)

    material: Mapped["Material"] = relationship(back_populates="chemical_compositions")


class StandardReference(Base):
    __tablename__ = "standard_references"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"), nullable=False)
    standard_key: Mapped[str] = mapped_column(String(100), nullable=False)
    grade: Mapped[str | None] = mapped_column(String(50))
    notes: Mapped[str | None] = mapped_column(Text)

    material: Mapped["Material"] = relationship(back_populates="standard_references")


class TestCondition(Base):
    __tablename__ = "test_conditions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    material_id: Mapped[int] = mapped_column(ForeignKey("materials.id"), nullable=False)
    test_type: Mapped[str] = mapped_column(String(50))  # tensile, impact, creep, etc.
    temperature_c: Mapped[float | None] = mapped_column(Float)
    strain_rate: Mapped[float | None] = mapped_column(Float)
    result_value: Mapped[float | None] = mapped_column(Float)
    result_unit: Mapped[str | None] = mapped_column(String(30))
    notes: Mapped[str | None] = mapped_column(Text)


class PhaseDiagramPoint(Base):
    __tablename__ = "phase_diagram_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    system: Mapped[str] = mapped_column(String(20), nullable=False)  # fe_c, al_cu, etc.
    composition_pct: Mapped[float] = mapped_column(Float, nullable=False)
    temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    phase_region: Mapped[str] = mapped_column(String(100), nullable=False)
