"""
Seed v2 — adds 150+ alloys from alloy_data_master.
Run: python db/seed_v2.py
Safe to run multiple times (skips existing UNS numbers).
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.database import get_session
from core.models import (
    Material, MaterialFamily, MechanicalProperty,
    ThermalProperty, ChemicalComposition, StandardReference,
)
from core.logging import get_logger

log = get_logger(__name__)

FAMILY_DESCRIPTIONS = {
    "Carbon Steel":                         "Plain carbon and ASTM structural/pressure vessel steels",
    "Low-Alloy Steel":                      "Low-alloy and API pipeline steels",
    "Cr-Mo Steel":                          "Chromium-molybdenum alloy steels for elevated-temp service",
    "Stainless Steel Austenitic":           "FCC austenitic stainless steels (200/300 series)",
    "Stainless Steel Duplex":               "Duplex and super-duplex ferritic-austenitic stainless steels",
    "Stainless Steel Ferritic/Martensitic": "400-series ferritic and martensitic stainless steels",
    "Stainless Steel PH":                   "Precipitation-hardening stainless steels",
    "Nickel Alloy":                         "Nickel-based alloys for high-temperature and corrosion service",
    "Cobalt Alloy":                         "Cobalt-based alloys for wear, high-temperature and biomedical",
    "Aluminum Alloy":                       "Aluminium alloys — all series",
    "Titanium Alloy":                       "Titanium alloys — CP and alpha/beta/beta grades",
    "Copper Alloy":                         "Copper alloys — brasses, bronzes, Cu-Ni",
    "Tool Steel":                           "Tool steels — cold-work, hot-work, high-speed",
    "Cast Iron":                            "Gray, ductile/nodular and malleable cast irons",
    "Specialty/Other":                      "Specialty alloys — Invar, Kovar, Nitinol, Zircaloy, 9Ni",
}


def get_or_create_family(session, name: str) -> MaterialFamily:
    fam = session.query(MaterialFamily).filter_by(name=name).first()
    if not fam:
        fam = MaterialFamily(
            name=name,
            description=FAMILY_DESCRIPTIONS.get(name, ""),
        )
        session.add(fam)
        session.flush()
    return fam


def seed_alloy(session, data: dict, families: dict) -> bool:
    """Seed one alloy. Returns True if added, False if skipped."""
    uns = data.get("uns")

    # Skip if UNS already in DB
    if uns:
        if session.query(Material).filter_by(uns_number=uns).first():
            return False

    family_name = data.get("family", "Carbon Steel")
    if family_name not in families:
        families[family_name] = get_or_create_family(session, family_name)

    mat = Material(
        name=data["name"],
        uns_number=uns,
        common_name=data.get("common_name"),
        family=families[family_name],
        description=data.get("description", ""),
    )
    session.add(mat)
    session.flush()

    # ── RT mechanical properties ──────────────────────────────────────────
    mech_map = [
        ("yield_strength_mpa",   "yield_mpa"),
        ("tensile_strength_mpa", "tensile_mpa"),
        ("elongation_pct",       "elong_pct"),
        ("hardness_hv",          "hardness_hv"),
        ("elastic_modulus_gpa",  "elastic_gpa"),
        ("poisson_ratio",        "poisson"),
        ("density_kg_m3",        "density"),
        ("charpy_j",             "charpy_j"),
    ]
    mech_kwargs = {orm_k: data[dk] for orm_k, dk in mech_map
                   if dk in data and data[dk] is not None}
    if mech_kwargs:
        session.add(MechanicalProperty(material_id=mat.id, condition="RT", **mech_kwargs))

    # ── Elevated temperature properties ───────────────────────────────────
    used_conditions: set[str] = {"RT"}
    for row in data.get("elevated", []):
        if len(row) < 2:
            continue
        temp_c = row[0]
        cond = f"{int(temp_c)}C" if temp_c >= 0 else f"m{int(abs(temp_c))}C"
        if cond in used_conditions:
            continue
        used_conditions.add(cond)
        kw: dict = {}
        if len(row) > 1 and row[1] is not None:
            kw["yield_strength_mpa"] = row[1]
        if len(row) > 2 and row[2] is not None:
            kw["tensile_strength_mpa"] = row[2]
        if len(row) > 3 and row[3] is not None:
            kw["elastic_modulus_gpa"] = row[3]
        if kw:
            try:
                session.add(MechanicalProperty(
                    material_id=mat.id, condition=cond, **kw))
                session.flush()
            except Exception:
                session.rollback()
                # Re-attach mat after rollback
                mat = session.merge(mat)

    # ── Thermal properties ────────────────────────────────────────────────
    used_temps: set[float] = set()
    for row in data.get("thermal", []):
        if len(row) < 4:
            continue
        temp_c = row[0]
        if temp_c in used_temps:
            continue
        if any(v is None for v in row[1:4]):
            continue
        used_temps.add(temp_c)
        try:
            session.add(ThermalProperty(
                material_id=mat.id,
                temp_c=temp_c,
                conductivity_w_mk=row[1],
                expansion_per_c=row[2],
                specific_heat_j_kgk=row[3],
            ))
            session.flush()
        except Exception:
            session.rollback()
            mat = session.merge(mat)

    # ── Chemical composition ──────────────────────────────────────────────
    for element, vals in data.get("comp", {}).items():
        if len(vals) < 3:
            continue
        lo, hi, nom = vals[0], vals[1], vals[2]
        try:
            session.add(ChemicalComposition(
                material_id=mat.id,
                element=element,
                min_pct=lo if lo not in (0, None) else None,
                max_pct=hi if hi not in (0, None) else None,
                nominal_pct=nom if nom not in (0, None) else None,
            ))
            session.flush()
        except Exception:
            session.rollback()
            mat = session.merge(mat)

    # ── Standard references ───────────────────────────────────────────────
    p_note = data.get("asme_p_number")
    for std_tuple in data.get("standards", []):
        if len(std_tuple) < 1:
            continue
        key = std_tuple[0]
        grade = std_tuple[1] if len(std_tuple) > 1 else None
        try:
            session.add(StandardReference(
                material_id=mat.id,
                standard_key=key,
                grade=grade,
                notes=f"P-No: {p_note}" if p_note else None,
            ))
            session.flush()
        except Exception:
            session.rollback()
            mat = session.merge(mat)

    return True


def run_seed() -> tuple[int, int, int]:
    from db.alloy_data_master import ALLOY_DATA

    added = skipped = errors = 0

    with get_session() as session:
        families: dict[str, MaterialFamily] = {}
        for fam in session.query(MaterialFamily).all():
            families[fam.name] = fam

        for data in ALLOY_DATA:
            try:
                if seed_alloy(session, data, families):
                    added += 1
                    if added % 25 == 0:
                        print(f"  ... {added} added so far")
                else:
                    skipped += 1
            except Exception as e:
                log.error(f"Error seeding {data.get('uns', '?')}: {e}")
                errors += 1

    return added, skipped, errors


if __name__ == "__main__":
    print("Running seed_v2 ...")
    added, skipped, errors = run_seed()
    print(f"\nResult: {added} added, {skipped} skipped, {errors} errors")

    # Final count
    from core.database import get_session
    from core.models import Material, MaterialFamily
    with get_session() as s:
        total = s.query(Material).count()
        print(f"Total materials in DB: {total}")
        print("\nBy family:")
        for fam in s.query(MaterialFamily).all():
            n = s.query(Material).filter_by(family_id=fam.id).count()
            if n:
                print(f"  {fam.name}: {n}")
