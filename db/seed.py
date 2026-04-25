"""
Database initialization and seeding with 5 base materials.
Run: python db/seed.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.database import Base, get_engine, get_session
from core.models import (
    Material, MaterialFamily, MechanicalProperty, ThermalProperty,
    ChemicalComposition, StandardReference,
)
from core.logging import get_logger

log = get_logger(__name__)


def init_db() -> None:
    """Create all tables."""
    engine = get_engine()
    Base.metadata.create_all(engine)
    log.info("Database tables created")


def seed_base_materials() -> None:
    """Seed 5 base alloys with full property data."""
    with get_session() as session:
        # Check if already seeded
        count = session.query(Material).count()
        if count > 0:
            log.info(f"Database already has {count} materials — skipping base seed")
            return

        # Create families
        families = {
            "Stainless Steel": MaterialFamily(name="Stainless Steel",
                description="Chromium-bearing corrosion-resistant steels"),
            "Carbon Steel": MaterialFamily(name="Carbon Steel",
                description="Plain carbon and low-alloy structural steels"),
            "Nickel Alloy": MaterialFamily(name="Nickel Alloy",
                description="Nickel-based high-performance alloys"),
            "Titanium Alloy": MaterialFamily(name="Titanium Alloy",
                description="Titanium-based lightweight alloys"),
            "Aluminum Alloy": MaterialFamily(name="Aluminum Alloy",
                description="Aluminum-based lightweight alloys"),
        }
        for f in families.values():
            session.add(f)
        session.flush()

        materials_data = [
            {
                "name": "AISI 316L Stainless Steel",
                "uns": "S31603",
                "common_name": "316L",
                "family": "Stainless Steel",
                "mech": {"yield_strength_mpa": 170, "tensile_strength_mpa": 485,
                         "elongation_pct": 40, "hardness_hv": 155,
                         "elastic_modulus_gpa": 193, "poisson_ratio": 0.27,
                         "density_kg_m3": 7990, "charpy_j": 200},
                "thermal": [
                    (20, 15.0, 15.9e-6, 500),
                    (100, 16.0, 16.5e-6, 510),
                    (300, 19.0, 17.5e-6, 530),
                    (500, 22.0, 18.4e-6, 550),
                ],
                "composition": {"C": (0, 0.03, 0.02), "Cr": (16.0, 18.0, 17.0),
                                "Ni": (10.0, 14.0, 12.0), "Mo": (2.0, 3.0, 2.5),
                                "Mn": (0, 2.0, 1.5), "Si": (0, 0.75, 0.5),
                                "Fe": (0, 0, 65.0)},
                "standards": [("ASTM_A240_316L", "316L"), ("ASTM_A182_F316L", "F316L")],
            },
            {
                "name": "ASTM A36 Carbon Steel",
                "uns": "K02600",
                "common_name": "A36",
                "family": "Carbon Steel",
                "mech": {"yield_strength_mpa": 250, "tensile_strength_mpa": 400,
                         "elongation_pct": 23, "hardness_hv": 119,
                         "elastic_modulus_gpa": 200, "poisson_ratio": 0.26,
                         "density_kg_m3": 7850, "charpy_j": 40},
                "thermal": [
                    (20, 51.0, 11.7e-6, 486),
                    (100, 49.0, 12.1e-6, 502),
                    (300, 44.0, 13.1e-6, 540),
                ],
                "composition": {"C": (0, 0.26, 0.20), "Mn": (0, 1.40, 0.80),
                                "Si": (0, 0.40, 0.20), "Fe": (0, 0, 98.0)},
                "standards": [("ASTM_A36", "A36")],
            },
            {
                "name": "ASTM A516 Grade 70 Carbon Steel",
                "uns": "K02501",
                "common_name": "A516-70",
                "family": "Carbon Steel",
                "mech": {"yield_strength_mpa": 260, "tensile_strength_mpa": 485,
                         "elongation_pct": 21, "hardness_hv": 137,
                         "elastic_modulus_gpa": 200, "poisson_ratio": 0.30,
                         "density_kg_m3": 7850, "charpy_j": 34},
                "thermal": [
                    (20, 51.0, 11.7e-6, 486),
                    (100, 49.0, 12.1e-6, 502),
                    (300, 44.0, 13.1e-6, 540),
                    (500, 36.0, 14.0e-6, 590),
                ],
                "composition": {"C": (0, 0.27, 0.22), "Mn": (0.85, 1.20, 1.10),
                                "Si": (0.15, 0.40, 0.25), "Fe": (0, 0, 97.5)},
                "standards": [("ASME_SA516_Gr70", "Gr 70")],
            },
            {
                "name": "Inconel 625",
                "uns": "N06625",
                "common_name": "IN-625",
                "family": "Nickel Alloy",
                "mech": {"yield_strength_mpa": 414, "tensile_strength_mpa": 827,
                         "elongation_pct": 30, "hardness_hv": 185,
                         "elastic_modulus_gpa": 208, "poisson_ratio": 0.28,
                         "density_kg_m3": 8440, "charpy_j": 250},
                "thermal": [
                    (20, 9.8, 12.8e-6, 410),
                    (100, 10.8, 13.0e-6, 427),
                    (300, 14.2, 13.7e-6, 460),
                    (600, 19.6, 14.8e-6, 515),
                ],
                "composition": {"Ni": (58.0, 72.0, 62.0), "Cr": (20.0, 23.0, 21.5),
                                "Mo": (8.0, 10.0, 9.0), "Nb": (3.15, 4.15, 3.6),
                                "Fe": (0, 5.0, 3.0)},
                "standards": [],
            },
            {
                "name": "Ti-6Al-4V",
                "uns": "R56400",
                "common_name": "Ti-6Al-4V",
                "family": "Titanium Alloy",
                "mech": {"yield_strength_mpa": 880, "tensile_strength_mpa": 950,
                         "elongation_pct": 14, "hardness_hv": 349,
                         "elastic_modulus_gpa": 114, "poisson_ratio": 0.34,
                         "density_kg_m3": 4430, "charpy_j": 24},
                "thermal": [
                    (20, 6.7, 8.6e-6, 526),
                    (100, 7.4, 8.9e-6, 544),
                    (300, 9.5, 9.5e-6, 590),
                    (500, 12.1, 10.1e-6, 650),
                ],
                "composition": {"Ti": (0, 0, 89.5), "Al": (5.5, 6.75, 6.0),
                                "V": (3.5, 4.5, 4.0), "Fe": (0, 0.30, 0.15),
                                "O": (0, 0.20, 0.15)},
                "standards": [],
            },
        ]

        for md in materials_data:
            mat = Material(
                name=md["name"], uns_number=md["uns"],
                common_name=md["common_name"],
                family=families[md["family"]],
            )
            session.add(mat)
            session.flush()

            mech = MechanicalProperty(material_id=mat.id, condition="RT", **md["mech"])
            session.add(mech)

            for temp_c, cond, exp, cp in md["thermal"]:
                tp = ThermalProperty(
                    material_id=mat.id, temp_c=temp_c,
                    conductivity_w_mk=cond, expansion_per_c=exp,
                    specific_heat_j_kgk=cp,
                )
                session.add(tp)

            for elem, (lo, hi, nom) in md["composition"].items():
                cc = ChemicalComposition(
                    material_id=mat.id, element=elem,
                    min_pct=lo, max_pct=hi, nominal_pct=nom,
                )
                session.add(cc)

            for std_key, grade in md["standards"]:
                sr = StandardReference(
                    material_id=mat.id, standard_key=std_key, grade=grade,
                )
                session.add(sr)

        log.info("Seeded 5 base materials")


if __name__ == "__main__":
    print("Initializing MatSEng database...")
    init_db()
    seed_base_materials()
    print("Done — 5 base materials seeded.")
