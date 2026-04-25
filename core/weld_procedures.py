"""
Weld procedure support: WPS library (8 procedures), 20 filler metals, P/F numbers.
"""
from __future__ import annotations
from dataclasses import dataclass, field

from core.exceptions import InvalidInputError, MaterialNotFoundError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class FillerMetal:
    aws_class: str
    name: str
    process: str  # SMAW, GTAW, GMAW, FCAW, SAW
    p_number: str   # ASME P-number (may include letters: "5A", "5B", "10H")
    f_number: int
    a_number: int
    tensile_min_mpa: float
    suitable_for: list[str]
    notes: str = ""


@dataclass
class WPS:
    wps_id: str
    title: str
    base_metal_p_number: int
    filler_f_number: int
    proc: str  # SMAW, GTAW, GMAW, FCAW, SAW
    position: str
    preheat_min_c: float
    interpass_max_c: float
    pwht: str
    voltage_range: str
    current_range: str
    travel_speed_range: str
    shielding_gas: str
    notes: str


@dataclass
class FillerRecommendation:
    base_metal_uns: str
    recommended: list[FillerMetal]
    notes: str


FILLER_METALS: dict[str, FillerMetal] = {
    "E7018": FillerMetal("E7018", "E7018 (low-H)", "SMAW", "1", 4, 1, 480,
        ["K02501", "K02600", "K03006"], "Most common CS filler"),
    "E7016": FillerMetal("E7016", "E7016", "SMAW", "1", 4, 1, 480,
        ["K02501", "K02600"], "General-purpose CS"),
    "E6010": FillerMetal("E6010", "E6010 (cellulosic)", "SMAW", "1", 3, 1, 415,
        ["K02501", "K02600"], "Root pass, pipeline"),
    "ER70S-6": FillerMetal("ER70S-6", "ER70S-6", "GMAW", "1", 6, 1, 480,
        ["K02501", "K02600", "K03006"], "GMAW carbon steel"),
    "E71T-1": FillerMetal("E71T-1", "E71T-1", "FCAW", "1", 6, 1, 480,
        ["K02501", "K02600"], "Flux-cored CS"),
    "E8018-B2": FillerMetal("E8018-B2", "E8018-B2 (1.25Cr-0.5Mo)", "SMAW", "4", 4, 4, 550,
        ["K11572"], "Cr-Mo matching filler"),
    "E9018-B3": FillerMetal("E9018-B3", "E9018-B3 (2.25Cr-1Mo)", "SMAW", "5A", 4, 5, 620,
        ["K21590"], "Grade 22 matching"),
    "E9015-B9": FillerMetal("E9015-B9", "E9015-B9 (9Cr-1Mo-V)", "SMAW", "5B", 4, 5, 620,
        ["K91560"], "Grade 91 matching"),
    "E308L-16": FillerMetal("E308L-16", "E308L-16", "SMAW", "8", 4, 8, 485,
        ["S30400"], "304 SS matching"),
    "E316L-16": FillerMetal("E316L-16", "E316L-16", "SMAW", "8", 4, 8, 485,
        ["S31603"], "316L SS matching"),
    "ER308L": FillerMetal("ER308L", "ER308L", "GTAW", "8", 6, 8, 485,
        ["S30400"], "304 SS TIG filler"),
    "ER316L": FillerMetal("ER316L", "ER316L", "GTAW", "8", 6, 8, 485,
        ["S31603"], "316L SS TIG filler"),
    "E2209-16": FillerMetal("E2209-16", "E2209-16", "SMAW", "10H", 4, 9, 620,
        ["S32205"], "2205 Duplex matching"),
    "ER2209": FillerMetal("ER2209", "ER2209", "GTAW", "10H", 6, 9, 620,
        ["S32205"], "2205 Duplex TIG"),
    "E2594": FillerMetal("E2594", "E2594 (25Cr Super Duplex)", "SMAW", "10H", 4, 9, 800,
        ["S32750"], "SAF 2507 matching"),
    "ERNiCrMo-3": FillerMetal("ERNiCrMo-3", "ERNiCrMo-3 (IN 625)", "GTAW", "43", 6, 43, 760,
        ["N06625", "N10276", "N06022"], "Universal Ni-alloy filler"),
    "ENiCrMo-3": FillerMetal("ENiCrMo-3", "ENiCrMo-3 (IN 625 coated)", "SMAW", "43", 4, 43, 760,
        ["N06625", "N10276"], "Ni-alloy SMAW"),
    "ERNiCr-3": FillerMetal("ERNiCr-3", "ERNiCr-3 (IN 82)", "GTAW", "43", 6, 43, 550,
        ["N06600", "N08810"], "Alloy 600/800 filler"),
    "ERNiCrFe-7": FillerMetal("ERNiCrFe-7", "ERNiCrFe-7 (FM 52)", "GTAW", "43", 6, 43, 550,
        ["N06600"], "Alloy 600 improved"),
    "ERTi-2": FillerMetal("ERTi-2", "ERTi-2 (CP Ti Grade 2)", "GTAW", "51", 6, 51, 345,
        ["R50250", "R56400"], "Titanium TIG filler"),
}

WPS_LIBRARY: dict[str, WPS] = {
    "WPS-CS-SMAW-01": WPS(
        "WPS-CS-SMAW-01", "Carbon Steel Butt Weld (SMAW)", 1, 4, "SMAW",
        "1G/2G/3G", 10, 260, "Not required < 38 mm",
        "22-26V", "80-150A", "150-250 mm/min", "N/A",
        "E7018 low-hydrogen electrode"),
    "WPS-CS-GTAW-01": WPS(
        "WPS-CS-GTAW-01", "Carbon Steel Root + Fill (GTAW+SMAW)", 1, 6, "GTAW",
        "All", 10, 260, "Not required < 38 mm",
        "10-14V", "80-200A", "75-200 mm/min", "Ar (99.99%)",
        "GTAW root with ER70S-6, fill E7018"),
    "WPS-316L-GTAW-01": WPS(
        "WPS-316L-GTAW-01", "316L SS Butt Weld (GTAW)", 8, 6, "GTAW",
        "All", -18, 175, "Not required",
        "10-14V", "60-180A", "50-150 mm/min", "Ar (99.99%)",
        "ER316L filler, Ar backing"),
    "WPS-DUPLEX-GTAW-01": WPS(
        "WPS-DUPLEX-GTAW-01", "2205 Duplex Butt Weld (GTAW)", 10, 6, "GTAW",
        "All", -18, 150, "Not required",
        "10-14V", "60-180A", "50-150 mm/min", "Ar+2%N2",
        "ER2209 filler, N2-enriched shielding"),
    "WPS-CrMo-SMAW-01": WPS(
        "WPS-CrMo-SMAW-01", "2.25Cr-1Mo Butt Weld (SMAW)", 5, 4, "SMAW",
        "1G/2G", 200, 300, "705°C x 2h min",
        "22-26V", "80-150A", "150-250 mm/min", "N/A",
        "E9018-B3 filler, PWHT mandatory"),
    "WPS-Gr91-GTAW-01": WPS(
        "WPS-Gr91-GTAW-01", "Grade 91 Butt Weld (GTAW+SMAW)", 5, 4, "GTAW",
        "All", 200, 315, "760°C x 2h min",
        "10-14V", "80-180A", "50-150 mm/min", "Ar (99.99%)",
        "GTAW root E9015-B9 fill, strict PWHT"),
    "WPS-NiAlloy-GTAW-01": WPS(
        "WPS-NiAlloy-GTAW-01", "Inconel 625 Butt Weld (GTAW)", 43, 6, "GTAW",
        "All", -18, 175, "Not required",
        "10-14V", "60-180A", "50-120 mm/min", "Ar (99.99%)",
        "ERNiCrMo-3 filler, Ar backing"),
    "WPS-DISS-GTAW-01": WPS(
        "WPS-DISS-GTAW-01", "Dissimilar CS-to-SS Weld (GTAW)", 1, 6, "GTAW",
        "All", 10, 175, "Not required if E309L used",
        "10-14V", "80-180A", "50-150 mm/min", "Ar (99.99%)",
        "ER309L filler for CS-to-SS transition"),
}


def recommend_filler(
    base_metal_uns: str,
    proc: str = "GTAW",
) -> FillerRecommendation:
    """Recommend filler metals for a given base metal and process."""
    u = base_metal_uns.upper()
    matches: list[FillerMetal] = []
    for fm in FILLER_METALS.values():
        if u in fm.suitable_for and (proc.upper() in fm.process.upper() or proc == "any"):
            matches.append(fm)

    # Fallback: any process
    if not matches:
        for fm in FILLER_METALS.values():
            if u in fm.suitable_for:
                matches.append(fm)

    notes = f"Found {len(matches)} filler(s) for {u} / {proc}"
    if not matches:
        notes = f"No specific filler found for {u}. Consider ERNiCrMo-3 for dissimilar joints."

    return FillerRecommendation(
        base_metal_uns=u, recommended=matches, notes=notes)
