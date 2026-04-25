"""
Advanced material selection: 54-alloy database, multi-objective Ashby, MDS generation.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

from core.exceptions import InvalidInputError, MaterialNotFoundError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class AlloyData:
    uns: str
    name: str
    family: str
    yield_mpa: float
    tensile_mpa: float
    elongation_pct: float
    density_kg_m3: float
    elastic_modulus_gpa: float
    thermal_conductivity_w_mk: float
    max_service_temp_c: float
    corrosion_rating: str   # A, B, C, D
    relative_cost: float    # 1.0 = carbon steel baseline
    weldability: str        # Excellent, Good, Fair, Poor
    typical_applications: str


@dataclass
class SelectionResult:
    alloys: list[AlloyData]
    criteria_used: dict
    total_candidates: int


@dataclass
class MDSReport:
    uns: str
    name: str
    family: str
    mechanical: dict
    physical: dict
    thermal: dict
    corrosion: dict
    fabrication: dict
    applications: str
    standards: list[str]


# 54-alloy database
MATERIAL_DB: dict[str, AlloyData] = {
    # Carbon & low-alloy steels
    "K02600": AlloyData("K02600", "ASTM A36", "Carbon Steel", 250, 400, 23, 7850, 200, 52, 370, "D", 1.0, "Excellent", "General structural, weldable"),
    "K02501": AlloyData("K02501", "ASTM A515 Gr.70", "Carbon Steel", 260, 485, 17, 7850, 200, 51, 400, "D", 1.0, "Good", "Elevated temp unfired pressure vessels"),
    "K03006": AlloyData("K03006", "ASTM A106 Gr.B", "Carbon Steel", 240, 415, 30, 7850, 200, 50, 425, "D", 1.1, "Excellent", "High-temp service piping, seamless"),
    "K21590": AlloyData("K21590", "SA-335 P22 alt (2.25Cr-1Mo)", "Cr-Mo Steel", 310, 515, 20, 7830, 210, 38, 595, "C", 2.5, "Good", "High-temp steam piping headers"),
    "K91560": AlloyData("K91560", "SA-335 P91 (9Cr-1Mo-V)", "Cr-Mo Steel", 415, 585, 20, 7760, 216, 35, 650, "C", 3.5, "Fair", "USC boiler main steam lines"),
    "K11572": AlloyData("K11572", "SA-335 P11 (1.25Cr-0.5Mo)", "Cr-Mo Steel", 205, 415, 30, 7840, 208, 40, 580, "C", 1.8, "Good", "Elevated temp piping"),
    "K12047": AlloyData("K12047", "SA-204 Gr.B (0.5Mo)", "Mo Steel", 262, 485, 22, 7850, 205, 44, 450, "D", 1.4, "Good", "Intermediate-temp pressure vessels"),
    # Alloy steels
    "G41400": AlloyData("G41400", "AISI 4140 Q&T (as-rolled)", "Alloy Steel", 655, 1020, 18, 7850, 205, 42, 425, "D", 2.5, "Good", "General engineering shafts, gears, fasteners, axles"),
    "G43400": AlloyData("G43400", "AISI 4340 (aircraft quality)", "Alloy Steel", 862, 1069, 19, 7850, 205, 38, 425, "D", 3.5, "Good", "Landing gear, crankshafts, high-stress aircraft structures"),
    "K93120": AlloyData("K93120", "18Ni(250) Maraging Steel", "Maraging Steel", 1725, 1800, 8, 8000, 190, 26, 400, "D", 12.0, "Good", "Aerospace structures, tooling, rocket motor cases, missile structures"),
    # Stainless steels - austenitic
    "S30400": AlloyData("S30400", "AISI 304 (18Cr-8Ni standard)", "Austenitic SS", 207, 517, 40, 7900, 195, 16, 870, "B", 3.5, "Excellent", "Kitchen equipment, architectural, chemical, food processing"),
    "S31603": AlloyData("S31603", "AISI 316L (low-carbon Mo grade)", "Austenitic SS", 170, 485, 40, 7900, 193, 16, 870, "A", 4.0, "Excellent", "Welded chemical vessels, marine, pharmaceutical, food"),
    "S31703": AlloyData("S31703", "AISI 317L (low-carbon 3.5Mo)", "Austenitic SS", 170, 485, 40, 7900, 193, 15, 870, "A+", 5.5, "Excellent", "Welded piping in sulfuric/phosphoric acid, paper bleaching"),
    "S32100": AlloyData("S32100", "AISI 321 (Ti-stabilised)", "Austenitic SS", 207, 517, 40, 7900, 193, 16, 900, "B", 4.0, "Good", "Sensitisation-resistant service, exhaust manifolds, aircraft"),
    "S34700": AlloyData("S34700", "AISI 347 (Nb-stabilised)", "Austenitic SS", 207, 517, 40, 7900, 193, 16, 900, "B", 4.5, "Good", "High-temperature welded service, better than 321 for creep"),
    "S31254": AlloyData("S31254", "254 SMO (20Cr-18Ni-6Mo-Cu-N)", "Super Austenitic", 300, 650, 35, 8000, 195, 13, 400, "A+", 12.0, "Good", "Seawater, bleach plant, highly corrosive chloride service"),
    "N08904": AlloyData("N08904", "904L (Fe-25Ni-21Cr-4.5Mo-1.5Cu)", "Super Austenitic", 220, 490, 35, 7950, 196, 13, 350, "A+", 9.0, "Good", "Sulfuric acid, phosphoric acid, seawater, high chloride"),
    # Stainless steels - duplex
    "S32205": AlloyData("S32205", "2205 modified (22Cr-5.5Ni-3.1Mo-0.17N)", "Duplex SS", 448, 655, 25, 7800, 200, 17, 300, "A+", 6.8, "Good", "Standard 2205 with optimised N content, preferred spec"),
    "S32750": AlloyData("S32750", "2507 Super Duplex (25Cr-7Ni-4Mo)", "Duplex SS", 550, 795, 15, 7800, 200, 12, 280, "A++", 10.0, "Fair", "Offshore seawater, subsea, FGD, highly corrosive brine"),
    "S32304": AlloyData("S32304", "2304 Lean Duplex (23Cr-4Ni-0.1N)", "Duplex SS", 400, 600, 25, 7800, 200, 17, 280, "A", 4.5, "Good", "Structural, mild chemical, cost-effective duplex"),
    # Stainless steels - martensitic / PH
    "S41000": AlloyData("S41000", "AISI 410 (13Cr general purpose)", "Martensitic SS", 620, 724, 20, 7700, 200, 28, 480, "B", 2.8, "Fair", "Cutlery, valves, pump parts, rifle barrels, mildly corrosive"),
    "S17400": AlloyData("S17400", "17-4 PH H1025 (Cu-NbCb)", "PH SS", 1000, 1069, 12, 7780, 197, 14, 370, "A", 9.0, "Fair", "Gears, shafts, valves, aerospace structural, nuclear fuel"),
    "S15500": AlloyData("S15500", "15-5PH H900 (Cu-precipitation)", "PH SS", 1170, 1310, 10, 7780, 197, 14, 370, "A", 9.5, "Fair", "Aerospace, chemical, nuclear; high strength + corrosion"),
    # Nickel alloys
    "N06625": AlloyData("N06625", "Inconel 625", "Nickel Alloy", 414, 827, 30, 8440, 208, 10, 980, "A", 12.0, "Good", "Extreme corrosion, high temp"),
    "N07718": AlloyData("N07718", "Inconel 718", "Nickel Superalloy", 1100, 1380, 12, 8220, 200, 11, 700, "A", 18.0, "Fair", "Gas turbines, cryogenic to high temp"),
    "N10276": AlloyData("N10276", "Hastelloy C-276 (Ni-16Mo-15Cr-4W)", "Nickel Alloy", 355, 790, 61, 8890, 205, 10, 450, "A++", 28.0, "Good", "Most corrosive chemical environments, FGD, paper mills"),
    "N06022": AlloyData("N06022", "Hastelloy C-22 (Ni-22Cr-13Mo-3W)", "Nickel Alloy", 380, 800, 62, 8690, 205, 12, 450, "A++", 30.0, "Excellent", "Oxidising and reducing corrosives, waste treatment, pharma"),
    "N08825": AlloyData("N08825", "Alloy 825 (Ni-22Cr-42Fe-3Mo-Cu)", "Nickel Alloy", 310, 690, 45, 8140, 196, 11, 450, "A+", 15.0, "Good", "Sulfuric acid, seawater, oil and gas sour service"),
    "N08810": AlloyData("N08810", "Alloy 800H (Fe-33Ni-21Cr, high C+Al+Ti)", "Nickel Alloy", 170, 450, 30, 7940, 196, 12, 900, "B", 9.0, "Good", "High-temperature creep service, steam-methane reformers"),
    "N06600": AlloyData("N06600", "Inconel 600", "Nickel Alloy", 240, 550, 30, 8470, 207, 15, 1100, "A", 10.0, "Good", "Nuclear, chemical"),
    "N06601": AlloyData("N06601", "Inconel 601 (Ni-23Cr-1.4Al)", "Nickel Alloy", 310, 690, 35, 8110, 207, 11, 1175, "A+", 14.0, "Good", "High-temperature oxidation, thermal processing, combustion"),
    "N07725": AlloyData("N07725", "Inconel 725", "Nickel Alloy", 895, 1140, 20, 8310, 200, 11, 650, "A", 17.0, "Fair", "Subsea wellhead connectors, premium bolting"),
    # Titanium alloys
    "R56400": AlloyData("R56400", "Ti-6Al-4V Gr.5 (STA)", "Titanium Alloy", 1100, 1170, 10, 4430, 114, 7, 315, "A+", 12.0, "Fair", "Aerospace fasteners, landing gear, high-strength applications"),
    "R50250": AlloyData("R50250", "CP Ti Grade 2", "Titanium", 275, 345, 20, 4510, 103, 17, 315, "A", 12.0, "Good", "Chemical equipment, marine, heat exchangers"),
    # Aluminum alloys
    "A96061": AlloyData("A96061", "6061-T651 Aluminum", "Aluminum Alloy", 276, 310, 17, 2700, 69, 167, 150, "A", 2.3, "Excellent", "Structural, marine, automotive, bridges, pipelines"),
    "A97075": AlloyData("A97075", "AA7075-T651", "Aluminum Alloy", 503, 572, 11, 2810, 72, 130, 175, "C", 3.0, "Poor", "Aerospace, high-strength"),
    "A92024": AlloyData("A92024", "AA2024-T351", "Aluminum Alloy", 345, 470, 20, 2780, 73, 121, 175, "C", 2.5, "Poor", "Aerospace fuselage"),
    "A95083": AlloyData("A95083", "AA5083-H321", "Aluminum Alloy", 228, 317, 16, 2660, 71, 117, 200, "B", 2.0, "Good", "Marine, cryogenic"),
    # Copper alloys
    "C71500": AlloyData("C71500", "Copper-Nickel 70/30 C715", "Copper Alloy", 138, 380, 30, 8950, 152, 29, 400, "A+", 12.0, "Good", "Seawater condenser tubes, desalination, marine service"),
    "C36000": AlloyData("C36000", "Free-Cutting Brass C360 (free-machining)", "Copper Alloy", 124, 338, 35, 8500, 97, 116, 200, "A", 5.0, "Good", "Screw machine parts, gears, fittings, plumbing products"),
    # Cobalt alloys
    "R30006": AlloyData("R30006", "Stellite 6 (Co-28Cr-4W, standard)", "Cobalt Alloy", 690, 1000, 1, 8440, 216, 14, 900, "A+", 25.0, "Poor", "Most-used hardfacing alloy, valve seats, sawteeth, bearings"),
    # Zirconium
    "R60702": AlloyData("R60702", "Zr 702", "Zirconium", 207, 379, 16, 6510, 99, 23, 350, "A", 30.0, "Fair", "HCl, H2SO4 equipment"),
    # Cast irons
    "F10008": AlloyData("F10008", "Gray Iron (Cl 30)", "Cast Iron", 0, 214, 0, 7150, 100, 46, 300, "D", 0.8, "Poor", "Pump casings, engine blocks"),
    "F33100": AlloyData("F33100", "Austenitic DI (Ni-Resist D-2)", "Cast Iron", 207, 400, 18, 7400, 138, 13, 500, "B", 2.5, "Poor", "High-temperature service, thermal cycling, pump housings"),
    # High-performance polymers (for completeness)
    "PEEK":  AlloyData("PEEK", "PEEK", "Polymer", 100, 100, 50, 1300, 3.5, 0.25, 260, "A", 40.0, "Poor", "Seals, insulators, bearings"),
    "PTFE":  AlloyData("PTFE", "PTFE (Teflon)", "Polymer", 15, 25, 300, 2150, 0.5, 0.25, 260, "A", 5.0, "Poor", "Gaskets, linings, seals"),
    # Ceramics
    "Al2O3": AlloyData("Al2O3", "Alumina (99.5%)", "Ceramic", 0, 300, 0, 3950, 380, 30, 1700, "A", 5.0, "Poor", "Wear parts, insulators"),
    "SiC":   AlloyData("SiC", "Silicon Carbide", "Ceramic", 0, 400, 0, 3210, 410, 120, 1600, "A", 15.0, "Poor", "Extreme wear, heat exchangers"),
    # Refractory metals
    "R04200": AlloyData("R04200", "Niobium Nb-1Zr (ASTM R04261)", "Refractory", 207, 276, 25, 8570, 103, 55, 1200, "B", 100.0, "Good", "Nuclear reactor fuel cladding, superconductor cores, aerospace"),
    "R05200": AlloyData("R05200", "Tantalum (pure, ASTM R05200)", "Refractory", 138, 207, 20, 16600, 186, 57, 1500, "A++", 350.0, "Good", "Acid service (HCl, H2SO4), implants, capacitors, tantalum lining"),
    # Tungsten carbide composites
    "WC_Co": AlloyData("WC_Co", "WC-6%Co", "Cemented Carbide", 0, 1800, 0, 14950, 620, 80, 500, "B", 20.0, "Poor", "Cutting tools, wear parts"),
    # Additional nickel alloys
    "N06059": AlloyData("N06059", "Alloy 59 (Ni-23Cr-16Mo)", "Nickel Alloy", 380, 780, 45, 8600, 205, 11, 450, "A++", 32.0, "Excellent", "Most corrosive acid mixtures, paper bleaching, HF service"),
    "N08020": AlloyData("N08020", "Alloy 20 / Carpenter 20 (Fe-Ni-Cr-Cu-Mo)", "Super Austenitic", 310, 621, 45, 8050, 196, 12, 370, "A+", 9.0, "Good", "Sulfuric acid, phosphoric acid, mixed acid environments"),
    "K93050": AlloyData("K93050", "Maraging 350", "Maraging Steel", 2200, 2400, 6, 8100, 186, 20, 400, "C", 12.0, "Fair", "Tooling, aerospace"),

    # ── Carbon / HSLA / Structural ─────────────────────────────────────────────
    "K11802": AlloyData("K11802", "ASTM A517 Gr.B", "HT Alloy Steel", 690, 795, 16, 7850, 205, 44, 400, "D", 2.2, "Fair", "High-strength pressure vessels, cranes"),
    "K02803": AlloyData("K02803", "A572 Gr.50", "HSLA Steel", 345, 450, 21, 7850, 200, 50, 400, "D", 1.1, "Excellent", "Bridges, buildings, general structural"),
    "K11430": AlloyData("K11430", "ASTM A242 (Corten-type weathering)", "Weathering Steel", 345, 483, 21, 7850, 200, 49, 425, "C", 1.4, "Good", "Exposed structures, architectural weathering applications"),
    "K11538": AlloyData("K11538", "A588 Gr.A (Cor-Ten)", "Weathering Steel", 345, 485, 21, 7860, 200, 47, 350, "C", 1.4, "Good", "Bridges, architecture exposed to weather"),
    "K12020": AlloyData("K12020", "SA-508 Gr.3 Cl.1", "Nuclear Vessel Steel", 345, 550, 18, 7850, 200, 42, 350, "D", 3.5, "Good", "Nuclear reactor pressure vessels"),
    "K12539": AlloyData("K12539", "A508 Cl.3 (nuclear vessel forging)", "Nuclear Vessel Steel", 345, 552, 18, 7850, 200, 36, 370, "D", 5.5, "Good", "Reactor vessel heads, nozzles, flanges, nuclear forgings"),
    "K21248": AlloyData("K21248", "HY-80", "High-Strength Alloy Steel", 550, 690, 20, 7850, 207, 40, 350, "C", 4.0, "Fair", "Naval submarines, armor plate"),
    "K21900": AlloyData("K21900", "HY-100", "High-Strength Alloy Steel", 690, 795, 18, 7850, 207, 38, 350, "C", 4.5, "Fair", "Deep-submersible hulls, naval"),
    "K11695": AlloyData("K11695", "HSLA-80 (Cu-Ni-Cr-Mo naval)", "Ultra-High-Strength Steel", 552, 621, 20, 7850, 207, 45, 425, "D", 3.5, "Good", "Naval vessels, shipbuilding, submarine hull plating"),
    "G15260": AlloyData("G15260", "AISI 1526", "Mn Steel", 310, 550, 18, 7840, 200, 50, 400, "D", 1.2, "Good", "Piping, fasteners"),
    "G30200": AlloyData("G30200", "AISI 302", "Austenitic SS", 205, 515, 40, 7930, 193, 16, 870, "B", 3.0, "Good", "Springs, screens, trim"),
    # Pipeline steels
    "K03014": AlloyData("K03014", "API 5L X52", "Pipeline Steel", 359, 455, 21, 7850, 207, 51, 425, "D", 1.2, "Excellent", "Standard transmission pipelines, oil and gas"),
    "K03018": AlloyData("K03018", "API 5L X60", "Pipeline Steel", 415, 520, 20, 7850, 207, 50, 400, "D", 1.4, "Excellent", "High-pressure gas transmission"),
    "K03023": AlloyData("K03023", "API 5L X70", "Pipeline Steel", 485, 570, 18, 7850, 207, 49, 400, "D", 1.6, "Good", "High-strength gas pipelines"),
    "K03028": AlloyData("K03028", "API 5L X80", "Pipeline Steel", 552, 620, 16, 7850, 207, 48, 400, "D", 1.9, "Good", "Ultra-high pressure, subsea"),

    # ── Cr-Mo heat-resistant steels ────────────────────────────────────────────
    "K41545": AlloyData("K41545", "SA-213 T5 (5Cr-0.5Mo)", "Cr-Mo Steel", 205, 415, 30, 7800, 210, 37, 650, "C", 2.0, "Fair", "Refinery furnace tubes"),
    "K31835": AlloyData("K31835", "SA-387 Gr.5 (5Cr-0.5Mo)", "Cr-Mo Steel", 205, 415, 22, 7800, 210, 37, 650, "C", 2.0, "Fair", "Plate for refinery reactors"),
    "K31830": AlloyData("K31830", "SA-213 T9 (9Cr-1Mo)", "Cr-Mo Steel", 275, 480, 22, 7770, 213, 36, 680, "C", 2.5, "Fair", "Refinery tubes, high-temp service"),
    "K22103": AlloyData("K22103", "SA-335 P22 (2.25Cr-1Mo)", "Cr-Mo Steel", 310, 515, 20, 7830, 210, 38, 595, "C", 2.5, "Good", "Elevated temp piping and headers"),
    "K90941": AlloyData("K90941", "SA-213 T91 (9Cr-1Mo-V tube)", "Cr-Mo Steel", 415, 585, 20, 7770, 215, 36, 650, "D", 3.0, "Fair", "Ultra-supercritical boiler tubes, power plant P91 tube"),
    "K11547": AlloyData("K11547", "SA-213 T11 (1.25Cr-0.5Mo)", "Cr-Mo Steel", 205, 415, 30, 7840, 208, 40, 580, "C", 1.8, "Good", "Boiler superheater tubes"),

    # ── Austenitic stainless steels ────────────────────────────────────────────
    "S30908": AlloyData("S30908", "AISI 309S (25Cr-13Ni, high-temp)", "Austenitic SS", 207, 517, 40, 7900, 200, 15, 1100, "B", 4.5, "Good", "High-temperature furnace parts, kiln liners, annealing boxes"),
    "S31008": AlloyData("S31008", "310S SS", "Austenitic SS", 205, 515, 40, 7900, 200, 14, 1150, "B", 4.0, "Good", "Extreme high-temp, 1050°C continuous"),
    "S31726": AlloyData("S31726", "317LMN SS", "Austenitic SS", 240, 550, 35, 7980, 193, 13, 870, "A", 5.5, "Good", "Pulp & paper, aggressive acid"),
    "N08367": AlloyData("N08367", "AL-6XN (20Cr-24Ni-6.5Mo-N)", "Super Austenitic", 310, 690, 35, 8060, 195, 12, 400, "A+", 12.5, "Good", "Seawater, desalination, FGD, severe chloride pitting resistance"),
    "N08028": AlloyData("N08028", "Sanicro 28", "Super Austenitic", 240, 530, 35, 8000, 195, 11, 500, "A", 8.0, "Good", "Sulfuric/phosphoric acid service"),
    "S32101": AlloyData("S32101", "LDX 2101 Lean Duplex", "Duplex SS", 450, 650, 30, 7800, 200, 17, 250, "B", 3.5, "Good", "Tanks, bridges — cost-effective duplex"),
    "S32707": AlloyData("S32707", "Hyper Duplex 3207 (27Cr-6.5Ni-4.8Mo-0.4N)", "Duplex SS", 690, 930, 25, 7800, 200, 11, 280, "A++", 14.0, "Fair", "Ultra-high PREN for aggressive seawater and acid"),
    "S43000": AlloyData("S43000", "AISI 430 (17Cr standard ferritic)", "Ferritic SS", 207, 450, 22, 7750, 200, 26, 870, "B", 2.5, "Good", "Automotive trim, kitchen equipment, decorative applications"),
    "S44004": AlloyData("S44004", "AISI 440C (highest carbon martensitics)", "Martensitic SS", 620, 758, 14, 7700, 200, 24, 400, "B", 3.2, "Poor", "Bearings, valve seats, nozzles, maximum corrosion+hardness"),
    "S42000": AlloyData("S42000", "AISI 420 (13Cr high-carbon)", "Martensitic SS", 1030, 1275, 8, 7700, 200, 29, 400, "B", 3.0, "Poor", "Cutlery, surgical instruments, dental instruments, springs"),
    "S41500": AlloyData("S41500", "13-4 PH (CA-6NM)", "Martensitic SS", 760, 965, 15, 7800, 200, 24, 600, "C", 3.5, "Fair", "Hydro turbine runners, pump impellers"),
    "S17700": AlloyData("S17700", "17-7 PH (Al-precipitation semi-austenitic)", "PH SS", 1000, 1170, 6, 7800, 203, 14, 370, "A", 10.0, "Fair", "Springs, diaphragms, aircraft parts, strip, formed parts"),
    "S13800": AlloyData("S13800", "13-8 PH (Al-precipitation hardened)", "PH SS", 1030, 1100, 10, 7780, 197, 14, 370, "A", 10.0, "Fair", "Aerospace structural, valves, fittings, high-strength corrosion"),

    # ── Nickel alloys extended ─────────────────────────────────────────────────
    "N04400": AlloyData("N04400", "Monel 400", "Nickel Alloy", 240, 550, 35, 8830, 179, 22, 480, "A", 9.0, "Good", "Seawater, hydrofluoric acid"),
    "N05500": AlloyData("N05500", "Monel K-500", "Nickel Alloy", 690, 1000, 20, 8440, 179, 17, 480, "A", 11.0, "Fair", "Marine shafting, pump impellers"),
    "N06455": AlloyData("N06455", "Hastelloy C-4 (Ni-16Mo-16Cr)", "Nickel Alloy", 345, 760, 60, 8640, 207, 12, 450, "A++", 28.0, "Excellent", "High-temperature stability, better weldability than C-276"),
    "N10001": AlloyData("N10001", "Hastelloy B (Ni-28Mo)", "Nickel Alloy", 345, 760, 50, 9220, 214, 11, 425, "A++", 30.0, "Good", "Hydrochloric acid all concentrations and temperatures"),
    "N07001": AlloyData("N07001", "Waspaloy (Ni-19.5Cr-13.5Co-4.3Mo)", "Nickel Superalloy", 795, 1275, 25, 8190, 211, 12, 980, "A+", 45.0, "Poor", "Jet engine turbine disks, shafts, rings, fasteners"),
    "N07080": AlloyData("N07080", "Nimonic 80A (Ni-20Cr-2Ti-1.4Al)", "Nickel Superalloy", 620, 1000, 20, 8190, 221, 12, 850, "A+", 28.0, "Poor", "Gas turbine blades, bolts, springs, exhaust valves"),
    "N06230": AlloyData("N06230", "Haynes 230 (Ni-Cr-W-Mo)", "Nickel Alloy", 415, 860, 47, 8970, 196, 8, 1100, "A+", 22.0, "Good", "Gas turbine combustors, transition ducts, chemical"),
    "N06002": AlloyData("N06002", "Hastelloy X (Ni-22Cr-18Fe-9Mo)", "Nickel Alloy", 359, 793, 43, 8220, 197, 11, 1200, "A+", 20.0, "Good", "Gas turbine combustors, heat treatment fixtures, petrochemical"),
    "N08031": AlloyData("N08031", "Alloy 31 (Ni-27Cr-31Fe-6.5Mo)", "Nickel Alloy", 325, 680, 40, 8020, 195, 13, 450, "A+", 20.0, "Good", "Sulfuric acid, phosphoric acid, seawater, FGD systems"),
    "N06985": AlloyData("N06985", "Alloy G-3 (Ni-22Cr-19Fe-7Mo)", "Nickel Alloy", 310, 690, 45, 8220, 196, 12, 450, "A+", 18.0, "Good", "Phosphoric acid, HF acid, flue gas desulfurisation"),
    "N08135": AlloyData("N08135", "Alloy 33 (Cronifer)", "Nickel Alloy", 350, 680, 40, 7990, 195, 13, 600, "A", 11.0, "Good", "Mixed acid, flue gas scrubbing"),
    "N10665": AlloyData("N10665", "Hastelloy B-2 (Ni-28Mo)", "Nickel Alloy", 345, 760, 60, 9220, 214, 11, 425, "A++", 32.0, "Good", "HCl acid, hydrogen chloride gas, reducing acids"),
    "N06045": AlloyData("N06045", "Alloy 45TM (Nicrofer 4823)", "Nickel Alloy", 250, 590, 40, 8150, 196, 11, 1100, "A", 15.0, "Good", "High-temp petrochemical furnaces"),

    # ── Titanium alloys ────────────────────────────────────────────────────────
    "R50120": AlloyData("R50120", "CP Ti Grade 1", "Titanium", 170, 240, 24, 4510, 103, 16, 280, "A", 11.0, "Good", "Extreme corrosion, medical, desalination"),
    "R54521": AlloyData("R54521", "Ti-6Al-2Sn-4Zr-2Mo", "Titanium Alloy", 890, 970, 10, 4540, 114, 8, 450, "A", 30.0, "Poor", "High-temp aerospace, compressor blades"),
    "R58640": AlloyData("R58640", "Ti-3Al-8V-6Cr-4Mo-4Zr (Beta-C)", "Beta Titanium", 1170, 1240, 8, 4820, 103, 7, 260, "A+", 20.0, "Fair", "Springs, fasteners, high-strength aerospace structures"),
    "R56323": AlloyData("R56323", "Ti-3Al-8V-6Cr-4Mo-4Zr", "Beta Titanium", 1000, 1100, 10, 4820, 105, 7, 350, "A", 32.0, "Poor", "Deep-well tubing, high-strength marine"),
    "R56210": AlloyData("R56210", "Ti-6Al-2Sn-4Zr-2Mo (Ti-6242)", "Titanium Alloy", 900, 990, 14, 4540, 114, 8, 450, "A+", 18.0, "Fair", "Gas turbine compressor blades, high-temperature aerospace"),

    # ── Aluminium alloys ───────────────────────────────────────────────────────
    "A92014": AlloyData("A92014", "2014-T6 Aluminum", "Aluminum Alloy", 414, 483, 13, 2800, 73, 154, 150, "C", 3.0, "Fair", "Aircraft structures, truck frames, military bridges"),
    "A92219": AlloyData("A92219", "2219-T87 Aluminum", "Aluminum Alloy", 393, 476, 10, 2840, 73, 121, 175, "C", 3.5, "Good", "Cryogenic tanks, rocket fuel tanks, weldable aerospace"),
    "A93003": AlloyData("A93003", "3003-H14 Aluminum", "Aluminum Alloy", 145, 150, 8, 2730, 69, 193, 150, "A", 1.4, "Excellent", "Heat exchangers, cooking utensils, pressure vessels"),
    "A95052": AlloyData("A95052", "AA5052-H32", "Aluminum Alloy", 193, 228, 12, 2680, 70, 138, 200, "B", 1.8, "Excellent", "Marine, pressure vessels, weld structure"),
    "A95086": AlloyData("A95086", "AA5086-H116", "Aluminum Alloy", 207, 276, 10, 2660, 71, 126, 200, "B", 2.0, "Excellent", "Marine hulls, cryogenic, bridges"),
    "A96082": AlloyData("A96082", "6082-T6 Aluminum", "Aluminum Alloy", 260, 310, 10, 2700, 70, 180, 150, "A", 2.4, "Excellent", "Structural, bridges, cranes, trusses (European std)"),
    "A97050": AlloyData("A97050", "AA7050-T7451", "Aluminum Alloy", 462, 517, 11, 2830, 72, 157, 150, "C", 3.2, "Poor", "Thick plate, fuselage, upper wing"),
    "A97068": AlloyData("A97068", "AA7068-T6511", "Aluminum Alloy", 620, 680, 10, 2850, 72, 130, 150, "C", 3.5, "Poor", "Highest-strength Al, aerospace structure"),

    # ── Copper alloys extended ─────────────────────────────────────────────────
    "C10200": AlloyData("C10200", "Copper C102 (OF, oxygen-free)", "Copper Alloy", 69, 220, 45, 8940, 117, 391, 250, "A+", 5.2, "Excellent", "Electrical conductors, bus bars, grounding systems"),
    "C70600": AlloyData("C70600", "Copper-Nickel 90/10 C706", "Copper Alloy", 103, 310, 30, 8900, 150, 45, 350, "A+", 9.5, "Good", "Marine heat exchangers, piping, seawater systems"),
    "C44300": AlloyData("C44300", "Admiralty Brass C443 (71Cu-28Zn-1Sn)", "Copper Alloy", 124, 345, 65, 8530, 100, 109, 200, "A", 5.5, "Good", "Heat exchanger and condenser tubes, seawater service"),
    "C61400": AlloyData("C61400", "Aluminum Bronze (D)", "Copper Alloy", 221, 517, 30, 7780, 117, 59, 350, "A", 5.5, "Good", "Marine fittings, seawater pumps"),
    "C63200": AlloyData("C63200", "Ni-Al Bronze (CA632)", "Copper Alloy", 275, 620, 15, 7640, 124, 42, 400, "A", 7.0, "Good", "Propellers, valves, marine pumps"),
    "C65100": AlloyData("C65100", "Low-Si Bronze", "Copper Alloy", 105, 275, 35, 8750, 110, 58, 200, "B", 4.0, "Good", "Fasteners, bearings, springs"),
    "C68700": AlloyData("C68700", "Aluminum Brass", "Copper Alloy", 131, 414, 35, 8330, 103, 96, 200, "B", 4.5, "Good", "Condenser tubes, heat exchangers"),
    "C95400": AlloyData("C95400", "Al-Bronze C954 (11Al, cast)", "Copper Alloy", 276, 620, 12, 7640, 110, 59, 400, "A+", 8.5, "Poor", "Pump housings, valve bodies, propellers, worm gears (cast)"),
    "C17200": AlloyData("C17200", "Beryllium Copper C172 (peak aged)", "Copper Alloy", 1000, 1380, 3, 8250, 131, 105, 200, "A+", 22.0, "Good", "Aerospace springs, load cells, non-sparking tools, high-strength contacts"),
    "C86300": AlloyData("C86300", "High-Mn Bronze", "Copper Alloy", 330, 724, 20, 8300, 103, 36, 250, "B", 5.5, "Fair", "Gears, worm wheels, marine"),

    # ── Tool steels ────────────────────────────────────────────────────────────
    "T20813": AlloyData("T20813", "H13 (AISI H13)", "Tool Steel", 1380, 1590, 8, 7760, 215, 25, 600, "C", 6.0, "Poor", "Hot work dies, extrusion, forging"),
    "T30402": AlloyData("T30402", "D2 (AISI D2)", "Tool Steel", 1550, 2000, 2, 7700, 210, 20, 400, "C", 7.0, "Poor", "Cold work dies, punches, shear blades"),
    "T11302": AlloyData("T11302", "Hadfield 13Mn (austenitic Mn steel)", "Mn Steel", 345, 965, 65, 7800, 200, 14, 300, "C", 2.5, "Good", "Rail crossings, crusher jaws, mining wear parts, work-hardening"),
    "T41906": AlloyData("T41906", "S7 (AISI S7)", "Tool Steel", 1100, 1500, 8, 7720, 207, 29, 400, "C", 5.0, "Poor", "Shock-resistant tools, punches, chisels"),

    # ── Magnesium alloys ───────────────────────────────────────────────────────
    "M11310": AlloyData("M11310", "AZ31B", "Magnesium Alloy", 200, 260, 15, 1770, 45, 77, 150, "D", 1.5, "Fair", "Aircraft skins, satellite parts, phone cases"),
    "M11916": AlloyData("M11916", "AZ91D", "Magnesium Alloy", 160, 230, 3, 1810, 45, 72, 120, "D", 1.0, "Poor", "Die cast automotive, electronics housings"),
    "M16600": AlloyData("M16600", "ZK60A", "Magnesium Alloy", 265, 320, 11, 1830, 44, 113, 150, "D", 2.5, "Fair", "Forgings, extrusions, aerospace"),

    # ── Other specialty alloys ─────────────────────────────────────────────────
    "R30035": AlloyData("R30035", "MP35N (Co-Ni-Cr-Mo)", "Cobalt Alloy", 1930, 2070, 8, 8430, 228, 12, 500, "A", 40.0, "Poor", "Medical implants, springs, fasteners"),
    "R30188": AlloyData("R30188", "Haynes 188 (L-605)", "Cobalt Alloy", 450, 950, 45, 9130, 232, 10, 1100, "A", 35.0, "Poor", "Gas turbine combustors, nozzles"),
    "N06690": AlloyData("N06690", "Inconel 690", "Nickel Alloy", 290, 655, 30, 8190, 211, 12, 980, "A", 14.0, "Good", "Nuclear steam generators, furnace"),
    "N07750": AlloyData("N07750", "Inconel X-750 (Ni-15.5Cr-7Fe-2.5Ti-0.7Al)", "Nickel Superalloy", 690, 1100, 20, 8280, 214, 12, 870, "A+", 22.0, "Fair", "Springs, bolts, gas turbine parts, nuclear applications"),
    "N09925": AlloyData("N09925", "Alloy 925 (Ni-21Cr-22Fe-3Mo-Ti)", "Nickel Alloy", 725, 1000, 20, 8170, 200, 12, 540, "A+", 22.0, "Good", "Oilfield downhole components, sour gas wells, NACE MR0175"),
    "N07716": AlloyData("N07716", "Inconel 716 (optimised 718)", "Nickel Superalloy", 855, 1120, 21, 8220, 204, 11, 704, "A+", 26.0, "Good", "Oilfield downhole, high-strength sour service components"),
    "N06617": AlloyData("N06617", "Alloy 617 (Ni-22Cr-12Co-9Mo)", "Nickel Alloy", 295, 690, 35, 8360, 211, 14, 1095, "A+", 24.0, "Good", "Gas turbines, petrochemical, highest creep strength Ni"),
    "N07500": AlloyData("N07500", "Udimet 500 (Ni-18Cr-19Co-4Mo-4Ti3Al)", "Nickel Superalloy", 870, 1200, 18, 8030, 213, 14, 980, "A+", 40.0, "Poor", "Turbine blades and disks up to 980 degrees C"),
    "N08800": AlloyData("N08800", "Alloy 800 (Fe-33Ni-21Cr)", "Nickel Alloy", 207, 517, 30, 7940, 196, 12, 815, "B", 8.0, "Good", "Chemical processing, high-temp heat exchangers, furnace parts"),
    "S32906": AlloyData("S32906", "DP3W Super Duplex (29Cr-6.5Ni-2Mo-3.9W)", "Duplex SS", 620, 850, 18, 7810, 200, 12, 280, "A++", 13.0, "Fair", "Extremely aggressive seawater, acid mine drainage"),
    "S32520": AlloyData("S32520", "UR52N+ (Super Duplex)", "Duplex SS", 550, 800, 25, 7800, 200, 14, 300, "A", 8.0, "Fair", "Offshore, seawater, aggressive brines"),
    "N08926": AlloyData("N08926", "1925hMo (20Cr-25Ni-6.5Mo-Cu)", "Super Austenitic", 295, 650, 40, 8000, 195, 12, 400, "A+", 13.5, "Good", "Sulfuric acid, phosphoric acid, seawater, halide environments"),
    "K92571": AlloyData("K92571", "300M", "Ultra-High-Strength Steel", 1650, 1900, 8, 7850, 205, 35, 350, "D", 8.0, "Poor", "Landing gear, high-strength aerospace"),
    "K24728": AlloyData("K24728", "AerMet 100", "Ultra-High-Strength Steel", 1700, 1965, 14, 7870, 193, 22, 350, "D", 12.0, "Poor", "Arrest crack, landing gear, armor"),

    # ══════════════════════════════════════════════════════════════════════════
    # EXPANSION BLOCK — Target 600 alloys
    # ══════════════════════════════════════════════════════════════════════════

    # ── Carbon & pressure-vessel steels ────────────────────────────────────────
    "K01200": AlloyData("K01200", "ASTM A283 Gr.C", "Carbon Steel", 205, 380, 25, 7850, 200, 52, 370, "D", 0.9, "Excellent", "Low-pressure storage tanks, general structures"),
    "K01800": AlloyData("K01800", "ASTM A285 Gr.C", "Carbon Steel", 190, 380, 27, 7850, 200, 52, 370, "D", 0.9, "Excellent", "Low-pressure unfired pressure vessels"),
    "K02400": AlloyData("K02400", "ASTM A299 Gr.A", "Carbon Steel", 275, 515, 19, 7850, 200, 51, 400, "D", 1.1, "Good", "Pressure vessels, boilers"),
    "K12021": AlloyData("K12021", "ASTM A350 LF2 (low-temp flange)", "Carbon Steel", 250, 485, 22, 7850, 200, 51, 370, "D", 2.0, "Good", "Low-temperature flanges and fittings, impact tested -46C"),
    "K02701": AlloyData("K02701", "ASTM A350 LF2 Cl.1", "Carbon Steel", 250, 485, 22, 7850, 200, 50, 340, "D", 1.6, "Good", "Low-temp flanges and fittings to -46C"),
    "K31718": AlloyData("K31718", "ASTM A350 LF3 (3.5%Ni)", "Alloy Steel", 275, 490, 22, 7850, 205, 36, 340, "D", 2.2, "Good", "Cryogenic flanges to -101C"),
    "K12043": AlloyData("K12043", "ASTM A572 Gr.50 HSLA", "HSLA Steel", 345, 450, 21, 7850, 200, 52, 425, "D", 1.1, "Excellent", "Bridges, buildings, transmission towers, general structural"),
    "K02100": AlloyData("K02100", "SA-178 Gr.C (boiler tube)", "Carbon Steel", 240, 415, 30, 7850, 200, 51, 425, "D", 1.0, "Excellent", "Boiler water-wall and superheater tubes"),
    "K01502": AlloyData("K01502", "SA-179 (heat exch tubes)", "Carbon Steel", 165, 325, 35, 7850, 200, 51, 400, "D", 1.0, "Excellent", "Low-temp heat exchanger and condenser tubes"),
    "K01201": AlloyData("K01201", "SA-192 (boiler tubes)", "Carbon Steel", 180, 325, 35, 7850, 200, 52, 425, "D", 1.0, "Excellent", "High-pressure boiler tubes, seamless"),
    "K03501": AlloyData("K03501", "SA-210 Gr.C", "Carbon Steel", 275, 485, 30, 7850, 200, 50, 425, "D", 1.1, "Excellent", "Boiler and superheater tubes"),
    "K11646": AlloyData("K11646", "SA-387 Gr.12 (1Cr-0.5Mo)", "Cr-Mo Steel", 220, 415, 22, 7850, 207, 41, 560, "C", 1.7, "Good", "Elevated temp pressure vessel plate"),
    "K11562": AlloyData("K11562", "ASTM A204 Gr.B (0.5Mo PV plate)", "Carbon Steel", 310, 515, 21, 7850, 200, 40, 475, "D", 1.3, "Good", "Elevated-temperature pressure vessels, 0.5Mo alloy"),
    "K12042": AlloyData("K12042", "SA-508 Gr.3 Cl.2 (Ni-Cr-Mo)", "Alloy Steel", 380, 585, 16, 7850, 200, 42, 350, "D", 3.8, "Good", "Heavy nuclear forgings"),
    "K11630": AlloyData("K11630", "SA-737 Gr.B (HSLA PV)", "HSLA Steel", 310, 485, 22, 7850, 200, 50, 370, "D", 1.5, "Good", "High-strength pressure vessel plate"),
    "K11908": AlloyData("K11908", "SA-737 Gr.C", "HSLA Steel", 380, 515, 22, 7850, 200, 49, 370, "D", 1.7, "Good", "High-strength PV plate, quenched"),
    "K12000": AlloyData("K12000", "ASTM A724 Gr.A", "HT Alloy Steel", 620, 690, 18, 7850, 205, 44, 370, "D", 2.5, "Fair", "Quenched thick pressure vessel plate"),
    "K11997": AlloyData("K11997", "ASTM A724 Gr.C", "HT Alloy Steel", 690, 795, 16, 7850, 205, 43, 370, "D", 2.8, "Fair", "Heavy Q&T PV plate"),
    "K11534": AlloyData("K11534", "ASTM A242 Gr.1 (HSLA)", "Weathering Steel", 315, 480, 21, 7860, 200, 47, 345, "C", 1.5, "Good", "Outdoor structural, bridges"),
    "K11430b": AlloyData("K11430b", "ASTM A572 Gr.60", "HSLA Steel", 415, 520, 18, 7850, 200, 49, 400, "D", 1.2, "Good", "Structural, bridges, construction"),
    "K11523": AlloyData("K11523", "ASTM A656 Gr.80", "HSLA Steel", 552, 620, 15, 7850, 200, 49, 370, "D", 1.6, "Fair", "Truck frames, cranes, structural"),
    "K12371": AlloyData("K12371", "ASTM A992 (W-shapes)", "Carbon Steel", 345, 450, 21, 7850, 200, 50, 370, "D", 1.1, "Excellent", "Wide-flange structural beams"),
    "K02503": AlloyData("K02503", "API 5L X42", "Pipeline Steel", 290, 415, 24, 7850, 206, 51, 400, "D", 1.2, "Excellent", "Low-pressure gas/oil pipelines"),
    "K03011": AlloyData("K03011", "API 5L X46", "Pipeline Steel", 315, 435, 23, 7850, 206, 51, 400, "D", 1.25, "Excellent", "Gas transmission pipelines"),
    "K03020": AlloyData("K03020", "API 5L X56", "Pipeline Steel", 385, 490, 21, 7850, 206, 50, 400, "D", 1.35, "Good", "Medium-pressure pipelines"),
    "K03032": AlloyData("K03032", "API 5L X100", "Pipeline Steel", 690, 760, 12, 7850, 207, 48, 400, "D", 2.5, "Fair", "Ultra-high-pressure gas pipelines"),

    # ── Alloy/engineering steels ───────────────────────────────────────────────
    "G41300": AlloyData("G41300", "AISI 4130 (N+T)", "Alloy Steel", 655, 810, 20, 7850, 205, 42, 425, "D", 2.5, "Good", "Tubing, piping, aircraft fittings, motorsport roll cages"),
    "G41350": AlloyData("G41350", "AISI 4135", "Alloy Steel", 830, 1000, 17, 7850, 205, 40, 425, "D", 2.6, "Good", "Shafts, gears, bolts, connecting rods, heavy-duty machinery"),
    "G41450": AlloyData("G41450", "AISI 4145", "Alloy Steel", 655, 860, 18, 7850, 205, 42, 430, "D", 2.0, "Fair", "Heavy equipment shafts, drill collars"),
    "G41500": AlloyData("G41500", "AISI 4150 (high C Cr-Mo)", "Alloy Steel", 900, 1100, 14, 7850, 205, 38, 425, "D", 2.7, "Fair", "Heavy shafts, dies, high-strength structural parts"),
    "G51200": AlloyData("G51200", "AISI 5120 (case-hardening Cr steel)", "Alloy Steel", 517, 672, 22, 7850, 205, 40, 400, "D", 2.4, "Good", "Carburised gears, cams, small shafts, pins"),
    "G51300": AlloyData("G51300", "AISI 5130", "Alloy Steel", 435, 670, 22, 7850, 205, 46, 400, "D", 1.7, "Good", "Gears, axles, machine parts"),
    "G51400": AlloyData("G51400", "AISI 5140 Cr steel (spring)", "Alloy Steel", 790, 938, 17, 7850, 205, 40, 400, "D", 2.5, "Good", "Springs, leaf springs, small gears, ball studs"),
    "G51500": AlloyData("G51500", "AISI 5150", "Alloy Steel", 550, 830, 18, 7850, 205, 46, 400, "D", 1.9, "Fair", "Heavy springs, torsion bars"),
    "G61500": AlloyData("G61500", "AISI 6150 (Cr-V spring)", "Alloy Steel", 900, 1050, 17, 7850, 205, 42, 425, "D", 2.6, "Good", "Springs, high-fatigue shafts, automotive springs"),
    "G86170": AlloyData("G86170", "AISI 8617 (Ni-Cr-Mo)", "Alloy Steel", 415, 620, 22, 7850, 205, 42, 430, "D", 1.9, "Good", "Case-hardened gears, cams"),
    "G86300": AlloyData("G86300", "AISI 8630 (Ni-Cr-Mo)", "Alloy Steel", 690, 830, 20, 7850, 205, 40, 425, "D", 2.9, "Good", "Oil field equipment, flanges, fittings, structural parts"),
    "G86400": AlloyData("G86400", "AISI 8640 (Ni-Cr-Mo)", "Alloy Steel", 828, 966, 16, 7850, 205, 40, 425, "D", 3.0, "Good", "Shafts, gears, connecting rods, high-stress automotive"),
    "G86450": AlloyData("G86450", "AISI 8645", "Alloy Steel", 690, 930, 16, 7850, 205, 42, 430, "D", 2.2, "Fair", "High-strength shafts, bolts"),
    "G87400": AlloyData("G87400", "AISI 8740 (Ni-Cr-Mo spring)", "Alloy Steel", 828, 966, 16, 7850, 205, 40, 425, "D", 3.1, "Good", "Aircraft bolts, springs, high-strength shafts"),
    "G93100": AlloyData("G93100", "AISI 9310 (Ni-Cr-Mo deep-case)", "Alloy Steel", 690, 862, 18, 7850, 205, 40, 425, "D", 3.8, "Good", "Heavy-duty gears, shafts requiring deep carburising"),
    "G94171": AlloyData("G94171", "94B17 (Mn-Cr-Mo-B carburising)", "Alloy Steel", 586, 724, 22, 7850, 205, 40, 425, "D", 2.6, "Good", "Substitute for 4320/4817, carburised gears and pinions"),
    "K11510": AlloyData("K11510", "AISI 4720 (Ni-Cr-Mo)", "Alloy Steel", 470, 690, 22, 7850, 205, 42, 430, "D", 2.0, "Good", "Case-hardening, heavy gears"),
    "K22950": AlloyData("K22950", "AISI 9840 (Ni-Cr-Mo)", "Alloy Steel", 620, 860, 16, 7850, 205, 41, 430, "D", 2.3, "Fair", "Heavy-duty shafts, couplings"),

    # ── Additional stainless — austenitic ─────────────────────────────────────
    "S20100": AlloyData("S20100", "AISI 201 (Mn-N austenitic SS)", "Austenitic SS", 310, 655, 40, 7880, 197, 16, 870, "B", 2.8, "Good", "Flatware, sinks, Ni-saving sub for 304 in mild service"),
    "S20200": AlloyData("S20200", "AISI 202 (Mn-N austenitic SS)", "Austenitic SS", 310, 620, 40, 7880, 197, 16, 870, "B", 2.7, "Good", "Utensils, containers, automotive trim, mild chemical"),
    "S30100": AlloyData("S30100", "AISI 301 (austenitic, work-hardening)", "Austenitic SS", 207, 517, 40, 7900, 193, 16, 870, "B", 3.2, "Good", "Springs, fasteners, aircraft components, cold-formed parts"),
    "S30200": AlloyData("S30200", "AISI 302 (18Cr-8Ni, std austenitic)", "Austenitic SS", 207, 517, 40, 7900, 193, 16, 870, "B", 3.3, "Good", "Springs, screens, cables, architectural trim"),
    "S30300": AlloyData("S30300", "AISI 303 (free-machining, S added)", "Austenitic SS", 207, 517, 40, 7900, 193, 16, 870, "B", 3.4, "Fair", "Screw machine parts, bolts, nuts, gears, shafts"),
    "S30409": AlloyData("S30409", "304H SS (high carbon)", "Austenitic SS", 205, 515, 40, 7930, 193, 16, 870, "B", 3.2, "Good", "High-temp service, boiler headers"),
    "S30451": AlloyData("S30451", "AISI 304N (N-strengthened)", "Austenitic SS", 276, 586, 35, 7900, 195, 16, 870, "B", 3.6, "Good", "High-pressure vessels, piping, elevated strength 304 sub"),
    "S30500": AlloyData("S30500", "305 SS", "Austenitic SS", 170, 480, 40, 7930, 193, 16, 870, "B", 3.0, "Good", "Deep drawing, spinning, cold forming"),
    "S31600": AlloyData("S31600", "AISI 316 (18Cr-10Ni-2Mo)", "Austenitic SS", 207, 517, 40, 7900, 193, 16, 870, "A", 4.0, "Excellent", "Chemical equipment, pharmaceutical, marine, food processing"),
    "S31609": AlloyData("S31609", "316H SS (high carbon)", "Austenitic SS", 210, 515, 35, 7990, 193, 14, 900, "A", 3.9, "Good", "High-temp service above 600C"),
    "S31635": AlloyData("S31635", "AISI 316Ti (Ti-stabilised Mo SS)", "Austenitic SS", 207, 517, 40, 7900, 193, 16, 900, "A", 4.2, "Good", "Welded chemical equipment, boilers, sensitisation-free 316"),
    "S31651": AlloyData("S31651", "AISI 316N (N-strengthened Mo)", "Austenitic SS", 276, 586, 35, 7900, 193, 16, 870, "A", 4.2, "Good", "High-pressure piping, elevated strength 316 applications"),
    "S31700": AlloyData("S31700", "AISI 317 (18Cr-13Ni-3.5Mo)", "Austenitic SS", 207, 517, 35, 7900, 193, 15, 870, "A+", 5.5, "Good", "Higher Mo for HCl environments, paper mill equipment"),
    "S32109": AlloyData("S32109", "AISI 321H (high-C, high-temp creep)", "Austenitic SS", 207, 517, 35, 7900, 195, 16, 925, "B", 4.2, "Good", "High-temperature creep, furnaces, chemical reactors"),
    "S34709": AlloyData("S34709", "AISI 347H (high-C Nb-stabilised)", "Austenitic SS", 207, 517, 35, 7900, 195, 16, 925, "B", 4.7, "Good", "Steam superheater tubes, chemical reactor vessels, power"),
    "S34800": AlloyData("S34800", "AISI 348 (Nb+Ta, low Co nuclear)", "Austenitic SS", 207, 517, 40, 7900, 193, 16, 900, "B", 5.0, "Good", "Nuclear applications, low cobalt content requirement"),
    "S33000": AlloyData("S33000", "RA 330 (35Ni-19Cr heat-resistant)", "Austenitic SS", 262, 585, 40, 8080, 196, 12, 1150, "B", 7.0, "Good", "High-temperature furnace fixtures, radiant tubes, muffles"),
    "S38100": AlloyData("S38100", "AISI 18-18-2 (18Cr-18Ni-2Si)", "Austenitic SS", 207, 517, 35, 7900, 193, 15, 1050, "B", 5.5, "Good", "High-temperature, nitric acid, oxidising environments"),

    # ── Additional stainless — ferritic ──────────────────────────────────────
    "S40500": AlloyData("S40500", "AISI 405 (11Cr-Al, non-hardenable)", "Ferritic SS", 205, 415, 20, 7800, 200, 27, 700, "B", 2.5, "Good", "Weld backing rings, heat-treat fixtures, non-hardening"),
    "S40900": AlloyData("S40900", "AISI 409 (11Cr, automotive exhaust)", "Ferritic SS", 205, 380, 20, 7800, 200, 25, 800, "B", 2.3, "Excellent", "Automotive exhaust systems, catalytic converters, flue gas"),
    "S41003": AlloyData("S41003", "410S SS (low C)", "Ferritic SS", 205, 415, 22, 7750, 200, 25, 650, "C", 1.9, "Good", "Weld overlay, liner plate, heat exchangers"),
    "S43400": AlloyData("S43400", "AISI 434 (17Cr-1Mo)", "Ferritic SS", 207, 450, 20, 7750, 200, 26, 870, "B", 2.8, "Good", "Automotive trim, higher oxidation than 430"),
    "S43600": AlloyData("S43600", "AISI 436 (17Cr-1Mo-Nb)", "Ferritic SS", 207, 450, 20, 7750, 200, 26, 870, "B", 3.0, "Good", "Automotive exhaust, excellent weldability vs 434"),
    "S43940": AlloyData("S43940", "439 SS (Ti+Al stab)", "Ferritic SS", 205, 415, 22, 7720, 200, 25, 870, "C", 2.1, "Good", "Water heaters, food equipment"),
    "S44100": AlloyData("S44100", "AISI 441 (18Cr-Ti-Nb, stabilised)", "Ferritic SS", 215, 450, 20, 7700, 200, 25, 950, "B", 3.0, "Good", "Automotive exhaust, washing machines, architectural SS"),
    "S44400": AlloyData("S44400", "AISI 444 (18Cr-2Mo, Ti+Nb stab)", "Ferritic SS", 207, 415, 20, 7700, 200, 21, 950, "A", 4.0, "Good", "Water heaters, heat exchangers, low chloride SCC risk"),
    "S44600": AlloyData("S44600", "AISI 446 (25Cr, max oxidation ferritic)", "Ferritic SS", 310, 515, 20, 7800, 200, 20, 1175, "B", 3.5, "Fair", "Furnace parts, kiln furniture, high-temp, sulfur atmospheres"),
    "S43020": AlloyData("S43020", "AISI 430F (free-machining)", "Ferritic SS", 207, 450, 22, 7750, 200, 26, 870, "B", 2.6, "Fair", "Screw machine parts, valve bodies, fittings, bolts"),

    # ── Additional stainless — martensitic ───────────────────────────────────
    "S40300": AlloyData("S40300", "AISI 403 (turbine quality 12Cr)", "Martensitic SS", 620, 795, 20, 7700, 200, 29, 480, "B", 3.0, "Fair", "Steam turbine blades, compressor blades, high-quality"),
    "S41400": AlloyData("S41400", "AISI 414 (13Cr-2Ni)", "Martensitic SS", 793, 1000, 17, 7800, 200, 27, 480, "B", 3.2, "Fair", "Bolts, nuts, shafts, springs in corrosive service"),
    "S41600": AlloyData("S41600", "AISI 416 (free-machining, S added)", "Martensitic SS", 517, 690, 20, 7700, 200, 27, 480, "B", 2.9, "Poor", "Screw machine parts, valves, bolts, pumps, shafts"),
    "S42020": AlloyData("S42020", "AISI 420F (free-machining 420)", "Martensitic SS", 517, 690, 20, 7700, 200, 29, 400, "B", 3.1, "Poor", "High-production screw machine parts, cutlery parts"),
    "S43100": AlloyData("S43100", "AISI 431 (16Cr-2Ni)", "Martensitic SS", 862, 1000, 16, 7750, 200, 20, 480, "B", 3.5, "Fair", "Marine hardware, valves, shafts, propeller shafts"),
    "S44002": AlloyData("S44002", "AISI 440A (cutlery, high hardness)", "Martensitic SS", 620, 725, 20, 7700, 200, 24, 400, "B", 3.0, "Poor", "Cutlery blades, bearings, valve seats, nozzles"),
    "S44003": AlloyData("S44003", "AISI 440B (higher carbon 440)", "Martensitic SS", 620, 740, 18, 7700, 200, 24, 400, "B", 3.1, "Poor", "Cutlery, bearings, valve parts, surgical instruments"),

    # ── Additional duplex SS ──────────────────────────────────────────────────
    "S32003": AlloyData("S32003", "2003 Lean Duplex (21Cr-3.5Ni-1.7Mo)", "Duplex SS", 450, 620, 25, 7800, 200, 18, 260, "A", 4.0, "Good", "Structural, tanks, heat exchangers, cost-optimised"),
    "S31200": AlloyData("S31200", "44LN Duplex", "Duplex SS", 450, 690, 25, 7800, 200, 16, 300, "A", 5.0, "Good", "Piping, heat exchangers, moderate chloride"),
    "S31260": AlloyData("S31260", "DP-3 (25Cr-7Ni-3.5Mo-W-Cu-N)", "Duplex SS", 520, 725, 25, 7800, 200, 12, 280, "A++", 11.0, "Fair", "Offshore, FGD, seawater service; W addition improves PREN"),
    "S32550": AlloyData("S32550", "Ferralium 255 (Super Duplex)", "Duplex SS", 550, 760, 15, 7810, 200, 14, 300, "A", 7.5, "Fair", "Offshore, seawater, aggressive brines"),
    "S39274": AlloyData("S39274", "DP-3W (25Cr-7Ni-3.5Mo-3W)", "Duplex SS", 580, 800, 25, 7800, 200, 12, 280, "A++", 12.0, "Fair", "Extreme offshore corrosion, deep-sea subsea manifolds"),
    "S32760": AlloyData("S32760", "Zeron 100 (25Cr-7Ni-3.5Mo-0.7Cu-0.7W)", "Duplex SS", 550, 750, 25, 7800, 200, 12, 280, "A++", 11.0, "Fair", "Seawater, pumps, offshore, aggressive brine"),

    # ── Super austenitic SS ────────────────────────────────────────────────────
    "S31254b": AlloyData("S31254b", "1925hMo (6Mo-N)", "Super Austenitic", 295, 650, 35, 8020, 196, 12, 450, "A", 9.5, "Good", "Seawater, bleach, flue gas"),
    "N08020b": AlloyData("N08020b", "Carpenter 20Cb-3", "Super Austenitic", 241, 551, 30, 8084, 193, 12, 425, "A", 7.5, "Good", "Sulfuric acid 50-98%, chemical plant"),
    "N08031b": AlloyData("N08031b", "Alloy 31 extra Mo", "Super Austenitic", 310, 650, 40, 8030, 196, 12, 700, "A", 11.0, "Good", "Mixed acids, reducing/oxidising service"),

    # ── Additional titanium alloys ────────────────────────────────────────────
    "R50400": AlloyData("R50400", "Ti Gr.4 (CP-Ti, high O2)", "Titanium", 480, 550, 15, 4510, 106, 17, 315, "A+", 8.0, "Good", "Chemical equipment, marine, maximum corrosion resistance"),
    "R50700": AlloyData("R50700", "CP Ti Grade 4", "Titanium", 480, 550, 15, 4510, 103, 17, 315, "A", 14.0, "Fair", "Surgical implants, marine, valve bodies"),
    "R52400": AlloyData("R52400", "Ti Gr.12 (Ti-0.3Mo-0.8Ni)", "Titanium", 345, 483, 18, 4510, 106, 17, 260, "A++", 14.0, "Good", "Heat exchangers, marine, resistance to crevice corrosion"),
    "R56320": AlloyData("R56320", "Ti-3Al-2.5V (Gr.9)", "Titanium", 520, 620, 20, 4480, 107, 10, 290, "A+", 9.0, "Good", "Hydraulic tubing, bicycle frames, aerospace tubing"),
    "R54620": AlloyData("R54620", "Ti-5Al-2.5Sn (Grade 6)", "Titanium Alloy", 760, 830, 10, 4480, 110, 8, 480, "A", 22.0, "Fair", "Jet engine compressors, cryogenic pressure vessels"),
    "R54810": AlloyData("R54810", "Ti-8Al-1Mo-1V (Ti-8-1-1)", "Titanium Alloy", 900, 990, 15, 4370, 127, 8, 480, "A+", 20.0, "Fair", "Gas turbine compressor blades, elevated temperature"),
    "R56620": AlloyData("R56620", "Ti-6Al-6V-2Sn", "Titanium Alloy", 1000, 1100, 10, 4540, 114, 7, 350, "A", 28.0, "Poor", "Airframe structures, fasteners"),
    "R58010": AlloyData("R58010", "Ti-15Mo (Beta, ASTM Gr.21)", "Beta Titanium", 700, 793, 18, 4950, 100, 9, 315, "A+", 16.0, "Good", "Biomedical implants, springs, fasteners"),
    "R58045": AlloyData("R58045", "Ti-10V-2Fe-3Al (Ti-10-2-3)", "Beta Titanium", 1100, 1170, 8, 4650, 107, 8, 260, "A+", 22.0, "Fair", "Helicopter structural components, forgings"),
    "R56400b": AlloyData("R56400b", "Ti-6Al-4V Grade 5", "Titanium Alloy", 880, 950, 14, 4430, 114, 7, 400, "A", 20.0, "Fair", "Standard aerospace alloy, pressure vessels"),
    "R52250": AlloyData("R52250", "Ti-0.15Pd (Grade 16)", "Titanium", 275, 345, 20, 4510, 103, 18, 315, "A", 17.0, "Good", "Chemical, marine corrosion resistance"),
    "R53400": AlloyData("R53400", "Ti-3Al-8V-6Cr-4Zr-4Mo", "Beta Titanium", 1030, 1100, 10, 4820, 100, 7, 300, "A", 34.0, "Poor", "Deep well oil completion, springs"),

    # ── Additional aluminium alloys ───────────────────────────────────────────
    "A91050": AlloyData("A91050", "1050-H14 Aluminum", "Aluminum Alloy", 85, 105, 12, 2705, 69, 230, 150, "A", 1.5, "Excellent", "Chemical containers, food equipment, nameplates"),
    "A91060": AlloyData("A91060", "AA1060-H18", "Aluminum Alloy", 115, 130, 6, 2705, 69, 234, 150, "A", 1.2, "Excellent", "Electrical conductors, heat sinks"),
    "A91100": AlloyData("A91100", "AA1100-H14 (pure Al)", "Aluminum Alloy", 90, 110, 12, 2710, 69, 218, 150, "A", 1.1, "Excellent", "Sheet, packaging, heat exchangers"),
    "A91350": AlloyData("A91350", "AA1350 (electrical)", "Aluminum Alloy", 55, 85, 20, 2705, 69, 230, 100, "A", 1.3, "Excellent", "Electrical conductors, overhead lines"),
    "A92011": AlloyData("A92011", "2011-T3 Aluminum (Free-machining)", "Aluminum Alloy", 310, 380, 15, 2830, 70, 151, 150, "C", 2.2, "Fair", "Screw machine products, fittings, fasteners"),
    "A92017": AlloyData("A92017", "AA2017-T4", "Aluminum Alloy", 275, 425, 22, 2790, 72, 134, 150, "C", 2.5, "Poor", "Fasteners, rivets, screw machine"),
    "A92117": AlloyData("A92117", "2117-T4 Aluminum (Rivet)", "Aluminum Alloy", 165, 295, 27, 2800, 70, 164, 130, "C", 2.0, "Good", "Aircraft rivets, hardware"),
    "A92124": AlloyData("A92124", "AA2124-T851 (improved 2024)", "Aluminum Alloy", 440, 490, 8, 2780, 73, 121, 175, "C", 3.0, "Poor", "Aerospace plate, improved fracture toughness"),
    "A93004": AlloyData("A93004", "AA3004-H34", "Aluminum Alloy", 215, 240, 9, 2720, 70, 163, 180, "B", 1.5, "Good", "Beverage cans, cookware, general sheet"),
    "A93105": AlloyData("A93105", "AA3105-H14", "Aluminum Alloy", 150, 180, 10, 2720, 70, 163, 180, "B", 1.4, "Excellent", "Residential siding, mobile homes, gutters"),
    "A94043": AlloyData("A94043", "AA4043 (filler wire)", "Aluminum Alloy", 55, 145, 8, 2690, 71, 155, 150, "B", 1.5, "Excellent", "Welding filler for 6xxx series"),
    "A95005": AlloyData("A95005", "5005-H34 Aluminum", "Aluminum Alloy", 165, 186, 8, 2700, 68, 188, 130, "A", 1.5, "Excellent", "Architectural trim, appliances, marine hardware"),
    "A95056": AlloyData("A95056", "5056-H18 Aluminum", "Aluminum Alloy", 345, 431, 10, 2640, 71, 116, 150, "B", 2.2, "Good", "Cable sheathing, rivets for Mg alloys, marine applications"),
    "A95154": AlloyData("A95154", "5154-H34 Aluminum", "Aluminum Alloy", 230, 270, 10, 2660, 70, 125, 150, "A", 2.0, "Excellent", "Welded structures, marine, pressure vessels"),
    "A95251": AlloyData("A95251", "5251-H34 Aluminum", "Aluminum Alloy", 215, 255, 10, 2690, 70, 134, 130, "A", 1.9, "Excellent", "Marine, automotive trim, architectural"),
    "A95356": AlloyData("A95356", "AA5356 (filler wire)", "Aluminum Alloy", 145, 260, 17, 2640, 71, 117, 150, "A", 1.6, "Excellent", "Weld filler for 5xxx and 6xxx, marine"),
    "A95454": AlloyData("A95454", "5454-H32 Aluminum", "Aluminum Alloy", 220, 270, 12, 2690, 70, 134, 205, "A", 2.1, "Excellent", "Tank cars, pressure vessels, elevated temp service"),
    "A95754": AlloyData("A95754", "5754-H22 Aluminum", "Aluminum Alloy", 160, 220, 14, 2660, 69, 130, 150, "A", 1.9, "Excellent", "Automotive body panels, marine decking, weld wire"),
    "A96005": AlloyData("A96005", "6005A-T5 Aluminum", "Aluminum Alloy", 241, 262, 8, 2700, 69, 166, 150, "A", 2.2, "Excellent", "Structural extrusions, bridges, bus frames"),
    "A96063": AlloyData("A96063", "6063-T6 Aluminum", "Aluminum Alloy", 214, 241, 12, 2700, 69, 201, 150, "A", 2.1, "Excellent", "Architectural extrusions, furniture, window frames"),
    "A96101": AlloyData("A96101", "6101-T6 Aluminum (Electrical)", "Aluminum Alloy", 193, 207, 15, 2700, 69, 197, 150, "A", 2.0, "Excellent", "Bus bars, electrical conductors, high conductivity"),
    "A96262": AlloyData("A96262", "6262-T9 Aluminum", "Aluminum Alloy", 400, 427, 8, 2720, 69, 167, 150, "A", 2.5, "Good", "Screw machine parts, hydraulic pistons, fittings"),
    "A97020": AlloyData("A97020", "7020-T651 Aluminum", "Aluminum Alloy", 280, 350, 12, 2780, 70, 130, 150, "B", 3.0, "Good", "Military bridges, lightweight armor, marine structures"),
    "A97049": AlloyData("A97049", "7049-T7352 Aluminum", "Aluminum Alloy", 441, 517, 11, 2840, 72, 163, 150, "C", 5.0, "Fair", "Aerospace structural forgings, SCC-resistant"),
    "A97150": AlloyData("A97150", "7150-T7751 Aluminum", "Aluminum Alloy", 490, 545, 11, 2830, 72, 155, 150, "C", 6.0, "Fair", "Upper wing skin, fuselage, compression-dominant structure"),
    "A97175": AlloyData("A97175", "7175-T7351 Aluminum", "Aluminum Alloy", 448, 503, 11, 2800, 71, 130, 150, "C", 5.5, "Fair", "Aircraft forgings, SCC-resistant applications"),
    "A97475": AlloyData("A97475", "7475-T7351 Aluminum", "Aluminum Alloy", 448, 503, 13, 2810, 71, 130, 150, "C", 5.5, "Fair", "Fuselage panels, fracture-critical parts (high Kic)"),

    # ── Additional copper alloys ──────────────────────────────────────────────
    "C10100": AlloyData("C10100", "Copper C101 (OFE, oxygen-free)", "Copper Alloy", 69, 220, 45, 8940, 117, 395, 250, "A+", 5.5, "Excellent", "Electrical bus bars, waveguides, UHV components, RF"),
    "C12200": AlloyData("C12200", "DHP Copper (C122)", "Copper Alloy", 69, 220, 45, 8940, 120, 340, 200, "A", 5.5, "Excellent", "Plumbing tube, HVAC, refrigeration"),
    "C14500": AlloyData("C14500", "Tellurium Copper C145 (free-machining)", "Copper Alloy", 310, 345, 12, 8940, 117, 339, 250, "A+", 5.5, "Good", "Screw machine parts, bolts, contacts, high-conductivity machined"),
    "C15000": AlloyData("C15000", "Zirconium Copper C150", "Copper Alloy", 415, 450, 16, 8890, 120, 320, 400, "A+", 8.0, "Good", "Resistance welding electrodes, circuit breakers, resistance to softening"),
    "C18200": AlloyData("C18200", "Chromium Copper C182", "Copper Alloy", 370, 414, 20, 8890, 127, 324, 400, "A+", 7.5, "Good", "Welding tips, electrical contacts, projection welding electrodes"),
    "C22000": AlloyData("C22000", "Commercial Bronze 90%", "Copper Alloy", 95, 290, 45, 8800, 115, 189, 200, "A", 4.0, "Good", "Architectural hardware, fasteners, coins"),
    "C23000": AlloyData("C23000", "Red Brass C230 (85Cu-15Zn)", "Copper Alloy", 69, 276, 42, 8750, 115, 159, 200, "A+", 4.8, "Good", "Plumbing goods, condenser tubes, fire extinguishers"),
    "C26000": AlloyData("C26000", "Cartridge Brass C260 (70Cu-30Zn)", "Copper Alloy", 75, 303, 68, 8530, 110, 120, 200, "A", 4.7, "Good", "Cartridge cases, deep-drawn parts, fasteners, radiator components"),
    "C26800": AlloyData("C26800", "Yellow Brass 66%", "Copper Alloy", 100, 315, 60, 8470, 110, 117, 200, "B", 3.3, "Good", "Hardware, lamp fixtures, tube"),
    "C28000": AlloyData("C28000", "Muntz Metal C280 (60Cu-40Zn)", "Copper Alloy", 138, 379, 45, 8390, 100, 123, 200, "A", 4.3, "Good", "Architectural, heat exchanger plates, condenser plates"),
    "C33000": AlloyData("C33000", "Low Leaded Brass", "Copper Alloy", 105, 325, 55, 8500, 110, 120, 200, "C", 3.4, "Fair", "Automatic screw machine, valves"),
    "C35300": AlloyData("C35300", "High Leaded Brass", "Copper Alloy", 105, 340, 45, 8490, 103, 117, 200, "C", 3.3, "Poor", "Free-machining fittings, gears"),
    "C37700": AlloyData("C37700", "Forging Brass (C377)", "Copper Alloy", 140, 380, 30, 8440, 103, 120, 200, "C", 3.6, "Fair", "Forgings, valves, plumbing fittings"),
    "C46400": AlloyData("C46400", "Naval Brass C464 (60Cu-39Zn-1Sn)", "Copper Alloy", 193, 379, 50, 8410, 100, 116, 200, "A", 5.2, "Good", "Marine hardware, propeller shafts, architectural"),
    "C51000": AlloyData("C51000", "Phosphor Bronze 5% C510 (5Sn)", "Copper Alloy", 172, 324, 48, 8860, 110, 69, 200, "A+", 6.5, "Good", "Springs, bellows, diaphragms, bushings, electrical contacts"),
    "C52100": AlloyData("C52100", "Phosphor Bronze 8% C521 (8Sn)", "Copper Alloy", 193, 345, 35, 8800, 110, 62, 200, "A+", 7.0, "Good", "Fasteners, springs, fittings, marine hardware"),
    "C64700": AlloyData("C64700", "Silicon-Nickel Bronze", "Copper Alloy", 345, 655, 10, 8750, 120, 36, 300, "A", 6.5, "Good", "Marine fasteners, pump shafts, valves"),
    "C65500": AlloyData("C65500", "High Silicon Bronze C655 (3Si)", "Copper Alloy", 145, 380, 60, 8530, 115, 36, 250, "A+", 7.0, "Excellent", "Hydraulic pressure lines, tanks, decorative, marine"),
    "C72200": AlloyData("C72200", "Cu-Ni-Cr (C722)", "Copper Alloy", 380, 550, 15, 8900, 155, 29, 350, "A", 7.0, "Good", "Seawater condensers, improved erosion"),
    "C75200": AlloyData("C75200", "Nickel Silver 18% (C752)", "Copper Alloy", 207, 414, 35, 8730, 125, 29, 200, "B", 5.0, "Good", "Optical frames, musical instruments, silverware"),
    "C83600": AlloyData("C83600", "Leaded Red Brass C836 (cast)", "Copper Alloy", 83, 241, 30, 8830, 83, 72, 200, "A+", 5.0, "Fair", "Valves, fittings, plumbing, water works castings"),
    "C90300": AlloyData("C90300", "Tin Bronze 8-4 (cast)", "Copper Alloy", 150, 290, 20, 8770, 83, 75, 230, "A", 5.0, "Good", "Bearings, bushings, pump bodies"),
    "C93200": AlloyData("C93200", "Bearing Bronze C932 (SAE 660, cast)", "Copper Alloy", 138, 255, 20, 8930, 90, 59, 250, "A+", 5.8, "Poor", "General-purpose bearings, bushings, thrust washers"),

    # ── Additional nickel alloys ──────────────────────────────────────────────
    "N07090": AlloyData("N07090", "Nimonic 90 (Ni-20Cr-17Co-2.5Ti-1.5Al)", "Nickel Superalloy", 760, 1240, 18, 8180, 221, 12, 950, "A+", 35.0, "Poor", "Gas turbine disks, blades, structural rings, fasteners"),
    "N07263": AlloyData("N07263", "Nimonic C-263 (Ni-20Cr-20Co-6Mo)", "Nickel Alloy", 580, 900, 26, 8360, 222, 12, 950, "A+", 24.0, "Good", "Gas turbine combustion cans, high-temperature fasteners"),
    "N07041": AlloyData("N07041", "Rene 41 (Ni-19Cr-11Co-10Mo)", "Nickel Superalloy", 1000, 1380, 14, 8250, 220, 13, 980, "A+", 45.0, "Poor", "Jet engine sheets, rings, turbine cases, high-temp fasteners"),
    "N07720": AlloyData("N07720", "Udimet 720 (Ni-Cr-Co-Mo)", "Nickel Superalloy", 1100, 1440, 10, 8070, 218, 13, 980, "A", 35.0, "Poor", "Gas turbine discs, high-temp rotating"),
    "N10003": AlloyData("N10003", "Hastelloy N / INOR-8 (Ni-16Mo-7Cr)", "Nickel Alloy", 345, 745, 50, 9220, 214, 12, 980, "A+", 32.0, "Good", "Molten salt reactors, fluoride salt service, MSR coolant loops"),
    "N10004": AlloyData("N10004", "Hastelloy W (Ni-25Mo-5Cr)", "Nickel Alloy", 380, 820, 50, 9030, 207, 11, 980, "A+", 30.0, "Good", "High-temperature creep, dissimilar metal welds, MSR service"),
    "N08330": AlloyData("N08330", "RA 330 (35Ni-19Cr-Si)", "Nickel Alloy", 205, 515, 35, 7990, 196, 12, 1100, "A", 9.0, "Good", "Carburising, nitriding, heat treat fixtures"),
    "N09901": AlloyData("N09901", "Incoloy 901 (Ni-Fe-Cr-Ti)", "Nickel Superalloy", 790, 1100, 15, 8220, 218, 12, 760, "A", 18.0, "Fair", "Gas turbine discs and shafts"),
    "N07252": AlloyData("N07252", "Waspaloy-variant / M-252 (Ni-20Cr-10Co-10Mo)", "Nickel Superalloy", 795, 1185, 20, 8250, 206, 12, 950, "A+", 42.0, "Poor", "Gas turbine disks, rings, blades, high-strength fasteners"),
    "N06671": AlloyData("N06671", "Inconel 671 (50Cr-Ni)", "Nickel Alloy", 275, 690, 25, 8020, 218, 10, 1150, "A", 20.0, "Fair", "Overlay cladding for sulfidation resist."),
    "N06693": AlloyData("N06693", "Inconel 693 (Ni-Cr-Al)", "Nickel Alloy", 310, 690, 30, 8190, 205, 11, 1150, "A", 22.0, "Good", "Metal dusting resistance, petrochemical"),
    "N06706": AlloyData("N06706", "Inconel 706 (Ni-Fe-Cr-Nb)", "Nickel Superalloy", 860, 1100, 15, 8120, 213, 12, 650, "A", 16.0, "Fair", "Gas turbine discs, casings, lower cost 718"),
    "N06625b": AlloyData("N06625b", "Inconel 625 (anneal)", "Nickel Alloy", 414, 827, 30, 8440, 205, 10, 1000, "A", 14.0, "Good", "Chemical, aerospace, seawater overlay"),
    "N07080b": AlloyData("N07080b", "Nimonic 75 (Ni-Cr)", "Nickel Alloy", 250, 700, 35, 8370, 225, 11, 1000, "A", 14.0, "Good", "Sheet metalwork, thermocouple sheaths"),
    "N07105": AlloyData("N07105", "Nimonic 105 (Ni-15Cr-20Co-5Mo)", "Nickel Superalloy", 940, 1150, 14, 7990, 225, 14, 1000, "A+", 42.0, "Poor", "Turbine blades, disks, combustion chambers up to 1000 C"),
    "N06022b": AlloyData("N06022b", "Hastelloy C-22 HS", "Nickel Alloy", 415, 800, 35, 8690, 211, 10, 1000, "A", 16.0, "Good", "Chemical, pharmaceutical, pulp & paper"),
    "N10276b": AlloyData("N10276b", "Hastelloy C-276 weld", "Nickel Alloy", 310, 690, 40, 8890, 205, 10, 1000, "A", 15.0, "Good", "Most commonly used Ni alloy for severe corrosion"),

    # ── Additional cast irons ─────────────────────────────────────────────────
    "F10005": AlloyData("F10005", "Gray Iron Class 25", "Cast Iron", 0, 172, 0, 7200, 100, 48, 350, "D", 0.6, "Poor", "Engine blocks, compressor housings, pipe"),
    "F10009": AlloyData("F10009", "Gray Iron ASTM A48 Cl.30", "Cast Iron", 210, 214, 0.5, 7200, 100, 47, 250, "C", 0.7, "Poor", "Brake drums, cylinders, gearbox housings, bearing caps"),
    "F10012": AlloyData("F10012", "Gray Iron ASTM A48 Cl.40", "Cast Iron", 276, 276, 0.5, 7250, 120, 45, 250, "C", 0.8, "Poor", "Hydraulic cylinders, heavy machinery, pressure castings"),
    "F10014": AlloyData("F10014", "Gray Iron Class 50", "Cast Iron", 0, 345, 0, 7300, 130, 46, 350, "D", 0.9, "Poor", "High-load bases, diesel cylinder liners"),
    "F32800": AlloyData("F32800", "ADI Grade 1 (Austempered DI)", "Ductile Iron", 550, 900, 10, 7100, 169, 24, 200, "C", 1.4, "Poor", "Gears, cams, crankshafts; superior fatigue vs. steel"),
    "F33800": AlloyData("F33800", "Ductile Iron 80-55-06", "Ductile Iron", 379, 552, 6, 7100, 169, 36, 400, "C", 0.95, "Poor", "Valves, pumps, machinery components"),
    "F34800": AlloyData("F34800", "Ductile Iron 100-70-03", "Ductile Iron", 483, 689, 3, 7100, 169, 33, 400, "C", 1.0, "Poor", "Gears, crankshafts, high-strength castings"),
    "F36200": AlloyData("F36200", "Ductile Iron 120-90-02", "Ductile Iron", 621, 827, 2, 7100, 169, 30, 400, "C", 1.1, "Poor", "High-strength, wear-resistant castings"),
    "F41000": AlloyData("F41000", "Austempered DI Grade 1", "Ductile Iron", 550, 850, 10, 7100, 180, 28, 350, "C", 1.5, "Poor", "Gears, sprockets, ADI high strength"),
    "F41002": AlloyData("F41002", "Austempered DI Grade 3", "Ductile Iron", 760, 1050, 4, 7100, 185, 26, 350, "C", 1.6, "Poor", "Wear parts, high-strength ADI"),
    "F43000": AlloyData("F43000", "Ductile Iron ASTM A536 Gr.60-40-18", "Ductile Iron", 276, 414, 18, 7100, 169, 32, 370, "C", 0.85, "Poor", "Automotive castings, pipe fittings, valves, gears"),
    "F45000": AlloyData("F45000", "Ductile Iron ASTM A536 Gr.80-55-06", "Ductile Iron", 379, 552, 6, 7100, 169, 32, 370, "C", 0.95, "Poor", "Crankshafts, gears, heavy-duty automotive parts"),
    "F46000": AlloyData("F46000", "White Iron (Ni-Hard 1)", "Cast Iron", 0, 600, 0, 7600, 180, 14, 400, "D", 1.3, "Poor", "Slurry pumps, crushing liners, ore handling"),

    # ── Refractory metals ─────────────────────────────────────────────────────
    "R03600": AlloyData("R03600", "Pure Molybdenum (Mo)", "Refractory", 560, 690, 20, 10220, 329, 138, 1700, "C", 25.0, "Poor", "High-temperature furnace parts, crucibles, electrical contacts"),
    "R03630": AlloyData("R03630", "TZM (Mo-0.5Ti-0.1Zr)", "Refractory", 600, 760, 20, 10160, 320, 120, 1600, "C", 30.0, "Poor", "Rocket nozzles, forging dies, high-temp"),
    "R03640": AlloyData("R03640", "MoLa (Mo-La2O3 ODS)", "Refractory", 690, 860, 12, 10200, 325, 100, 1800, "C", 35.0, "Poor", "Lighting, high-temp structural"),
    "R07003": AlloyData("R07003", "Tungsten (pure W)", "Refractory", 1000, 1510, 2, 19300, 411, 163, 2800, "C", 40.0, "Poor", "X-ray targets, electrode tips, high-temp"),
    "R07031": AlloyData("R07031", "W-1%Re (Tungsten-Rhenium)", "Refractory", 1860, 2000, 3, 19400, 408, 145, 2500, "C", 80.0, "Poor", "Thermocouple wire (Type C), rocket nozzles, improved ductility"),
    "R07040": AlloyData("R07040", "W-3Re (W-Rhenium 3%)", "Refractory", 1380, 1720, 8, 19600, 430, 140, 2800, "C", 120.0, "Poor", "Thermocouples, aerospace high-temp"),
    "R05252": AlloyData("R05252", "Ta-2.5W", "Refractory", 345, 480, 20, 16800, 190, 54, 2000, "A", 60.0, "Fair", "Chemical, surgical implants, capacitors"),
    "R04261": AlloyData("R04261", "Nb-1Zr", "Refractory", 138, 205, 25, 8590, 100, 52, 1400, "C", 38.0, "Fair", "Nuclear, liquid metal service, rocket nozzles"),
    "R05400": AlloyData("R05400", "Ta-2.5W (Tantalum-2.5% Tungsten)", "Refractory", 345, 483, 20, 16800, 186, 54, 1500, "A++", 400.0, "Good", "High-strength acid vessel lining, tantalum heat exchangers"),
    "R03700": AlloyData("R03700", "Mo-30W alloy", "Refractory", 620, 800, 12, 13800, 340, 90, 2000, "C", 50.0, "Poor", "Zinc handling, elevated-temp structural"),

    # ── Additional cobalt alloys ──────────────────────────────────────────────
    "R30001": AlloyData("R30001", "Stellite 1 (Co-31Cr-13W)", "Cobalt Alloy", 690, 1000, 1, 8630, 218, 14, 900, "A+", 30.0, "Poor", "Maximum wear resistance, valve seats, hardfacing, dies"),
    "R30012": AlloyData("R30012", "Stellite 12 (Co-29Cr-8W)", "Cobalt Alloy", 690, 1000, 1, 8390, 216, 14, 900, "A+", 28.0, "Poor", "Hardfacing, valve components, wear applications, intermediate"),
    "R30021": AlloyData("R30021", "Stellite 21 (Co-27Cr-5.5Mo)", "Cobalt Alloy", 690, 1000, 2, 8330, 216, 14, 900, "A+", 28.0, "Poor", "Biomedical implants, valve seats, weld overlay hardfacing"),
    "R30025": AlloyData("R30025", "Haynes 25 / L-605 (Co-Cr-W-Ni)", "Cobalt Alloy", 450, 950, 45, 9130, 232, 10, 1100, "A", 34.0, "Poor", "Jet engine combustors, orthopedic implants"),
    "R30031": AlloyData("R30031", "Stellite 31 (Co-25.5Cr-7.5W-10Ni)", "Cobalt Alloy", 690, 1000, 9, 8690, 216, 14, 1000, "A+", 30.0, "Poor", "Gas turbine hot-section blades, high-temperature service"),
    "R31233": AlloyData("R31233", "Haynes 233 (Co-22Cr-22Ni-14W)", "Cobalt Alloy", 550, 1100, 30, 9050, 225, 12, 1050, "A+", 35.0, "Good", "Gas turbine combustion hardware, transition pieces, ultra-high temp"),
    "R30155": AlloyData("R30155", "Multimet N-155 (Co-Fe-Ni-Cr-W-Mo)", "Cobalt Alloy", 345, 815, 42, 8170, 206, 14, 980, "A+", 22.0, "Good", "Jet engine components, afterburner parts, medium temperature"),
    "R30103": AlloyData("R30103", "Co-Cr-Mo (biomedical)", "Cobalt Alloy", 517, 897, 20, 8300, 220, 14, 500, "A", 40.0, "Poor", "Hip/knee implants, dental castings"),

    # ── Additional tool steels ────────────────────────────────────────────────
    "T30100": AlloyData("T30100", "D1 Cold Work Tool Steel", "Tool Steel", 1380, 1720, 2, 7700, 210, 20, 400, "C", 6.5, "Poor", "Cold work, blanking, coining dies"),
    "T30403": AlloyData("T30403", "D3 Cold Work Tool Steel", "Tool Steel", 1450, 1860, 1, 7700, 210, 20, 400, "C", 7.0, "Poor", "Long-run blanking and forming dies"),
    "T30407": AlloyData("T30407", "D7 Cold Work Tool Steel", "Tool Steel", 1550, 2070, 1, 7680, 210, 18, 400, "C", 7.5, "Poor", "Wear plates, extrusion dies"),
    "T11301": AlloyData("T11301", "T1 HSS (18W-4Cr-1V)", "Tool Steel", 1650, 2400, 0, 8670, 232, 21, 560, "D", 6.0, "Poor", "Cutting tools, drills, taps, milling cutters, general HSS"),
    "T11304": AlloyData("T11304", "T4 HSS (Co-bearing 18W-4Cr-1V-5Co)", "Tool Steel", 1725, 2550, 0, 8710, 232, 21, 570, "D", 8.0, "Poor", "Heavy-duty cutting, high-hot-hardness applications"),
    "T11307": AlloyData("T11307", "M7 High Speed Steel", "Tool Steel", 1860, 2070, 2, 8020, 220, 23, 550, "C", 7.5, "Poor", "Drills, taps for difficult materials"),
    "T12001": AlloyData("T12001", "T1 High Speed Steel (W18Cr4V)", "Tool Steel", 1720, 1930, 2, 8670, 220, 20, 600, "C", 9.0, "Poor", "Classic HSS, general cutting tools"),
    "T12004": AlloyData("T12004", "T4 High Speed Steel (Co)", "Tool Steel", 1900, 2100, 1, 8750, 220, 20, 600, "C", 12.0, "Poor", "Hard materials, high-speed cutting with Co"),
    "T20811": AlloyData("T20811", "H11 Hot Work Tool Steel", "Tool Steel", 1380, 1590, 8, 7750, 215, 28, 600, "C", 5.5, "Poor", "Hot extrusion and forging dies"),
    "T20821": AlloyData("T20821", "O6 (graphitic oil-hardening)", "Tool Steel", 1100, 1400, 0, 7750, 207, 45, 200, "D", 2.9, "Poor", "Self-lubricating tools, bushings, low friction applications"),
    "T60601": AlloyData("T60601", "O1 Oil-Hardening Tool Steel", "Tool Steel", 1170, 1380, 5, 7800, 207, 42, 400, "C", 4.5, "Poor", "Broaches, taps, general tool room work"),
    "T60602": AlloyData("T60602", "O2 Oil-Hardening Tool Steel", "Tool Steel", 1030, 1300, 5, 7800, 207, 41, 400, "C", 4.2, "Poor", "Blanking dies, punches, gauges"),
    "T72301": AlloyData("T72301", "A2 Air-Hardening Tool Steel", "Tool Steel", 1380, 1650, 1, 7860, 210, 30, 425, "C", 5.0, "Poor", "Dies, gauges, slitting cutters, punches"),
    "T72306": AlloyData("T72306", "A6 Air-Hardening Tool Steel", "Tool Steel", 1380, 1720, 1, 7860, 210, 28, 425, "C", 5.2, "Poor", "Gauges, punches, plastic mold dies"),

    # ── Additional magnesium alloys ───────────────────────────────────────────
    "M10600": AlloyData("M10600", "AM60B Die Cast Magnesium", "Magnesium Alloy", 130, 220, 8, 1800, 45, 62, 150, "C", 2.8, "Poor", "Automotive instrument panels, steering wheels, die castings"),
    "M11800": AlloyData("M11800", "AZ80A-T5 Magnesium (extrusion)", "Magnesium Alloy", 250, 345, 11, 1810, 45, 70, 150, "C", 3.5, "Fair", "Aircraft structures, military applications, missile bodies"),
    "M12330": AlloyData("M12330", "ZM21 (Mg-Zn-Mn)", "Magnesium Alloy", 190, 255, 11, 1780, 45, 100, 150, "D", 2.0, "Fair", "Extrusions, corrosion-resistant parts"),
    "M16412": AlloyData("M16412", "ZK40A (Mg-Zn-Zr)", "Magnesium Alloy", 250, 290, 7, 1830, 45, 110, 150, "D", 2.5, "Poor", "Extrusions, moderate strength"),
    "M18220": AlloyData("M18220", "WE43 (Mg-Y-Zr-RE)", "Magnesium Alloy", 205, 285, 7, 1840, 44, 51, 250, "C", 5.0, "Fair", "Elevated-temp Mg alloy to 250C, aerospace"),
    "M18430": AlloyData("M18430", "WE54 (Mg-Y-RE)", "Magnesium Alloy", 200, 280, 5, 1850, 44, 59, 250, "C", 5.5, "Fair", "Aerospace structural, elevated temperature"),
    "M19995": AlloyData("M19995", "EZ33A (Mg-RE-Zn-Zr)", "Magnesium Alloy", 110, 160, 3, 1830, 45, 110, 200, "C", 3.5, "Poor", "Sand/die castings, gearbox housings"),
    "M11630": AlloyData("M11630", "AM60B (Mg-Al die cast)", "Magnesium Alloy", 130, 220, 8, 1800, 45, 62, 120, "D", 1.2, "Poor", "Automotive die castings, instrument panels"),

    # ── Specialty — ODS, high-entropy, intermetallics ─────────────────────────
    "K93601": AlloyData("K93601", "MA956 (ODS Fe-Cr-Al-Y2O3)", "ODS Steel", 550, 690, 20, 7250, 200, 12, 1300, "B", 50.0, "Poor", "Ultra-high-temp, gas turbine combustors"),
    "K94610": AlloyData("K94610", "MA957 (Fe-14Cr-1Ti-0.3Mo-Y2O3)", "ODS Steel", 550, 750, 22, 7700, 200, 14, 1000, "A+", 45.0, "Poor", "Nuclear fast reactor cladding, reduced activation material"),
    "K93500": AlloyData("K93500", "D6AC Ultra-High-Strength Steel", "Ultra-High-Strength Steel", 1495, 1620, 11, 7870, 207, 35, 400, "D", 6.0, "Poor", "Aerospace structural, rocket motor cases, aircraft frames"),
    "HEA001": AlloyData("HEA001", "CoCrFeMnNi Cantor Alloy (equiatomic)", "High-Entropy Alloy", 200, 500, 60, 7960, 202, 12, 400, "B", 25.0, "Good", "Cryogenic structures, research, superior low-temp toughness"),
    "HEA002": AlloyData("HEA002", "AlCoCrFeNi (BCC/FCC dual phase)", "High-Entropy Alloy", 800, 1100, 15, 6800, 190, 11, 600, "B", 28.0, "Fair", "High-temperature structural, oxidation-resistant HEA"),
    "HEA003": AlloyData("HEA003", "CrMnFeCoNi (variant Cantor)", "High-Entropy Alloy", 210, 490, 55, 7900, 200, 12, 400, "B", 22.0, "Good", "Low-temperature service, pipeline repair, experimental"),
    "HEA004": AlloyData("HEA004", "TiZrNbHfTa (refractory HEA)", "High-Entropy Alloy", 900, 1200, 15, 9940, 170, 20, 1200, "B", 80.0, "Poor", "Refractory applications, nuclear, extreme temperature research"),
    "INT001": AlloyData("INT001", "TiAl (gamma-TiAl)", "Intermetallic", 350, 500, 2, 3800, 172, 22, 900, "B", 25.0, "Poor", "Low-pressure turbine blades, light weight vs Ni"),
    "INT002": AlloyData("INT002", "Ni3Al (gamma-prime)", "Intermetallic", 700, 1000, 3, 7500, 200, 20, 1000, "B", 20.0, "Poor", "Turbine blade gamma-prime strengthener"),
    "INT003": AlloyData("INT003", "NiAl (B2 intermetallic)", "Intermetallic", 400, 650, 2, 5860, 294, 76, 1200, "B", 30.0, "Poor", "Overlay coatings, potential turbine blade"),
    "INT004": AlloyData("INT004", "MoSi2 (molybdenum disilicide)", "Intermetallic", 0, 500, 0, 6310, 440, 52, 1700, "C", 15.0, "Poor", "Heating elements to 1700C, high-temp coatings"),

    # ── Additional zirconium and nuclear alloys ────────────────────────────────
    "R60704": AlloyData("R60704", "Zirconium Gr.704 (Zr-Sn-Fe-Cr)", "Zirconium Alloy", 240, 413, 16, 6550, 99, 20, 350, "A++", 65.0, "Good", "Chemical equipment, higher strength than Gr.702, acid service"),
    "R60802": AlloyData("R60802", "Zircaloy-2 (Zr-1.5Sn-0.1Fe)", "Zirconium Alloy", 379, 552, 16, 6550, 99, 18, 340, "A++", 80.0, "Fair", "BWR nuclear fuel cladding, core components, low neutron capture"),
    "R60804": AlloyData("R60804", "Zircaloy-4 (Zr-1.5Sn-0.2Fe)", "Zirconium Alloy", 379, 552, 16, 6560, 99, 18, 340, "A++", 82.0, "Fair", "PWR nuclear fuel cladding, best corrosion resistance"),
    "R60901": AlloyData("R60901", "ZIRLO (Zr-1Sn-1Nb-0.1Fe)", "Zirconium Alloy", 415, 580, 16, 6540, 99, 17, 360, "A++", 90.0, "Fair", "Advanced LWR fuel cladding, lower oxidation than Zircaloy-4"),

    # ── Additional precious and specialty metals ────────────────────────────────
    "P00100": AlloyData("P00100", "Platinum (pure Pt)", "Precious Metal", 140, 255, 40, 21450, 168, 72, 1400, "A++", 2000.0, "Good", "Catalysts, thermocouples, crucibles, laboratory ware"),
    "P01000": AlloyData("P01000", "Palladium (pure Pd)", "Precious Metal", 170, 185, 30, 12020, 121, 72, 1300, "A", 5000.0, "Good", "Catalysts, dental, electronics, hydrogen membrane"),
    "P00200": AlloyData("P00200", "Pt-10Rh (thermocouple)", "Precious Metal", 200, 380, 25, 20000, 190, 40, 1700, "A", 10000.0, "Poor", "Type S/R thermocouples, lab crucibles"),
    "P01200": AlloyData("P01200", "Iridium (pure Ir)", "Precious Metal", 1100, 1270, 5, 22560, 528, 147, 2000, "A", 15000.0, "Poor", "Extreme corrosion, satellite thrusters, spark plugs"),

    # ── Lead and low-melting alloys ────────────────────────────────────────────
    "L50000": AlloyData("L50000", "Pure Lead", "Low-Melting Alloy", 11, 14, 50, 11340, 16, 35, 80, "A", 0.8, "Good", "Radiation shielding, batteries, cable sheathing"),
    "L50001": AlloyData("L50001", "Pb (pure lead)", "Low-Melting Alloy", 12, 16, 40, 11340, 14, 35, 150, "A+", 1.5, "Good", "Radiation shielding, battery plates, acoustic damping"),
    "L13910": AlloyData("L13910", "Tin-Lead solder 60/40", "Low-Melting Alloy", 27, 50, 35, 8500, 30, 50, 130, "C", 1.5, "Excellent", "Electronic solder, general soldering"),
    "L13601": AlloyData("L13601", "SAC305 (Pb-free solder)", "Low-Melting Alloy", 35, 55, 25, 7370, 45, 57, 150, "B", 2.0, "Good", "RoHS Pb-free electronics soldering"),
    "L13602": AlloyData("L13602", "Babbitt (Sn-Sb-Cu)", "Low-Melting Alloy", 55, 75, 8, 7390, 53, 55, 100, "B", 3.0, "Fair", "Journal bearings, crankshaft bearings"),

    # ── Polymers and composites ────────────────────────────────────────────────
    "NYLON66": AlloyData("NYLON66", "Nylon 66 (PA66)", "Polymer", 83, 83, 60, 1140, 3, 0.25, 120, "B", 0.5, "Poor", "Gears, bearings, bushings, general engineering"),
    "PVDF001": AlloyData("PVDF001", "PVDF (Kynar)", "Polymer", 34, 52, 100, 1780, 2, 0.19, 150, "A", 3.0, "Poor", "Chemical piping, aggressive acids, pharma"),
    "PPS001": AlloyData("PPS001", "PPS (Polyphenylene Sulfide)", "Polymer", 90, 90, 2, 1340, 4, 0.30, 220, "A", 2.5, "Poor", "Chemical pumps, high-temp structural polymer"),
    "PEEK001": AlloyData("PEEK001", "PEEK (unfilled)", "Polymer", 91, 100, 30, 1320, 4, 0.25, 250, "A", 8.0, "Poor", "High-perf bearings, chemical seals, aerospace"),
    "CFRP001": AlloyData("CFRP001", "CFRP (UD 60% Vf, 0 deg)", "Composite", 1200, 1500, 1, 1600, 170, 5, 150, "B", 25.0, "Poor", "Aerospace primary structure, motorsport"),
    "CFRP002": AlloyData("CFRP002", "CFRP quasi-isotropic", "Composite", 400, 550, 1, 1600, 70, 4, 150, "B", 20.0, "Poor", "Aircraft fuselage panels, pressure vessels"),
    "GFRP001": AlloyData("GFRP001", "GFRP (E-glass/epoxy)", "Composite", 200, 300, 2, 1900, 25, 0.3, 120, "B", 3.5, "Poor", "Tanks, piping, wind turbine blades"),
    "GFRP002": AlloyData("GFRP002", "GFRP (S-glass/epoxy)", "Composite", 250, 380, 2, 1990, 35, 0.3, 120, "B", 5.0, "Poor", "Marine, pressure vessels, ballistics"),

    # ── Additional ceramics ────────────────────────────────────────────────────
    "SiN001": AlloyData("SiN001", "Si3N4 (silicon nitride)", "Ceramic", 0, 800, 0, 3200, 310, 30, 1400, "A", 15.0, "Poor", "Bearings, cutting inserts, turbine rotors"),
    "ZrO2001": AlloyData("ZrO2001", "ZrO2 (YSZ — TBC)", "Ceramic", 0, 200, 0, 6050, 200, 2, 2700, "A", 20.0, "Poor", "Thermal barrier coatings, oxygen sensors"),
    "ZrO2002": AlloyData("ZrO2002", "3Y-TZP Zirconia", "Ceramic", 0, 900, 0, 6000, 210, 3, 1000, "A", 18.0, "Poor", "Dental crowns, bearings, pump seals"),
    "B4C001": AlloyData("B4C001", "Boron Carbide (B4C)", "Ceramic", 0, 350, 0, 2520, 450, 30, 1400, "A", 30.0, "Poor", "Armor, abrasives, neutron absorber"),
    "TiN001": AlloyData("TiN001", "TiN coating", "Ceramic", 0, 600, 0, 5400, 250, 29, 600, "A", 10.0, "Poor", "Cutting tool coatings, decorative gold"),
    "TiC001": AlloyData("TiC001", "TiC (titanium carbide)", "Ceramic", 0, 700, 0, 4940, 440, 22, 900, "A", 12.0, "Poor", "Cutting inserts, wear coatings, cermets"),

    # ── Specialty / niche alloys ───────────────────────────────────────────────
    "N06082": AlloyData("N06082", "ENiCrFe-3 (Inconel 82 filler)", "Nickel Alloy", 350, 620, 30, 8440, 205, 11, 900, "A", 16.0, "Good", "Welding filler for Ni alloys and dissimilar"),
    "N10362": AlloyData("N10362", "Hastelloy C-2000 (Ni-Cr-Mo-Cu)", "Nickel Alloy", 355, 793, 40, 8500, 208, 11, 1000, "A", 17.0, "Good", "Universal corrosion resistance, aggressive acids"),
    "N06058": AlloyData("N06058", "Alloy 58 (59 variant)", "Nickel Alloy", 350, 700, 40, 8600, 205, 11, 1000, "A", 15.0, "Good", "Aggressive chloride and reducing acid service"),
    "R30556": AlloyData("R30556", "Haynes 556 (Fe-Ni-Co-Cr)", "Cobalt Alloy", 310, 760, 45, 8230, 209, 11, 1080, "A", 22.0, "Good", "High-temp, combined environments, transition"),
    "K92890": AlloyData("K92890", "Eglin Steel (ES-1)", "Ultra-High-Strength Steel", 1550, 1720, 12, 7850, 200, 30, 300, "D", 10.0, "Poor", "Penetrating munitions, ultra-high-strength"),
    "K11576": AlloyData("K11576", "HSLA-80 (ASTM A710 Gr.A)", "HSLA Steel", 552, 620, 18, 7850, 200, 48, 370, "C", 2.0, "Good", "Low-temp HSLA, offshore, naval structures"),
    "K11625": AlloyData("K11625", "HSLA-100 (ASTM A710 Gr.B)", "HSLA Steel", 690, 760, 16, 7850, 200, 47, 370, "C", 2.5, "Good", "High-strength naval and offshore structures"),
    "S24000": AlloyData("S24000", "Nitronic 60 (Fe-Cr-Ni-Si-Mn)", "Austenitic SS", 415, 690, 40, 7760, 193, 14, 870, "A", 4.5, "Good", "Galling-resistant valves, shafts, fasteners"),
    "S20910": AlloyData("S20910", "Nitronic 50 (22-13-5)", "Austenitic SS", 380, 690, 35, 7840, 197, 14, 870, "A", 4.0, "Good", "Pump shafts, marine, high-strength SS"),
    "S21800": AlloyData("S21800", "Nitronic 40 (21-6-9)", "Austenitic SS", 380, 690, 35, 7840, 193, 14, 870, "A", 3.5, "Good", "Cryogenic, valves, high-N austenitic"),
    "N08367b": AlloyData("N08367b", "AL-6XN (bar/plate)", "Super Austenitic", 345, 750, 30, 7990, 196, 12, 450, "A", 9.5, "Good", "Heat exchangers, desalination, seawater"),
    "S31266": AlloyData("S31266", "B66 (Cr-Ni-Mo-W-N)", "Super Austenitic", 420, 750, 40, 8000, 195, 12, 400, "A", 11.0, "Good", "Aggressive acid, flue gas desulfurisation"),

    # ══════════════════════════════════════════════════════════════════════════
    # ALLOY EXPANSION BLOCK — Target 600-800 alloys
    # ══════════════════════════════════════════════════════════════════════════

    # ── Titanium alloys (expanding from 15 to 30+) ────────────────────────────
    "R56740": AlloyData("R56740", "Ti-6Al-6V-2Sn (Ti-662)", "Titanium Alloy", 1000, 1100, 14, 4540, 112, 8, 315, "A+", 15.0, "Fair", "Aerospace fasteners, bolts, high-strength castings"),
    "R52252": AlloyData("R52252", "Ti Gr.7 (Ti-0.15Pd)", "Titanium", 275, 345, 20, 4510, 105, 17, 260, "A++", 30.0, "Good", "Chemical processing, HCl and H2SO4 resistance"),
    "R56401": AlloyData("R56401", "Ti-6Al-4V ELI (Gr.23)", "Titanium Alloy", 795, 860, 15, 4430, 114, 7, 315, "A+", 14.0, "Fair", "Medical implants, fracture fixation, surgical instruments"),

    # ── Aluminium alloys (expanding to aerospace, automotive, marine grades) ──
    "A94032": AlloyData("A94032", "4032-T6 Aluminum (Si-alloy piston)", "Aluminum Alloy", 315, 380, 9, 2685, 79, 147, 200, "B", 2.8, "Good", "Pistons, low-thermal-expansion components"),
    "A98090": AlloyData("A98090", "8090 Al-Li Alloy (T8511)", "Aluminum Alloy", 330, 445, 7, 2540, 80, 95, 130, "C", 12.0, "Good", "Aerospace primary structure, density reduction focus"),
    "A92195": AlloyData("A92195", "2195-T8 Al-Cu-Li (C188)", "Aluminum Alloy", 490, 540, 11, 2710, 79, 155, 150, "C", 15.0, "Good", "Space launch cryogenic tanks, SLS main structure"),

    # ── Nickel alloys (expanding gap areas) ──────────────────────────────────
    "N06025": AlloyData("N06025", "Alloy 602 CA (Ni-25Cr-Al)", "Nickel Alloy", 310, 690, 30, 8130, 201, 11, 1200, "A+", 18.0, "Good", "High-temperature oxidation, ethylene pyrolysis, carburising"),
    "N06333": AlloyData("N06333", "Alloy 333 (Ni-Cr-Co-Mo)", "Nickel Alloy", 345, 690, 40, 8210, 207, 10, 1065, "A+", 20.0, "Good", "High-temperature corrosion, sulfidation environments"),
    "N06603": AlloyData("N06603", "Alloy 603 GT (Ni-25Cr-2Al)", "Nickel Alloy", 350, 750, 35, 8060, 205, 11, 1200, "A+", 20.0, "Good", "Gas turbine wear parts, high temperature components"),
    "N06630": AlloyData("N06630", "Alloy 630 / HC-22 mod", "Nickel Alloy", 380, 760, 35, 8220, 205, 12, 1000, "A+", 21.0, "Good", "Chemical processing, transition applications"),
    "N06686": AlloyData("N06686", "Alloy 686 (Ni-21Cr-16Mo-4W)", "Nickel Alloy", 379, 834, 45, 8730, 198, 11, 500, "A++", 38.0, "Good", "Extreme corrosion: HCl, H2SO4, HF, flue gas scrubbers"),
    "N10629": AlloyData("N10629", "Hastelloy B-3 (Ni-28.5Mo-1.5Cr)", "Nickel Alloy", 396, 795, 50, 9220, 206, 11, 425, "A++", 34.0, "Good", "Improved B-2; HCl, hydrobromic acid, thermal stability"),
    "N06200": AlloyData("N06200", "Hastelloy C-2000 (Ni-23Cr-16Mo-1.6Cu)", "Nickel Alloy", 390, 794, 67, 8490, 206, 12, 450, "A++", 35.0, "Good", "Hydrochloric + sulfuric mixed acids, pharmaceutical, HF"),
    "N08811": AlloyData("N08811", "Alloy 800HT (optimised Al+Ti)", "Nickel Alloy", 170, 450, 30, 7940, 196, 12, 950, "B", 10.0, "Good", "Highest creep strength 800-series, petrochemical furnaces"),

    # ── Nickel superalloys (adding key disk and blade alloys) ─────────────────

    # ── Cast irons (expanding significantly) ──────────────────────────────────
    "F10007": AlloyData("F10007", "Gray Iron ASTM A48 Cl.20", "Cast Iron", 140, 138, 0.5, 7100, 66, 51, 250, "C", 0.6, "Poor", "Machinery bases, engine blocks, low-stress castings"),
    "F44100": AlloyData("F44100", "Ductile Iron ASTM A536 Gr.65-45-12", "Ductile Iron", 310, 448, 12, 7100, 169, 32, 370, "C", 0.90, "Poor", "Pump bodies, compressor housings, brackets"),
    "F47000": AlloyData("F47000", "Ductile Iron ASTM A536 Gr.100-70-03", "Ductile Iron", 483, 690, 3, 7100, 169, 32, 370, "C", 1.0, "Poor", "High-stress gears, shafts, industrial equipment"),
    "F32900": AlloyData("F32900", "ADI Grade 3 (Austempered DI)", "Ductile Iron", 830, 1100, 7, 7100, 172, 24, 200, "C", 1.6, "Poor", "High-wear gear teeth, railroad components, mining"),
    "F43002": AlloyData("F43002", "Compacted Graphite Iron (CGI)", "Cast Iron", 290, 380, 1, 7100, 145, 38, 300, "C", 1.0, "Poor", "Diesel engine blocks, cylinder heads, brake discs"),
    "F20000": AlloyData("F20000", "White Cast Iron (as-cast)", "Cast Iron", 0, 275, 0, 7700, 175, 35, 300, "C", 0.7, "Poor", "Abrasion-resistant liners, ball mills, crusher liners"),
    "F20001": AlloyData("F20001", "Ni-Hard 1 (Ni-Cr white iron)", "Cast Iron", 0, 450, 0, 7600, 190, 32, 400, "C", 1.1, "Poor", "Slurry pumps, coal grinding, mineral processing"),
    "F20002": AlloyData("F20002", "Ni-Hard 4 (Ni-Cr-Si white iron)", "Cast Iron", 0, 550, 0, 7600, 190, 32, 400, "C", 1.2, "Poor", "High-Cr white iron applications, improved impact resistance"),
    "F10015": AlloyData("F10015", "Silicon Gray Iron (4% Si)", "Cast Iron", 190, 200, 0.3, 6900, 120, 35, 550, "B", 1.2, "Poor", "High-temperature applications up to 900 C, heat-resistant"),
    "F43010": AlloyData("F43010", "SiMo Ductile Iron (4Si-1Mo)", "Ductile Iron", 380, 550, 6, 7050, 165, 40, 900, "B", 1.5, "Poor", "Exhaust manifolds, turbocharger housings, high-temp automotive"),

    # ── HSLA and structural steels ────────────────────────────────────────────
    "K12249": AlloyData("K12249", "ASTM A572 Gr.65 HSLA", "HSLA Steel", 448, 552, 17, 7850, 200, 52, 425, "D", 1.3, "Good", "High-strength structural applications, crane booms"),
    "K11804": AlloyData("K11804", "ASTM A588 Gr.A (Corten-A)", "Weathering Steel", 345, 483, 21, 7850, 200, 48, 425, "C", 1.4, "Good", "Bridges, buildings (bare weathered), railcars, retaining walls"),
    "K12771": AlloyData("K12771", "ASTM A633 Gr.E (normalized HSLA)", "HSLA Steel", 415, 550, 18, 7850, 200, 52, 425, "D", 1.5, "Excellent", "Large structural sections, heavy pressure vessels"),
    "K02800": AlloyData("K02800", "ASTM A283 Gr.D (low-P structural)", "Carbon Steel", 230, 400, 23, 7850, 200, 52, 370, "D", 0.9, "Excellent", "Low-pressure tanks, storage vessels, light structures"),
    "K03101": AlloyData("K03101", "ASTM A285 Gr.C (boiler plate)", "Carbon Steel", 205, 380, 27, 7850, 200, 52, 370, "D", 0.95, "Excellent", "Unfired pressure vessels, boilers, storage tanks"),
    "K01700": AlloyData("K01700", "ASTM A36 (hot-rolled)", "Carbon Steel", 250, 400, 23, 7850, 200, 51, 400, "D", 1.0, "Excellent", "General structural, machinery bases, rolled shapes"),
    "K02401": AlloyData("K02401", "ASTM A516 Gr.60 (lower strength PV)", "Carbon Steel", 220, 415, 25, 7850, 200, 51, 425, "D", 1.0, "Excellent", "Low-temperature pressure vessels, boilers, heat exchangers"),
    "K02300": AlloyData("K02300", "ASTM A516 Gr.55 (softest PV plate)", "Carbon Steel", 200, 380, 27, 7850, 200, 51, 425, "D", 0.9, "Excellent", "Lowest-strength pressure vessel plate, excellent toughness"),
    "K12447": AlloyData("K12447", "ASTM A537 Cl.2 (low-temp PV plate)", "HSLA Steel", 415, 550, 18, 7850, 200, 52, 400, "D", 1.4, "Excellent", "Low-temperature vessels, LNG storage, Arctic service"),
    "K10900": AlloyData("K10900", "ASTM A573 Gr.70 (improved impact)", "Carbon Steel", 290, 485, 21, 7850, 200, 52, 425, "D", 1.05, "Excellent", "Tank shells requiring better notch toughness than A36"),
    "K11732": AlloyData("K11732", "A709 Gr.50W (bridge weathering)", "HSLA Steel", 345, 483, 21, 7850, 200, 48, 425, "C", 1.4, "Good", "Highway bridges, pedestrian bridges, weathered uncoated"),
    "K11600": AlloyData("K11600", "A992 (W-shapes, seismic)", "HSLA Steel", 345, 450, 21, 7850, 200, 52, 400, "D", 1.2, "Excellent", "Wide-flange structural sections, seismic moment frames"),

    # ── Alloy steels (expanding to key grades) ───────────────────────────────
    "G43200": AlloyData("G43200", "AISI 4320 (Ni-Cr-Mo, case-harden)", "Alloy Steel", 620, 793, 21, 7850, 205, 40, 425, "D", 3.0, "Good", "Carburised gears, shafts, heavy-duty case-hardened parts"),
    "G52986": AlloyData("G52986", "AISI 52100 (high-carbon Cr bearing)", "Alloy Steel", 1650, 1930, 10, 7810, 210, 46, 175, "D", 2.8, "Poor", "Bearing races, balls, rollers, high-hardness tooling"),
    "G86200": AlloyData("G86200", "AISI 8620 (Ni-Cr-Mo, case-harden)", "Alloy Steel", 540, 690, 22, 7850, 205, 40, 425, "D", 2.8, "Good", "Gears, camshafts, heavy-duty carburised components"),
    "G48200": AlloyData("G48200", "AISI 4820 (Ni-Mo case-harden)", "Alloy Steel", 621, 793, 20, 7850, 205, 40, 425, "D", 3.2, "Good", "Large gears, ring gears, differential gears"),
    "G50986": AlloyData("G50986", "51B60 (Cr-B spring steel)", "Alloy Steel", 1103, 1262, 12, 7850, 205, 40, 400, "D", 2.7, "Fair", "Springs, torsion bars, stabiliser bars"),

    # ── Stainless steels (expanding to 50+ grades) ───────────────────────────
    "S30403": AlloyData("S30403", "AISI 304L (low-carbon weld grade)", "Austenitic SS", 170, 485, 40, 7900, 195, 16, 870, "B", 3.5, "Excellent", "Welded structures, tanks, piping, no PWHT required"),
    "S31000": AlloyData("S31000", "AISI 310 (25Cr-20Ni, max oxidation)", "Austenitic SS", 207, 517, 40, 7900, 200, 14, 1150, "B", 5.0, "Good", "Heat treatment fixtures, kiln furniture, incinerators"),

    # ── Ferritic stainless (expanding) ───────────────────────────────────────
    "S41008": AlloyData("S41008", "AISI 410S (low-C, non-hardenable)", "Ferritic SS", 205, 380, 22, 7800, 200, 25, 700, "B", 2.6, "Good", "Backing rings, heat-resistant, weldable ferritic"),
    "S43900": AlloyData("S43900", "AISI 439 (18Cr-Ti, improved weld)", "Ferritic SS", 207, 415, 22, 7700, 200, 26, 900, "B", 2.8, "Excellent", "Exhaust systems, weld-prone applications, food equipment"),

    # ── Martensitic stainless (expanding) ────────────────────────────────────

    # ── Duplex stainless (expanding) ─────────────────────────────────────────
    "S31803": AlloyData("S31803", "2205 Duplex SS (22Cr-5Ni-3Mo)", "Duplex SS", 448, 655, 25, 7800, 200, 17, 300, "A+", 6.5, "Good", "Seawater, sour gas, chloride-containing chemical service"),

    # ── PH stainless steels ───────────────────────────────────────────────────
    "S15700": AlloyData("S15700", "PH15-7Mo (Al-precipitation, Mo)", "PH SS", 1000, 1170, 6, 7800, 203, 14, 370, "A", 10.5, "Fair", "Springs, diaphragms, aircraft structures, high fatigue"),
    "S45000": AlloyData("S45000", "Custom 450 (15Cr-6Ni-Cu-Mo)", "PH SS", 830, 960, 12, 7800, 197, 14, 370, "A", 10.0, "Fair", "Oil and gas, pumps, valves, shafts, mid-strength PH"),
    "S45500": AlloyData("S45500", "Custom 455 (12Cr-8Ni-Cu-Ti)", "PH SS", 1380, 1520, 8, 7800, 197, 14, 370, "A", 14.0, "Poor", "Highest strength PH SS: aerospace fasteners, springs"),

    # ── Copper alloys (expanding) ─────────────────────────────────────────────
    "C10800": AlloyData("C10800", "Copper C108 (low Ag)", "Copper Alloy", 69, 220, 45, 8940, 117, 388, 260, "A+", 5.3, "Excellent", "Electrical conductors, enhanced annealing resistance"),
    "C11000": AlloyData("C11000", "ETP Copper C110 (electrolytic tough pitch)", "Copper Alloy", 69, 220, 45, 8940, 117, 388, 250, "A+", 4.5, "Excellent", "Electrical wire, bus bars, heat exchangers, roofing"),
    "C17000": AlloyData("C17000", "Beryllium Copper C170 (Alloy 165)", "Copper Alloy", 690, 1000, 10, 8250, 131, 105, 260, "A+", 20.0, "Good", "Springs, diaphragms, bushings, non-sparking tools, electronics"),
    "C17510": AlloyData("C17510", "Beryllium Copper C175 (Ni-Be)", "Copper Alloy", 620, 793, 20, 8720, 130, 200, 370, "A+", 18.0, "Good", "Resistance welding electrodes, spot welding, high conductivity"),
    "C19400": AlloyData("C19400", "High Copper C194 (Fe-P alloy)", "Copper Alloy", 310, 400, 12, 8800, 120, 260, 250, "A+", 5.5, "Good", "Leadframes, connectors, electronic stampings"),
    "C21000": AlloyData("C21000", "Gilding Metal C210 (95Cu-5Zn)", "Copper Alloy", 69, 234, 45, 8860, 115, 234, 200, "A+", 4.5, "Good", "Coins, medals, jewelry, architectural sheet, plumbing fittings"),
    "C24000": AlloyData("C24000", "Low Brass C240 (80Cu-20Zn)", "Copper Alloy", 97, 310, 40, 8670, 115, 134, 200, "A+", 4.6, "Good", "Flexible hose, bellows, musical instruments, tokens"),
    "C27000": AlloyData("C27000", "Yellow Brass C270 (65Cu-35Zn)", "Copper Alloy", 103, 338, 55, 8470, 105, 116, 200, "A", 4.6, "Good", "Electrical sockets, hardware, fasteners, ornamental"),
    "C61300": AlloyData("C61300", "Aluminum Bronze C613 (7Al-3Fe)", "Copper Alloy", 275, 600, 30, 7900, 118, 59, 350, "A+", 7.5, "Good", "Marine propellers, pump impellers, valve seats, bearings"),
    "C63000": AlloyData("C63000", "Aluminum Bronze C630 (10Al-5Ni-3Fe)", "Copper Alloy", 483, 690, 20, 7590, 114, 42, 400, "A+", 9.0, "Good", "Marine propellers, heavy bearings, wear-resistant valve seats"),
    "C64200": AlloyData("C64200", "Al-Si Bronze C642 (7Al-2Si)", "Copper Alloy", 310, 655, 22, 8250, 110, 56, 350, "A+", 8.5, "Good", "Valve guides, bushings, bearings, marine hardware, cavitation resistance"),
    "C90700": AlloyData("C90700", "Tin Bronze C907 (89Cu-11Sn)", "Copper Alloy", 152, 310, 20, 8770, 103, 47, 250, "A+", 7.0, "Poor", "Bearings, bushings, piston rings, pump impellers"),

    # ── Magnesium alloys (expanding) ─────────────────────────────────────────
    "M11311": AlloyData("M11311", "AZ31B-H24 Magnesium (wrought)", "Magnesium Alloy", 220, 290, 15, 1770, 45, 96, 150, "C", 3.0, "Good", "Aircraft fuselages, sheet metal parts, sporting goods"),
    "M11610": AlloyData("M11610", "AZ61A-F Magnesium (extrusion)", "Magnesium Alloy", 200, 295, 16, 1800, 45, 75, 150, "C", 3.2, "Good", "Bicycle frames, aircraft extrusions, structural profiles"),
    "M16410": AlloyData("M16410", "ZM21-F Magnesium (Zn-Mn)", "Magnesium Alloy", 190, 255, 11, 1780, 45, 113, 150, "C", 3.3, "Good", "Extrusions, architectural applications, good weldability"),
    "M16500": AlloyData("M16500", "ZK40A-T5 Magnesium (Zn-Zr)", "Magnesium Alloy", 255, 275, 4, 1830, 45, 113, 150, "C", 5.0, "Fair", "Structural extrusions, aircraft parts, low creep tendency"),
    "M18431": AlloyData("M18431", "WE43-T6 Magnesium (Y-RE-Zr)", "Magnesium Alloy", 200, 280, 7, 1840, 44, 72, 250, "B", 7.0, "Fair", "Aerospace structural castings, elevated temperature service"),
    "M18432": AlloyData("M18432", "WE54-T6 Magnesium (Y-RE-Zr)", "Magnesium Alloy", 200, 285, 4, 1840, 44, 72, 280, "B", 8.0, "Poor", "High-temperature cast components, helicopter gearboxes"),
    "M13320": AlloyData("M13320", "EZ33A-T5 (RE-Zn-Zr, creep resist)", "Magnesium Alloy", 110, 160, 3, 1830, 45, 105, 260, "C", 6.0, "Poor", "Castings for creep resistance, aircraft, elevated temp"),
    "M10910": AlloyData("M10910", "AM90 Magnesium Die Cast", "Magnesium Alloy", 150, 220, 2, 1820, 45, 62, 150, "C", 2.8, "Poor", "Automotive structural die castings, thin walls"),

    # ── Tool steels (adding more grades) ─────────────────────────────────────
    "T11341": AlloyData("T11341", "M41 (Cobalt HSS, high V)", "Tool Steel", 1795, 2620, 0, 8150, 228, 22, 580, "D", 9.0, "Poor", "Difficult materials: Inconel, Ti, hardened steel cutting"),
    "T11347": AlloyData("T11347", "M47 (Co-Mo HSS)", "Tool Steel", 1795, 2690, 0, 8150, 228, 22, 580, "D", 9.5, "Poor", "Cutting tools for hard materials, high-Co high-speed"),
    "T30102": AlloyData("T30102", "H21 (3W tungsten hot-work)", "Tool Steel", 1380, 1600, 10, 8280, 207, 25, 540, "D", 5.5, "Poor", "Hot piercing, forging dies, die-casting dies, extrusion"),
    "T20820": AlloyData("T20820", "O2 (oil-hardening, Mn-Mo)", "Tool Steel", 1240, 1550, 0, 7860, 207, 45, 200, "D", 2.8, "Poor", "Punches, dies, gauges, taps, where less distortion needed"),
    "T30108": AlloyData("T30108", "H13 Hot Work (5Cr-1.5Mo-1V)", "Tool Steel", 1380, 1590, 10, 7750, 207, 25, 540, "D", 5.0, "Poor", "Die casting dies, extrusion tooling, forging dies, hot punches"),
    "T30106": AlloyData("T30106", "H11 (5Cr-1.5Mo-0.4V hot work)", "Tool Steel", 1380, 1520, 12, 7750, 207, 27, 530, "D", 4.8, "Poor", "Aerospace structural, aircraft forgings, H-13 substitute"),

    # ── Refractory metals (expanding) ────────────────────────────────────────
    "R03601": AlloyData("R03601", "TZM (Mo-0.5Ti-0.1Zr alloy)", "Refractory", 690, 900, 20, 10160, 330, 130, 1500, "C", 30.0, "Poor", "High-temperature tooling, x-ray targets, rocket nozzles"),
    "R03602": AlloyData("R03602", "MoLa (lanthanum oxide-doped Mo)", "Refractory", 600, 750, 15, 10050, 325, 128, 2000, "C", 35.0, "Poor", "Very high-temperature furnace electrodes, glass processing"),
    "R07004": AlloyData("R07004", "Pure Tungsten W", "Refractory", 1720, 1960, 2, 19300, 411, 174, 2500, "C", 50.0, "Poor", "Filaments, x-ray targets, welding electrodes, heat sinks"),
    "R07032": AlloyData("R07032", "W-3%Re (Tungsten-Rhenium)", "Refractory", 1900, 2060, 3, 19500, 408, 140, 2500, "C", 90.0, "Poor", "High-temp thermocouples, nuclear fuel cladding, improved ductility"),
    "R04251": AlloyData("R04251", "Niobium alloy C-103 (Nb-10Hf-1Ti)", "Refractory", 517, 620, 10, 8860, 100, 52, 1400, "B", 150.0, "Poor", "Rocket nozzles, thruster chambers, reusable launch vehicles"),
    "R03604": AlloyData("R03604", "Mo-30W (Mo-30 wt% W)", "Refractory", 760, 900, 15, 13100, 360, 85, 2000, "C", 45.0, "Poor", "Zinc die-casting dies, high-density applications"),

    # ── Cobalt alloys (expanding) ─────────────────────────────────────────────
    "R30605": AlloyData("R30605", "Haynes 25 / L-605 (Co-20Cr-15W-10Ni)", "Cobalt Alloy", 420, 970, 55, 9140, 232, 10, 1050, "A+", 35.0, "Good", "Gas turbine combustors, springs, high-temperature structural"),
    "N12160": AlloyData("N12160", "Haynes HR-160 (Co-28Cr-2.75Si)", "Cobalt Alloy", 385, 770, 50, 8220, 206, 11, 1100, "A+", 30.0, "Good", "Sulfidizing environments, waste incinerators, furnace rolls"),
    "R30159": AlloyData("R30159", "Co-Cr-Mo L-605 cast (ASTM F75)", "Cobalt Alloy", 514, 897, 15, 8320, 248, 14, 900, "A+", 32.0, "Poor", "Biomedical implants (hip, knee), dental castings, wear parts"),

    # ── Maraging steels ───────────────────────────────────────────────────────
    "K93160": AlloyData("K93160", "18Ni(300) Maraging Steel", "Maraging Steel", 2070, 2130, 7, 8000, 190, 26, 400, "D", 15.0, "Good", "Aircraft landing gear, high-strength structural, tooling inserts"),
    "K93190": AlloyData("K93190", "18Ni(350) Maraging Steel", "Maraging Steel", 2420, 2450, 5, 8000, 190, 25, 400, "D", 18.0, "Fair", "Ordnance, extreme high-strength structural applications"),
    "S24100": AlloyData("S24100", "Nitronic 32 (18Cr-3Ni-9Mn-N)", "Austenitic SS", 380, 690, 40, 7750, 197, 16, 870, "A", 4.5, "Good", "Structural, cryogenic, higher strength than 304"),
    "S20161": AlloyData("S20161", "Nitronic 60 (18Cr-8Ni-8Mn-4Si)", "Austenitic SS", 480, 760, 35, 7750, 197, 16, 870, "A", 5.0, "Good", "Galling-resistant fasteners, valves, pumps, wear resistance"),

    # ── Nuclear and reactor materials ─────────────────────────────────────────
    "K91971": AlloyData("K91971", "A533 Gr.B (nuclear vessel plate)", "Nuclear Vessel Plate", 345, 552, 18, 7850, 200, 36, 370, "D", 5.0, "Good", "Reactor pressure vessel plates, nuclear LWR, PWR, BWR"),
    "N09925b": AlloyData("N09925b", "Alloy 625 cladding (nuclear grade)", "Nickel Alloy", 414, 827, 30, 8440, 208, 9, 982, "A++", 35.0, "Excellent", "Nuclear waste containers, reactor internals, cladding repair"),
    # ── Additional pipeline & structural steels ───────────────────────────────
    "K03010": AlloyData("K03010", "API 5L X42", "Pipeline Steel", 290, 415, 22, 7850, 207, 51, 425, "D", 1.1, "Excellent", "Low-pressure gas and oil pipelines, general piping"),
    "K03012": AlloyData("K03012", "API 5L X46", "Pipeline Steel", 317, 434, 22, 7850, 207, 51, 425, "D", 1.15, "Excellent", "Moderate-pressure gas pipelines, distribution systems"),
    "K03016": AlloyData("K03016", "API 5L X56", "Pipeline Steel", 386, 490, 21, 7850, 207, 51, 425, "D", 1.25, "Excellent", "Higher-pressure oil and gas transmission pipelines"),
    "K11592": AlloyData("K11592", "API 5L X60", "Pipeline Steel", 414, 517, 20, 7850, 207, 51, 425, "D", 1.3, "Good", "High-pressure gas transmission, offshore pipelines"),
    "K11594": AlloyData("K11594", "API 5L X70 (HSLA)", "Pipeline Steel", 483, 565, 20, 7850, 207, 51, 425, "D", 1.5, "Good", "High-pressure gas trunk lines, Arctic pipelines"),
    "K11570": AlloyData("K11570", "API 5L X80 PSL2", "Pipeline Steel", 552, 621, 18, 7850, 207, 51, 425, "D", 2.0, "Good", "High-pressure long-distance gas pipelines"),
    "K11596": AlloyData("K11596", "API 5L X100", "Pipeline Steel", 690, 760, 18, 7850, 207, 51, 425, "D", 2.8, "Fair", "Ultra-high pressure gas pipelines, cost reduction by wall"),
    "K12022": AlloyData("K12022", "ASTM A350 LF3 (Ni-steel low-temp)", "Carbon Steel", 275, 485, 22, 7850, 200, 50, 370, "D", 2.5, "Good", "Cryogenic flanges, impact tested -101C"),
    "K20747": AlloyData("K20747", "SA-387 Gr.12 (1Cr-0.5Mo PV plate)", "Cr-Mo Steel", 275, 515, 20, 7850, 200, 40, 500, "D", 2.2, "Good", "Pressure vessels, reactors, 1Cr-0.5Mo elevated temp service"),
    "K21001": AlloyData("K21001", "SA-387 Gr.11 (1.25Cr-0.5Mo plate)", "Cr-Mo Steel", 310, 515, 20, 7850, 205, 38, 540, "D", 2.5, "Good", "Pressure vessels, hydrogen service, PV plate 1.25Cr-0.5Mo"),
    "K21590b": AlloyData("K21590b", "SA-387 Gr.22 (2.25Cr-1Mo plate)", "Cr-Mo Steel", 310, 515, 20, 7850, 205, 38, 595, "D", 2.8, "Good", "Hydrogen reactors, high-temp pressure vessels, PV plate"),
    "K91351": AlloyData("K91351", "SA-387 Gr.91 (9Cr-1Mo-V plate)", "Cr-Mo Steel", 415, 585, 20, 7770, 215, 36, 650, "D", 3.2, "Fair", "Power plant, boilers, P91 equivalent plate product"),

    # ── Stainless steels — additional medical and nuclear grades ──────────────
    "S30815": AlloyData("S30815", "253MA (21Cr-11Ni-N-Ce)", "Austenitic SS", 310, 600, 40, 7800, 200, 16, 1100, "B", 5.5, "Good", "High-temperature oxidation service, furnace parts, kiln furniture"),
    "S35315": AlloyData("S35315", "353MA (25Cr-35Ni-N-Ce)", "Austenitic SS", 310, 655, 35, 7900, 200, 14, 1150, "B", 7.0, "Good", "Carburising atmospheres, ethylene furnaces, maximum temp service"),
    "S34565": AlloyData("S34565", "4565S (24Cr-17Ni-4.5Mo-6.5Mn-N)", "Super Austenitic", 430, 800, 35, 8000, 197, 12, 400, "A+", 13.0, "Good", "High-N super austenitic, seawater, aggressive chlorides"),

    # ── High-entropy alloys (expanding) ──────────────────────────────────────
    "HEA005": AlloyData("HEA005", "Al0.5CoCrCuFeNi (FCC HEA)", "High-Entropy Alloy", 300, 650, 25, 7400, 195, 10, 500, "B", 30.0, "Fair", "Research grade, moderate strength and ductility HEA"),
    "HEA006": AlloyData("HEA006", "NiCoFeCrAl (Ti-free gamma/gamma')", "High-Entropy Alloy", 750, 1050, 20, 7800, 200, 12, 700, "B", 35.0, "Poor", "Superalloy-inspired HEA, high-temperature strength research"),

    # ── ODS and PM alloys ────────────────────────────────────────────────────
    "N06366": AlloyData("N06366", "MA956 (Fe-20Cr-4.5Al-0.5Ti-Y2O3)", "ODS Steel", 500, 700, 20, 7250, 200, 11, 1300, "A+", 40.0, "Poor", "Gas turbine combustors, ultra-high temperature service ODS"),
    "N06361": AlloyData("N06361", "PM2000 (Fe-20Cr-5.5Al-0.5Ti-Y2O3)", "ODS Steel", 500, 720, 18, 7200, 200, 11, 1350, "A+", 50.0, "Poor", "Highest-temperature ODS, burner nozzles, reformer tubes"),

    # ── Intermetallics ────────────────────────────────────────────────────────
    "IMET001": AlloyData("IMET001", "gamma-TiAl (Ti-48Al-2Cr-2Nb)", "Intermetallic", 400, 500, 1, 3980, 176, 22, 800, "B", 30.0, "Poor", "Low-pressure turbine blades, turbocharger wheels, weight saving"),
    "IMET002": AlloyData("IMET002", "Ni3Al (Ni-24Al IC-221M)", "Intermetallic", 700, 1000, 10, 7560, 200, 30, 1100, "B", 18.0, "Poor", "High-temperature structural, furnace fixtures, oxidation-resistant"),
    "IMET003": AlloyData("IMET003", "NiAl (stoichiometric)", "Intermetallic", 200, 350, 2, 5860, 294, 76, 1200, "B", 15.0, "Poor", "Bond coats, aerospace thermal barrier system underpinning"),
    "IMET004": AlloyData("IMET004", "MoSi2 (molybdenum disilicide)", "Intermetallic", 0, 400, 0, 6240, 440, 52, 1700, "C", 12.0, "Poor", "Heating elements, high-temperature oxidation-resistant coatings"),

    # ── Precious and specialty metals ─────────────────────────────────────────
    "P00101": AlloyData("P00101", "Palladium (pure Pd)", "Precious Metal", 185, 250, 35, 12020, 121, 72, 1200, "A++", 1000.0, "Good", "Hydrogen purification membranes, catalysts, dental alloys"),
    "P00102": AlloyData("P00102", "Pt-10%Rh (thermocouple alloy)", "Precious Metal", 275, 345, 25, 19970, 200, 47, 1600, "A++", 2500.0, "Poor", "Type S/R thermocouples, glass furnace bushings, high-temp sensing"),
    "P00103": AlloyData("P00103", "Iridium (pure Ir)", "Precious Metal", 1136, 1520, 5, 22560, 528, 147, 2000, "A++", 3000.0, "Poor", "Spark plug electrodes, crucibles for special crystals, extreme hardness"),
    "P00104": AlloyData("P00104", "Gold (pure Au)", "Precious Metal", 100, 124, 30, 19300, 79, 318, 500, "A++", 1800.0, "Excellent", "Electronics, thin-film conductors, corrosion-resistant coatings"),
    "P00105": AlloyData("P00105", "Silver (pure Ag)", "Precious Metal", 55, 170, 50, 10490, 76, 429, 300, "A+", 400.0, "Excellent", "Electrical contacts, brazing alloys, antimicrobial coatings"),

    # ── Low-melting alloys (expanding) ───────────────────────────────────────
    "L50002": AlloyData("L50002", "Pb-Ca (maintenance-free battery)", "Low-Melting Alloy", 55, 70, 15, 11340, 16, 35, 150, "A+", 1.8, "Poor", "Maintenance-free batteries, UPS systems, standby power"),
    "L50003": AlloyData("L50003", "60/40 Sn-Pb solder (eutectic)", "Low-Melting Alloy", 28, 47, 50, 8500, 30, 50, 130, "A", 4.0, "Excellent", "Traditional electronic solder, repair work, wave soldering"),
    "L50004": AlloyData("L50004", "SAC305 (Sn-3Ag-0.5Cu Pb-free)", "Low-Melting Alloy", 35, 55, 35, 7390, 51, 58, 150, "A", 5.0, "Good", "Lead-free electronics solder, RoHS-compliant PCB assembly"),
    "L50005": AlloyData("L50005", "Babbitt (Sn-based, ASTM B23 Gr.1)", "Low-Melting Alloy", 83, 97, 17, 7380, 52, 55, 150, "B", 6.0, "Poor", "Bearing surfaces, thin bearing shells, low-speed journals"),
    "L50006": AlloyData("L50006", "Indium (pure In)", "Low-Melting Alloy", 2, 4, 22, 7310, 11, 82, 100, "A++", 300.0, "Excellent", "Low-temp seals, cryogenic gaskets, soft metal bearings"),
    "L50007": AlloyData("L50007", "BiSn (Bi-58Sn eutectic, 138C)", "Low-Melting Alloy", 20, 55, 15, 8560, 45, 19, 100, "A", 8.0, "Poor", "Low-temp solder, temperature-sensitive assemblies, fusible links"),
    "L50008": AlloyData("L50008", "Wood's Metal (Bi-Pb-Sn-Cd, 70C)", "Low-Melting Alloy", 20, 40, 5, 9720, 10, 18, 60, "A", 6.0, "Poor", "Fusible plugs, fire sprinklers, dental models, jig fixtures"),

    # ── Ceramics and hard materials ───────────────────────────────────────────
    "CER001": AlloyData("CER001", "Alumina (Al2O3, 99.5%)", "Ceramic", 0, 300, 0, 3900, 380, 26, 1650, "A+", 3.0, "Poor", "Wear liners, electrical insulators, cutting tools, wear-resistant parts"),
    "CER002": AlloyData("CER002", "Zirconia (ZrO2, 3Y-TZP)", "Ceramic", 0, 1000, 0, 6050, 210, 3, 1100, "A+", 5.0, "Poor", "Cutting tools, dental prosthetics, bearings, TBC bond coats"),
    "CER003": AlloyData("CER003", "Silicon Nitride (Si3N4, hot-press)", "Ceramic", 0, 800, 0, 3180, 310, 30, 1400, "A+", 8.0, "Poor", "Cutting tools, turbocharger rotors, bearings, gas turbine parts"),
    "CER004": AlloyData("CER004", "Silicon Carbide (SiC, sintered)", "Ceramic", 0, 500, 0, 3100, 410, 120, 1600, "A+", 6.0, "Poor", "Seal faces, pump components, heat exchangers, kiln furniture"),
    "CER005": AlloyData("CER005", "Boron Carbide (B4C)", "Ceramic", 0, 350, 0, 2510, 440, 31, 1400, "A+", 15.0, "Poor", "Ballistic armor, nuclear shielding (neutron absorber), abrasives"),
    "CER006": AlloyData("CER006", "Tungsten Carbide (WC-10Co)", "Cemented Carbide", 0, 2700, 0, 14900, 620, 80, 600, "B", 20.0, "Poor", "Cutting inserts, drill bits, mining tools, wear-resistant surfaces"),
    "CER007": AlloyData("CER007", "TiN (titanium nitride coating)", "Ceramic", 0, 1900, 0, 5200, 590, 19, 600, "A", 2.0, "Poor", "PVD cutting tool coatings, decorative gold coating, wear resistance"),
    "CER008": AlloyData("CER008", "TiC (titanium carbide)", "Ceramic", 0, 1400, 0, 4930, 451, 17, 1000, "A", 5.0, "Poor", "Cutting tool cermets, wear-resistant coatings, Ferro-TiC MMC"),
    "CER009": AlloyData("CER009", "Aluminium Oxide TBC (Al2O3 plasma spray)", "Ceramic", 0, 200, 0, 3000, 50, 1, 1400, "A+", 4.0, "Poor", "Thermal barrier coatings on turbine blades, plasma-sprayed ceramics"),
    "CER010": AlloyData("CER010", "YSZ (8% Y2O3-ZrO2, TBC)", "Ceramic", 0, 200, 0, 5100, 48, 2, 1200, "A+", 8.0, "Poor", "Gas turbine TBC top coat, low thermal conductivity, strain-tolerant"),

    # ── Polymers and composites (expanding) ───────────────────────────────────
    "POL001": AlloyData("POL001", "PTFE (polytetrafluoroethylene)", "Polymer", 14, 28, 200, 2200, 0, 0, 260, "A++", 8.0, "Excellent", "Seals, gaskets, lined pipe, chemical resistance to all acids"),
    "POL002": AlloyData("POL002", "PA66 (nylon 6/6)", "Polymer", 80, 80, 60, 1140, 3, 0, 120, "B", 2.5, "Good", "Gears, bearings, structural polymer, self-lubricating components"),
    "POL003": AlloyData("POL003", "PVDF (polyvinylidene fluoride)", "Polymer", 34, 55, 300, 1780, 2, 0, 150, "A+", 6.0, "Good", "Pipe lining, chemical tanks, piezoelectric sensors, pump housings"),
    "POL004": AlloyData("POL004", "PPS (polyphenylene sulfide)", "Polymer", 90, 170, 1, 1340, 4, 0, 220, "A+", 9.0, "Good", "Chemical pump parts, valves, precision components, automotive"),
    "POL005": AlloyData("POL005", "PEEK (polyether ether ketone)", "Polymer", 100, 170, 30, 1320, 4, 0, 250, "A+", 30.0, "Good", "Aerospace/medical structural polymer, chemical resistance, creep"),
    "POL006": AlloyData("POL006", "UHMWPE (ultra-high MW polyethylene)", "Polymer", 20, 40, 400, 930, 1, 0, 80, "A++", 3.0, "Good", "Wear-resistant liners, bearings, orthopedic implants"),
    "COM001": AlloyData("COM001", "CFRP UD (carbon fibre UD laminate)", "Composite", 1500, 1600, 1, 1600, 135, 7, 175, "A", 50.0, "Poor", "Aerospace primary structure, stiffness-critical applications"),
    "COM002": AlloyData("COM002", "CFRP QI (quasi-isotropic laminate)", "Composite", 600, 800, 1, 1600, 55, 6, 175, "A", 45.0, "Poor", "Aerospace structural panels, pressure vessels, drone frames"),
    "COM003": AlloyData("COM003", "GFRP E-glass UD laminate", "Composite", 700, 900, 2, 2100, 45, 1, 200, "A", 8.0, "Fair", "Pressure vessels, piping, structural, electrical insulation"),
    "COM004": AlloyData("COM004", "GFRP S-glass UD laminate", "Composite", 900, 1500, 2, 2000, 55, 1, 200, "A", 18.0, "Fair", "High-performance pressure vessels, aerospace where cost allows"),
    "COM005": AlloyData("COM005", "Al-SiC MMC (20% SiC particle)", "Composite", 400, 500, 5, 2880, 115, 150, 300, "B", 35.0, "Poor", "Aerospace structures, electronic packaging, stiff Al substitute"),
    "COM006": AlloyData("COM006", "Ti-TiC cermet MMC (15% TiC)", "Composite", 850, 950, 8, 4400, 120, 8, 450, "A+", 40.0, "Poor", "Aerospace wear parts, cutting tools, high-stiffness Ti structure"),

    # ── Zirconium alloys ──────────────────────────────────────────────────────
    "R60700": AlloyData("R60700", "Zirconium Gr.702 (commercial pure)", "Zirconium Alloy", 207, 379, 16, 6510, 99, 22, 350, "A++", 60.0, "Good", "Chemical processing, HCl and H2SO4 resistance, strong acids"),
    "R60705": AlloyData("R60705", "Zirconium Gr.705 (Zr-3Nb)", "Zirconium Alloy", 379, 552, 16, 6640, 99, 19, 350, "A++", 70.0, "Good", "Chemical processing, high-strength acid service, forgings"),

    # ── Nickel alloys — more specialised ──────────────────────────────────────
    "N06007": AlloyData("N06007", "Hastelloy G (Ni-22Cr-19Fe-6.5Mo)", "Nickel Alloy", 310, 676, 50, 8170, 197, 11, 450, "A+", 18.0, "Good", "Phosphoric acid, sulfuric acid plants, FGD, fertiliser"),
    "N08332": AlloyData("N08332", "RA330 (35Ni-19Cr, heat-resistant)", "Nickel Alloy", 262, 600, 40, 8080, 196, 12, 1150, "B", 7.0, "Good", "High-temperature furnace fixtures, radiant tubes, kilns"),
    "N07001b": AlloyData("N07001b", "Incoloy 901 (Ni-36Co-13Cr-6Mo)", "Nickel Alloy", 930, 1170, 15, 8220, 210, 12, 820, "A+", 28.0, "Poor", "High-strength turbine disks, shafts, rings, fasteners"),
    "N06625a": AlloyData("N06625a", "Inconel 625 LCF (fatigue grade)", "Nickel Alloy", 517, 930, 42, 8440, 207, 10, 982, "A+", 24.0, "Excellent", "Pressure vessels, cryogenic, low-cycle fatigue critical"),
    "N07718a": AlloyData("N07718a", "Inconel 718 SHT (solution treated)", "Nickel Superalloy", 550, 965, 30, 8190, 200, 11, 700, "A+", 20.0, "Good", "Moderate-strength applications, weld repair, solution treated"),
    "N07725a": AlloyData("N07725a", "Inconel 725 (Ni-21Cr-8Mo-Nb-Ti)", "Nickel Superalloy", 827, 1172, 20, 8310, 200, 10, 700, "A+", 28.0, "Good", "Oilfield completion tools, sour gas wellhead, NACE MR0175"),

    # ── Stainless: duplex and super additions ─────────────────────────────────
    "S32950": AlloyData("S32950", "7-Mo PLUS (26Cr-4.5Ni-1.5Mo)", "Duplex SS", 485, 690, 20, 7800, 200, 14, 280, "A+", 8.0, "Good", "Desalination, moderate chloride, heat exchanger service"),

    # ── Carbon/Mo steels for pressure service ─────────────────────────────────
    "K21001b": AlloyData("K21001b", "SA-213 T2 (0.5Cr-0.5Mo tube)", "Cr-Mo Steel", 205, 415, 30, 7850, 200, 42, 480, "D", 1.8, "Excellent", "Boiler and superheater tubes, heat exchangers, low Cr-Mo"),
    "K11797": AlloyData("K11797", "SA-213 T11 (1.25Cr-0.5Mo tube)", "Cr-Mo Steel", 205, 415, 30, 7850, 205, 38, 540, "D", 2.2, "Good", "Boiler tubes, superheaters, heat exchanger tubing P11"),
    "K21590c": AlloyData("K21590c", "SA-213 T22 (2.25Cr-1Mo tube)", "Cr-Mo Steel", 205, 415, 30, 7850, 205, 38, 580, "D", 2.5, "Good", "Boiler and superheater tubing, petroleum refining P22"),
    "K92460": AlloyData("K92460", "SA-213 T92 (9Cr-2Mo-W tube)", "Cr-Mo Steel", 440, 620, 20, 7770, 215, 36, 660, "D", 3.5, "Fair", "Ultra-supercritical steam, advanced 700C power plants P92"),

    # ── High-strength low-alloy extra grades ──────────────────────────────────
    "K12010": AlloyData("K12010", "ASTM A678 Gr.C (quenched HSLA)", "HSLA Steel", 483, 620, 18, 7850, 200, 52, 425, "D", 2.0, "Good", "Large above-ground storage tanks, seismic zones"),
    "K12011": AlloyData("K12011", "ASTM A678 Gr.B", "HSLA Steel", 345, 552, 20, 7850, 200, 52, 425, "D", 1.8, "Good", "Storage tanks, structural, moderate HSLA"),
    "K11690": AlloyData("K11690", "HSLA-100 (Cu-Ni-Cr-Mo high-strength)", "Ultra-High-Strength Steel", 690, 758, 18, 7850, 207, 45, 425, "D", 4.0, "Good", "Naval vessels, submarines, high-strength weldable structures"),
    "K81340": AlloyData("K81340", "ASTM A514 Gr.B (T-1 structural)", "Ultra-High-Strength Steel", 690, 760, 18, 7850, 200, 42, 400, "D", 4.5, "Good", "Crane booms, buckets, military vehicles, bridge chords"),

    # ── Manganese and specialty steels ────────────────────────────────────────
    "K91940": AlloyData("K91940", "300M (Si-Cr-Mo-V ultra-high-strength)", "Ultra-High-Strength Steel", 1655, 1930, 8, 7870, 207, 38, 400, "D", 7.0, "Poor", "Landing gear, highly stressed aircraft structural members"),

    # ── Heat-resistant alloy steels ───────────────────────────────────────────
    "K61595": AlloyData("K61595", "HH (25Cr-12Ni heat-resistant cast)", "HT Alloy Steel", 260, 620, 10, 7900, 200, 15, 1100, "B", 5.0, "Poor", "Heat-treatment fixtures, furnace rolls, continuous cast"),
    "K64152": AlloyData("K64152", "HK (25Cr-20Ni heat-resistant cast)", "HT Alloy Steel", 240, 586, 10, 7900, 200, 14, 1150, "B", 6.0, "Poor", "Radiant tubes, furnace parts, reformer and cracker tubes"),
    "K65770": AlloyData("K65770", "HP (25Cr-35Ni microalloyed)", "HT Alloy Steel", 240, 620, 12, 7950, 200, 14, 1150, "B", 7.0, "Poor", "Ethylene cracker tubes, steam reformers, maximum creep"),
    "K62188": AlloyData("K62188", "HR120 (Ni-Cr-Fe-N wrought)", "HT Alloy Steel", 345, 690, 35, 8050, 200, 11, 1100, "B", 9.0, "Good", "Wrought heat-resistant alloy, high-temp components"),

    # ── Cr-Mo W steels ────────────────────────────────────────────────────────
    "K31545": AlloyData("K31545", "P23 (2.25Cr-1.6W-V-Nb)", "Cr-Mo-W Steel", 400, 510, 20, 7850, 210, 36, 600, "D", 3.0, "Good", "Advanced USC boilers, substitute P22 with improved weldability"),
    "K91270": AlloyData("K91270", "P92 (9Cr-2Mo-W-V-Nb)", "Cr-Mo Steel", 440, 620, 20, 7770, 215, 36, 660, "D", 3.5, "Fair", "Ultra-supercritical power plant piping, highest-strength Cr-Mo"),
    "K90250": AlloyData("K90250", "P93 (9Cr-W-Co-V-Nb advanced USC)", "Cr-Mo Steel", 460, 630, 18, 7770, 215, 36, 675, "D", 4.0, "Fair", "Next-generation 700C ultra-supercritical steam power plants"),

}

def select_materials(
    min_yield_mpa: float = 0, max_density: float = 99999,
    max_cost: float = 999, min_elongation: float = 0,
    max_temp_c: float = 20, corrosion_min: str = "D",
    families: list[str] = None,
    sort_by: str = "specific_strength",
    limit: int = 20,
) -> SelectionResult:
    """Multi-criteria material selection from the alloy database."""
    # Corrosion rating ordinal — higher is better.
    # "A++" / "A+" are extended tiers (super-austenitic, super-duplex, Ni alloys).
    corr_order = {"A++": 6, "A+": 5, "A": 4, "B": 3, "C": 2, "D": 1, "E": 0}
    # If user passes "A", we also want to include A+ and A++ (strictly better).
    min_corr = corr_order.get(corrosion_min, 0)

    candidates = []
    for alloy in MATERIAL_DB.values():
        if alloy.yield_mpa < min_yield_mpa:
            continue
        if alloy.density_kg_m3 > max_density:
            continue
        if alloy.relative_cost > max_cost:
            continue
        if alloy.elongation_pct < min_elongation:
            continue
        if alloy.max_service_temp_c < max_temp_c:
            continue
        if corr_order.get(alloy.corrosion_rating, 0) < min_corr:
            continue
        if families and alloy.family not in families:
            continue
        candidates.append(alloy)

    if sort_by == "specific_strength":
        candidates.sort(key=lambda a: a.yield_mpa / a.density_kg_m3 if a.density_kg_m3 > 0 else 0, reverse=True)
    elif sort_by == "yield_mpa":
        candidates.sort(key=lambda a: a.yield_mpa, reverse=True)
    elif sort_by == "cost":
        candidates.sort(key=lambda a: a.relative_cost)
    elif sort_by == "max_temp":
        candidates.sort(key=lambda a: a.max_service_temp_c, reverse=True)

    return SelectionResult(
        alloys=candidates[:limit],
        criteria_used={"min_yield": min_yield_mpa, "max_density": max_density,
                       "sort": sort_by},
        total_candidates=len(candidates))


def generate_mds(uns: str) -> MDSReport:
    """Generate Material Data Sheet for given UNS number."""
    alloy = MATERIAL_DB.get(uns.upper())
    if alloy is None:
        raise MaterialNotFoundError(uns)

    return MDSReport(
        uns=alloy.uns, name=alloy.name, family=alloy.family,
        mechanical={
            "yield_strength_mpa": alloy.yield_mpa,
            "tensile_strength_mpa": alloy.tensile_mpa,
            "elongation_pct": alloy.elongation_pct,
            "elastic_modulus_gpa": alloy.elastic_modulus_gpa,
        },
        physical={"density_kg_m3": alloy.density_kg_m3},
        thermal={
            "conductivity_w_mk": alloy.thermal_conductivity_w_mk,
            "max_service_temp_c": alloy.max_service_temp_c,
        },
        corrosion={"general_rating": alloy.corrosion_rating},
        fabrication={
            "weldability": alloy.weldability,
            "relative_cost": alloy.relative_cost,
        },
        applications=alloy.typical_applications,
        standards=[])
