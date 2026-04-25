"""
Phase 2 standards: +14 standards auto-loaded into STANDARDS_LIBRARY on import.
"""
from standards.index import StandardRequirement, STANDARDS_LIBRARY


def load_phase2_standards() -> None:
    """Load Phase 2 standards into the global library."""
    phase2 = [
        StandardRequirement(
            key="ASME_SA516_Gr60", standard="ASME SA-516", grade="Gr 60",
            min_yield_mpa=220, min_tensile_mpa=415, max_tensile_mpa=550,
            min_elongation_pct=21, max_hardness_hv=187,
            notes="Carbon steel plates for moderate/lower temperature service"),
        StandardRequirement(
            key="ASME_SA516_Gr70", standard="ASME SA-516", grade="Gr 70",
            min_yield_mpa=260, min_tensile_mpa=485, max_tensile_mpa=620,
            min_elongation_pct=17, max_hardness_hv=197,
            notes="Carbon steel plates — most common PV grade"),
        StandardRequirement(
            key="ASTM_A182_F316L", standard="ASTM A182", grade="F316L",
            min_yield_mpa=170, min_tensile_mpa=485,
            min_elongation_pct=30, max_hardness_hv=217,
            notes="316L forging for flanges, fittings, valves"),
        StandardRequirement(
            key="ASTM_A182_F22", standard="ASTM A182", grade="F22 (2.25Cr-1Mo)",
            min_yield_mpa=310, min_tensile_mpa=515,
            min_elongation_pct=20, max_hardness_hv=235,
            notes="Cr-Mo forging for high-temp service"),
        StandardRequirement(
            key="ASTM_A182_F11", standard="ASTM A182", grade="F11 (1.25Cr-0.5Mo)",
            min_yield_mpa=275, min_tensile_mpa=485,
            min_elongation_pct=20, max_hardness_hv=225,
            notes="Cr-Mo forging for moderate-temp service"),
        StandardRequirement(
            key="ASTM_A333_Gr6", standard="ASTM A333", grade="Gr 6",
            min_yield_mpa=240, min_tensile_mpa=415,
            min_elongation_pct=22, min_charpy_j=18, charpy_temp_c=-45,
            notes="Low-temperature seamless pipe"),
        StandardRequirement(
            key="ASTM_A333_Gr3", standard="ASTM A333", grade="Gr 3",
            min_yield_mpa=240, min_tensile_mpa=450,
            min_elongation_pct=22, min_charpy_j=18, charpy_temp_c=-100,
            notes="3.5Ni low-temperature pipe to -100 C"),
        StandardRequirement(
            key="API_5L_GrB", standard="API 5L", grade="Grade B (PSL2)",
            min_yield_mpa=245, min_tensile_mpa=415, max_tensile_mpa=760,
            min_elongation_pct=22,
            notes="Line pipe — basic grade"),
        StandardRequirement(
            key="API_5L_X52", standard="API 5L", grade="X52 (PSL2)",
            min_yield_mpa=360, min_tensile_mpa=460, max_tensile_mpa=760,
            min_elongation_pct=21,
            notes="Line pipe — intermediate strength"),
        StandardRequirement(
            key="API_5L_X65", standard="API 5L", grade="X65 (PSL2)",
            min_yield_mpa=450, min_tensile_mpa=535, max_tensile_mpa=760,
            min_elongation_pct=18,
            notes="Line pipe — high strength"),
        StandardRequirement(
            key="API_5L_X80", standard="API 5L", grade="X80 (PSL2)",
            min_yield_mpa=555, min_tensile_mpa=625, max_tensile_mpa=825,
            min_elongation_pct=18,
            notes="Line pipe — very high strength"),
        StandardRequirement(
            key="EN10028_P265GH", standard="EN 10028-2", grade="P265GH",
            min_yield_mpa=265, min_tensile_mpa=410, max_tensile_mpa=530,
            min_elongation_pct=23,
            notes="European PV plate — moderate temp"),
        StandardRequirement(
            key="EN10028_P355GH", standard="EN 10028-2", grade="P355GH",
            min_yield_mpa=355, min_tensile_mpa=490, max_tensile_mpa=630,
            min_elongation_pct=22,
            notes="European PV plate — higher strength"),
        StandardRequirement(
            key="EN10083_42CrMo4", standard="EN 10083-3", grade="42CrMo4 (QT)",
            min_yield_mpa=750, min_tensile_mpa=1000, max_tensile_mpa=1200,
            min_elongation_pct=11, max_hardness_hrc=34,
            notes="Quenched and tempered alloy steel"),
        StandardRequirement(
            key="ASTM_A193_B7", standard="ASTM A193", grade="B7",
            min_yield_mpa=720, min_tensile_mpa=860,
            max_hardness_hrc=35,
            notes="Cr-Mo bolting for high-temp service"),
        StandardRequirement(
            key="ASTM_A193_B8M", standard="ASTM A193", grade="B8M Class 1",
            min_yield_mpa=170, min_tensile_mpa=515,
            min_elongation_pct=30,
            notes="316 SS bolting — solution annealed"),
    ]

    for std in phase2:
        STANDARDS_LIBRARY[std.key] = std


# Auto-load on import
load_phase2_standards()
