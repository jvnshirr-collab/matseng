"""
Seed +25 additional materials (total 30 in DB).
Run after db/seed.py: python db/seed_extended.py
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.database import get_session
from core.models import (
    Material, MaterialFamily, MechanicalProperty, ThermalProperty,
    ChemicalComposition,
)
from core.logging import get_logger

log = get_logger(__name__)

EXTENDED_MATERIALS = [
    {"name": "304 Stainless Steel", "uns": "S30400", "common_name": "304",
     "family": "Stainless Steel",
     "yield": 205, "tensile": 515, "elong": 40, "hv": 155, "E": 193,
     "pr": 0.29, "density": 7930, "charpy": 180},
    {"name": "2205 Duplex Stainless Steel", "uns": "S32205", "common_name": "2205",
     "family": "Stainless Steel",
     "yield": 450, "tensile": 620, "elong": 25, "hv": 260, "E": 200,
     "pr": 0.30, "density": 7800, "charpy": 100},
    {"name": "SAF 2507 Super Duplex", "uns": "S32750", "common_name": "2507",
     "family": "Stainless Steel",
     "yield": 550, "tensile": 800, "elong": 20, "hv": 290, "E": 200,
     "pr": 0.30, "density": 7850, "charpy": 80},
    {"name": "17-4 PH Stainless Steel", "uns": "S17400", "common_name": "17-4PH",
     "family": "Stainless Steel",
     "yield": 1070, "tensile": 1170, "elong": 10, "hv": 375, "E": 197,
     "pr": 0.27, "density": 7810, "charpy": 20},
    {"name": "254 SMO (6Mo)", "uns": "S31254", "common_name": "254SMO",
     "family": "Stainless Steel",
     "yield": 310, "tensile": 650, "elong": 35, "hv": 220, "E": 195,
     "pr": 0.30, "density": 8000, "charpy": 150},
    {"name": "2.25Cr-1Mo (Grade 22)", "uns": "K21590", "common_name": "Gr22",
     "family": "Carbon Steel",
     "yield": 310, "tensile": 515, "elong": 20, "hv": 180, "E": 210,
     "pr": 0.30, "density": 7830, "charpy": 40},
    {"name": "9Cr-1Mo-V (Grade 91)", "uns": "K91560", "common_name": "Gr91",
     "family": "Carbon Steel",
     "yield": 415, "tensile": 585, "elong": 20, "hv": 220, "E": 215,
     "pr": 0.29, "density": 7770, "charpy": 40},
    {"name": "AISI 4140 Alloy Steel", "uns": "G41400", "common_name": "4140",
     "family": "Carbon Steel",
     "yield": 690, "tensile": 1020, "elong": 18, "hv": 310, "E": 205,
     "pr": 0.29, "density": 7850, "charpy": 30},
    {"name": "AISI 4340 Alloy Steel", "uns": "G43400", "common_name": "4340",
     "family": "Carbon Steel",
     "yield": 860, "tensile": 1100, "elong": 15, "hv": 340, "E": 205,
     "pr": 0.29, "density": 7850, "charpy": 25},
    {"name": "Inconel 718", "uns": "N07718", "common_name": "IN-718",
     "family": "Nickel Alloy",
     "yield": 1100, "tensile": 1380, "elong": 12, "hv": 390, "E": 200,
     "pr": 0.29, "density": 8190, "charpy": 35},
    {"name": "Hastelloy C-276", "uns": "N10276", "common_name": "C-276",
     "family": "Nickel Alloy",
     "yield": 355, "tensile": 790, "elong": 40, "hv": 195, "E": 205,
     "pr": 0.31, "density": 8890, "charpy": 250},
    {"name": "Hastelloy C-22", "uns": "N06022", "common_name": "C-22",
     "family": "Nickel Alloy",
     "yield": 345, "tensile": 785, "elong": 45, "hv": 190, "E": 205,
     "pr": 0.31, "density": 8690, "charpy": 240},
    {"name": "Incoloy 825", "uns": "N08825", "common_name": "825",
     "family": "Nickel Alloy",
     "yield": 241, "tensile": 586, "elong": 30, "hv": 160, "E": 196,
     "pr": 0.29, "density": 8140, "charpy": 150},
    {"name": "Alloy 800H", "uns": "N08810", "common_name": "800H",
     "family": "Nickel Alloy",
     "yield": 170, "tensile": 450, "elong": 30, "hv": 140, "E": 196,
     "pr": 0.30, "density": 7940, "charpy": 180},
    {"name": "AA6061-T6", "uns": "A96061", "common_name": "6061-T6",
     "family": "Aluminum Alloy",
     "yield": 276, "tensile": 310, "elong": 12, "hv": 107, "E": 69,
     "pr": 0.33, "density": 2700, "charpy": 15},
    {"name": "AA7075-T651", "uns": "A97075", "common_name": "7075-T651",
     "family": "Aluminum Alloy",
     "yield": 503, "tensile": 572, "elong": 11, "hv": 175, "E": 72,
     "pr": 0.33, "density": 2810, "charpy": 10},
    {"name": "AA2024-T351", "uns": "A92024", "common_name": "2024-T351",
     "family": "Aluminum Alloy",
     "yield": 345, "tensile": 470, "elong": 20, "hv": 137, "E": 73,
     "pr": 0.33, "density": 2780, "charpy": 12},
    {"name": "CP Titanium Grade 2", "uns": "R50250", "common_name": "CP-Ti-Gr2",
     "family": "Titanium Alloy",
     "yield": 275, "tensile": 345, "elong": 20, "hv": 145, "E": 103,
     "pr": 0.34, "density": 4510, "charpy": 60},
    {"name": "Cu-30Ni (Cupronickel)", "uns": "C71500", "common_name": "Cu-30Ni",
     "family": "Carbon Steel",
     "yield": 170, "tensile": 390, "elong": 35, "hv": 100, "E": 150,
     "pr": 0.34, "density": 8900, "charpy": 100},
    {"name": "Maraging 250", "uns": "K93120", "common_name": "Maraging250",
     "family": "Carbon Steel",
     "yield": 1700, "tensile": 1800, "elong": 10, "hv": 500, "E": 186,
     "pr": 0.30, "density": 8000, "charpy": 15},
    {"name": "Maraging 350", "uns": "K93050", "common_name": "Maraging350",
     "family": "Carbon Steel",
     "yield": 2200, "tensile": 2400, "elong": 6, "hv": 570, "E": 186,
     "pr": 0.30, "density": 8100, "charpy": 10},
    {"name": "EN 10025 S355JR", "uns": None, "common_name": "S355JR",
     "family": "Carbon Steel",
     "yield": 355, "tensile": 510, "elong": 22, "hv": 160, "E": 210,
     "pr": 0.30, "density": 7850, "charpy": 27},
    {"name": "ASTM A105 Forging", "uns": None, "common_name": "A105",
     "family": "Carbon Steel",
     "yield": 250, "tensile": 485, "elong": 22, "hv": 187, "E": 200,
     "pr": 0.30, "density": 7850, "charpy": 30},
    {"name": "PEEK Polymer", "uns": None, "common_name": "PEEK",
     "family": "Carbon Steel",
     "yield": 100, "tensile": 100, "elong": 50, "hv": 30, "E": 3.5,
     "pr": 0.40, "density": 1300, "charpy": 5},
    {"name": "Alumina (Al2O3) Ceramic", "uns": None, "common_name": "Alumina",
     "family": "Carbon Steel",
     "yield": 0, "tensile": 300, "elong": 0, "hv": 1500, "E": 380,
     "pr": 0.22, "density": 3950, "charpy": 2},
]


def seed_extended() -> None:
    with get_session() as session:
        existing = session.query(Material).count()
        if existing >= 30:
            log.info(f"Already have {existing} materials — skipping extended seed")
            return

        # Get existing families
        from core.models import MaterialFamily
        family_map = {}
        for f in session.query(MaterialFamily).all():
            family_map[f.name] = f

        added = 0
        for md in EXTENDED_MATERIALS:
            # Skip if UNS already exists
            if md["uns"]:
                existing_mat = session.query(Material).filter(
                    Material.uns_number == md["uns"]).first()
                if existing_mat:
                    continue

            fam = family_map.get(md["family"])
            if not fam:
                fam = MaterialFamily(name=md["family"], description=md["family"])
                session.add(fam)
                session.flush()
                family_map[md["family"]] = fam

            mat = Material(
                name=md["name"], uns_number=md["uns"],
                common_name=md["common_name"], family=fam,
            )
            session.add(mat)
            session.flush()

            mech = MechanicalProperty(
                material_id=mat.id, condition="RT",
                yield_strength_mpa=md["yield"],
                tensile_strength_mpa=md["tensile"],
                elongation_pct=md["elong"],
                hardness_hv=md["hv"],
                elastic_modulus_gpa=md["E"],
                poisson_ratio=md["pr"],
                density_kg_m3=md["density"],
                charpy_j=md["charpy"],
            )
            session.add(mech)
            added += 1

        log.info(f"Seeded {added} extended materials (total now {existing + added})")


if __name__ == "__main__":
    print("Seeding extended materials...")
    seed_extended()
    print("Done — extended materials seeded.")
