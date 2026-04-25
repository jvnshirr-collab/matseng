"""
Failure analysis: 16 failure modes (API 571), FMEA engine, fractography reports.
"""
from __future__ import annotations
from dataclasses import dataclass, field

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class FailureMode:
    code: str
    name: str
    mechanism: str
    susceptible_materials: list[str]
    temperature_range_c: tuple[float, float]
    indicators: list[str]
    prevention: list[str]
    api_571_ref: str


@dataclass
class FailureModeMatch:
    mode: FailureMode
    confidence: float
    matching_symptoms: list[str]


@dataclass
class FMEAItem:
    component: str
    failure_mode: str
    cause: str
    effect: str
    severity: int      # 1-10
    occurrence: int    # 1-10
    detection: int     # 1-10
    rpn: int           # S * O * D
    recommendation: str


@dataclass
class FMEAReport:
    equipment_tag: str
    service: str
    items: list[FMEAItem]
    max_rpn: int
    critical_items: list[FMEAItem]


@dataclass
class FractographyReport:
    fracture_surface: str
    crack_origin: str
    propagation_mode: str
    final_fracture: str
    probable_mechanism: str
    recommendations: list[str]


FAILURE_MODE_DB: dict[str, FailureMode] = {
    "HIC": FailureMode("HIC", "Hydrogen Induced Cracking",
        "Hydrogen diffusion into steel forming blisters/cracks at inclusions",
        ["K02501", "K02600", "G41400"], (-20, 150),
        ["blistering", "stepwise cracking", "hydrogen", "h2s", "sour"],
        ["Use HIC-resistant steel", "Limit hardness to 22 HRC", "PWHT"],
        "API 571 5.1.2.3"),
    "SSC": FailureMode("SSC", "Sulfide Stress Cracking",
        "Hydrogen embrittlement under H2S and tensile stress",
        ["K02501", "K02600", "G41400", "G43400"], (-20, 80),
        ["brittle fracture", "h2s", "sour", "high hardness", "sulfide"],
        ["NACE MR0175 compliant materials", "HV ≤ 250", "PWHT"],
        "API 571 5.1.2.2"),
    "CUI": FailureMode("CUI", "Corrosion Under Insulation",
        "External corrosion where moisture enters insulation",
        ["K02501", "K02600", "S30400", "S31603"], (0, 175),
        ["insulation", "moisture", "external corrosion", "wet", "coating failure"],
        ["Proper coating", "Insulation inspection", "Weather barriers"],
        "API 571 4.3.3"),
    "CREEP": FailureMode("CREEP", "Creep / Stress Rupture",
        "Time-dependent deformation at elevated temperature",
        ["K02501", "K21590", "K91560"], (370, 900),
        ["high temperature", "bulging", "creep voids", "long term", "swelling"],
        ["Design within creep rupture limits", "Regular inspection"],
        "API 571 4.2.9"),
    "FATIGUE": FailureMode("FATIGUE", "Mechanical Fatigue",
        "Crack initiation and propagation under cyclic loading",
        ["K02501", "K02600", "S31603", "G41400"], (-196, 600),
        ["cyclic", "vibration", "beach marks", "striations", "crack"],
        ["Reduce stress concentrations", "Proper weld profile"],
        "API 571 4.2.16"),
    "THERMAL_FATIGUE": FailureMode("THERMAL_FATIGUE", "Thermal Fatigue",
        "Cracking from cyclic thermal stresses",
        ["S30400", "S31603", "K02501"], (100, 600),
        ["thermal cycling", "startup", "shutdown", "crazing", "temperature differential"],
        ["Reduce thermal gradients", "Add flexibility"],
        "API 571 4.2.17"),
    "EROSION": FailureMode("EROSION", "Erosion / Erosion-Corrosion",
        "Material loss from fluid impingement or cavitation",
        ["K02501", "K02600"], (0, 400),
        ["erosion", "thinning", "high velocity", "particles", "cavitation"],
        ["Reduce velocity", "Use erosion-resistant alloys", "Add wear plates"],
        "API 571 4.3.7"),
    "MIC": FailureMode("MIC", "Microbiologically Influenced Corrosion",
        "Corrosion accelerated by bacteria (SRB, APB)",
        ["K02501", "K02600", "S30400"], (15, 50),
        ["stagnant water", "biofilm", "tubercles", "pitting", "bacteria"],
        ["Biocide treatment", "Maintain velocity > 1 m/s", "Drain stagnant areas"],
        "API 571 4.3.8"),
    "SCC_CHLORIDE": FailureMode("SCC_CHLORIDE", "Chloride SCC",
        "Stress corrosion cracking in austenitic SS from chlorides",
        ["S30400", "S31603"], (50, 300),
        ["chloride", "stress corrosion", "branching cracks", "transgranular"],
        ["Use duplex or Ni alloys", "Limit chloride concentration", "Stress relieve"],
        "API 571 4.5.1"),
    "CAUSTIC_SCC": FailureMode("CAUSTIC_SCC", "Caustic SCC",
        "SCC in carbon steel exposed to caustic solutions",
        ["K02501", "K02600"], (50, 200),
        ["caustic", "NaOH", "alkali", "intergranular", "stress corrosion"],
        ["PWHT", "Maintain concentration below threshold"],
        "API 571 4.5.3"),
    "HTHA": FailureMode("HTHA", "High-Temp Hydrogen Attack",
        "Hydrogen reacts with carbides forming methane voids/fissures",
        ["K02501", "K02600", "K21590"], (200, 600),
        ["hydrogen", "high temperature", "decarburization", "fissuring", "methane"],
        ["Use Cr-Mo steels per API 941 Nelson curves"],
        "API 571 5.1.3.1"),
    "SIGMA_PHASE": FailureMode("SIGMA_PHASE", "Sigma Phase Embrittlement",
        "Formation of sigma phase in austenitic/duplex SS",
        ["S30400", "S31603", "S32205"], (565, 925),
        ["embrittlement", "long-term aging", "sigma phase", "duplex"],
        ["Limit exposure time above 565°C", "Solution anneal"],
        "API 571 4.2.13"),
    "885F_EMBRITTLEMENT": FailureMode("885F_EMBRITTLEMENT", "885°F Embrittlement",
        "Cr-rich alpha-prime precipitation in ferritic phases",
        ["S32205", "S32750", "K91560"], (370, 550),
        ["embrittlement", "impact toughness loss", "duplex", "ferritic"],
        ["Avoid long-term service 370-550°C", "Solution anneal"],
        "API 571 4.2.14"),
    "TEMPER_EMBRITTLEMENT": FailureMode("TEMPER_EMBRITTLEMENT", "Temper Embrittlement",
        "Impurity segregation to prior austenite grain boundaries",
        ["K21590", "K91560", "G41400"], (345, 600),
        ["embrittlement", "Cr-Mo", "toughness loss", "FATT shift"],
        ["Control P, Sn, Sb, As impurities", "Rapid cooling from temper"],
        "API 571 4.2.3"),
    "GRAPHITIZATION": FailureMode("GRAPHITIZATION", "Graphitization",
        "Decomposition of pearlite to ferrite + graphite",
        ["K02501", "K02600"], (425, 600),
        ["graphite nodules", "weld HAZ", "carbon steel", "long-term"],
        ["Use Cr-Mo steels for service > 425°C", "Inspect HAZs"],
        "API 571 4.2.5"),
    "CARBURIZATION": FailureMode("CARBURIZATION", "Carburization",
        "Carbon absorption at high temperature reducing ductility",
        ["N08810", "S31603", "S30400"], (480, 1100),
        ["carbon pickup", "high temperature", "furnace", "hardening"],
        ["Use high-Ni alloys (Alloy 800H)", "Control carbon activity"],
        "API 571 4.3.6"),
}


def identify_failure_modes(
    symptoms: list[str],
    material_uns: str = "",
    temperature_c: float = 20.0,
    min_confidence: float = 0.3,
) -> list[FailureModeMatch]:
    """Identify possible failure modes from symptoms."""
    results: list[FailureModeMatch] = []
    symptom_set = {s.lower() for s in symptoms}

    for code, mode in FAILURE_MODE_DB.items():
        matching = []
        for indicator in mode.indicators:
            words = indicator.lower().split()
            for symptom in symptom_set:
                for word in words:
                    if word in symptom or symptom in word:
                        matching.append(indicator)
                        break

        if not matching:
            continue

        confidence = len(matching) / len(mode.indicators)

        # Material match boost
        if material_uns and material_uns in mode.susceptible_materials:
            confidence = min(1.0, confidence + 0.2)

        # Temperature range check
        t_lo, t_hi = mode.temperature_range_c
        if t_lo <= temperature_c <= t_hi:
            confidence = min(1.0, confidence + 0.1)
        else:
            confidence *= 0.7

        if confidence >= min_confidence:
            results.append(FailureModeMatch(
                mode=mode, confidence=round(confidence, 3),
                matching_symptoms=matching))

    results.sort(key=lambda r: r.confidence, reverse=True)
    return results


def generate_fmea(
    equipment_tag: str,
    service: str = "general",
    material_uns: str = "K02501",
    temperature_c: float = 100.0,
    sour: bool = False,
) -> FMEAReport:
    """Auto-generate FMEA for pressure vessel components."""
    items: list[FMEAItem] = []

    components = [
        ("Shell", "wall thinning", "General corrosion", "Leak / rupture", 8, 4, 3),
        ("Shell", "cracking", "Fatigue from pressure cycling", "Leak", 7, 3, 4),
        ("Nozzle", "erosion", "High-velocity fluid impingement", "Localized thinning", 6, 3, 4),
        ("Weld HAZ", "cracking", "Residual stress + corrosion", "Leak", 8, 3, 5),
        ("Head", "deformation", "Overpressure event", "Rupture", 10, 1, 2),
        ("Gasket", "leak", "Bolt relaxation / gasket degradation", "Fugitive emissions", 5, 5, 3),
        ("Internals", "corrosion", "Process fluid attack", "Loss of function", 4, 4, 4),
    ]

    if sour:
        components.extend([
            ("Shell", "HIC/SOHIC", "H2S + moisture + inclusions", "Cracking / leak", 9, 5, 6),
            ("Weld HAZ", "SSC", "H2S + high hardness + stress", "Brittle fracture", 10, 4, 5),
            ("Nozzle weld", "SSC", "H2S + residual stress", "Leak", 9, 3, 5),
        ])

    if temperature_c > 370:
        components.extend([
            ("Shell", "creep damage", "Long-term elevated temperature", "Bulging / rupture", 9, 3, 5),
        ])

    for comp, fm, cause, effect, sev, occ, det in components:
        rpn = sev * occ * det
        if rpn > 100:
            rec = "CRITICAL — immediate action required"
        elif rpn > 50:
            rec = "Monitor closely — schedule inspection"
        else:
            rec = "Routine inspection schedule acceptable"

        items.append(FMEAItem(
            component=comp, failure_mode=fm, cause=cause, effect=effect,
            severity=sev, occurrence=occ, detection=det, rpn=rpn,
            recommendation=rec))

    items.sort(key=lambda i: i.rpn, reverse=True)
    max_rpn = max(i.rpn for i in items) if items else 0
    critical = [i for i in items if i.rpn > 100]

    return FMEAReport(
        equipment_tag=equipment_tag, service=service,
        items=items, max_rpn=max_rpn, critical_items=critical)


def fractography_report(
    fracture_surface: str = "flat",
    features: list[str] = None,
) -> FractographyReport:
    """Generate fractography interpretation report."""
    features = features or []
    feat_set = {f.lower() for f in features}

    if "beach marks" in feat_set or "striations" in feat_set:
        mechanism = "Fatigue"
        origin = "Stress concentration (notch, inclusion, or surface defect)"
        propagation = "Transgranular, with progressive crack front advancement"
        recs = ["Identify and mitigate stress raisers", "Check for resonance or cyclic overload"]
    elif "intergranular" in feat_set:
        mechanism = "Intergranular attack (SCC, temper embrittlement, or creep)"
        origin = "Grain boundary weakened region"
        propagation = "Intergranular separation"
        recs = ["Check environment for SCC agents", "Assess grain boundary chemistry"]
    elif "dimples" in feat_set or "ductile" in feat_set:
        mechanism = "Ductile overload"
        origin = "Region of maximum stress or minimum cross-section"
        propagation = "Microvoid coalescence"
        recs = ["Verify design loads", "Check for wall thinning or overload conditions"]
    elif "cleavage" in feat_set or "brittle" in feat_set:
        mechanism = "Brittle fracture (cleavage)"
        origin = "Pre-existing flaw or stress concentration"
        propagation = "Transgranular cleavage"
        recs = ["Check operating temperature vs DBTT", "Verify material toughness"]
    else:
        mechanism = "Undetermined — further analysis needed"
        origin = "Requires microscopic examination"
        propagation = "Requires SEM analysis"
        recs = ["Perform SEM fractography", "Chemical analysis of fracture surface"]

    return FractographyReport(
        fracture_surface=fracture_surface, crack_origin=origin,
        propagation_mode=propagation, final_fracture="Overload of remaining ligament",
        probable_mechanism=mechanism, recommendations=recs)
