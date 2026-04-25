"""
8 binary phase diagrams + Schaeffler/WRC-1992 weld microstructure prediction.
"""
from __future__ import annotations
import math
from dataclasses import dataclass

from core.exceptions import InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class PhaseRegionResult:
    system: str
    composition: float
    temperature_c: float
    region_name: str
    phases: list[str]
    notes: str = ""


@dataclass
class SchaefflerResult:
    cr_eq: float
    ni_eq: float
    microstructure: str
    ferrite_number: float
    notes: str


# Phase diagram definitions: boundary functions for each system
def fe_c_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-C binary phase diagram (0–6.67 wt% C, 0–1600 C)."""
    if not 0 <= comp <= 6.67:
        raise InvalidInputError("Carbon must be 0–6.67 wt%")
    if not 0 <= temp <= 1600:
        raise InvalidInputError("Temperature must be 0–1600 C")

    ae3 = 910 - 230 * (comp ** 0.5)
    ae1 = 727
    acm = 727 + 25.9 * comp + 3.6 * comp ** 2
    liquidus = 1538 - 90 * comp
    eutectic = 1147

    if temp >= liquidus:
        return PhaseRegionResult("Fe-C", comp, temp, "Liquid", ["L"])
    if comp <= 0.022:
        if temp > ae3:
            return PhaseRegionResult("Fe-C", comp, temp, "Austenite", ["gamma"])
        elif temp > ae1:
            return PhaseRegionResult("Fe-C", comp, temp, "Ferrite + Austenite", ["alpha", "gamma"])
        else:
            return PhaseRegionResult("Fe-C", comp, temp, "Ferrite", ["alpha"])
    elif comp < 0.77:
        if temp > ae3:
            return PhaseRegionResult("Fe-C", comp, temp, "Austenite", ["gamma"])
        elif temp > ae1:
            return PhaseRegionResult("Fe-C", comp, temp, "Ferrite + Austenite", ["alpha", "gamma"])
        else:
            return PhaseRegionResult("Fe-C", comp, temp, "Ferrite + Pearlite", ["alpha", "P"])
    elif abs(comp - 0.77) < 0.05:
        if temp > ae1 + 10:
            return PhaseRegionResult("Fe-C", comp, temp, "Austenite", ["gamma"])
        else:
            return PhaseRegionResult("Fe-C", comp, temp, "Pearlite", ["P"])
    elif comp < 2.14:
        if temp > acm:
            return PhaseRegionResult("Fe-C", comp, temp, "Austenite", ["gamma"])
        elif temp > ae1:
            return PhaseRegionResult("Fe-C", comp, temp, "Austenite + Cementite", ["gamma", "Fe3C"])
        else:
            return PhaseRegionResult("Fe-C", comp, temp, "Pearlite + Cementite", ["P", "Fe3C"])
    else:
        if temp > eutectic:
            return PhaseRegionResult("Fe-C", comp, temp, "Austenite + Liquid", ["gamma", "L"])
        else:
            return PhaseRegionResult("Fe-C", comp, temp, "Ledeburite", ["gamma", "Fe3C"])


def fe_cr_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-Cr binary (0–100 wt% Cr)."""
    if not 0 <= comp <= 100:
        raise InvalidInputError("Cr must be 0–100 wt%")
    if temp > 1863:
        return PhaseRegionResult("Fe-Cr", comp, temp, "Liquid", ["L"])
    if 12 <= comp <= 70 and 565 <= temp <= 830:
        return PhaseRegionResult("Fe-Cr", comp, temp,
            "Sigma phase region", ["sigma"],
            "Sigma phase embrittlement risk in stainless steels")
    if comp < 12:
        if temp > 912:
            return PhaseRegionResult("Fe-Cr", comp, temp, "Austenite (gamma)", ["gamma"])
        else:
            return PhaseRegionResult("Fe-Cr", comp, temp, "Ferrite (alpha)", ["alpha"])
    return PhaseRegionResult("Fe-Cr", comp, temp, "BCC Ferrite", ["alpha"])


def fe_ni_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-Ni binary (0–100 wt% Ni)."""
    if not 0 <= comp <= 100:
        raise InvalidInputError("Ni must be 0–100 wt%")
    ms = 550 - 12 * comp  # approximate Ms
    if temp > 1455:
        return PhaseRegionResult("Fe-Ni", comp, temp, "Liquid", ["L"])
    if comp > 30 and temp < ms:
        return PhaseRegionResult("Fe-Ni", comp, temp, "Martensite", ["M"],
            "Martensite stable below Ms")
    if 28 <= comp <= 38 and temp < 400:
        return PhaseRegionResult("Fe-Ni", comp, temp, "Invar region (FCC)",
            ["gamma"], "Low thermal expansion (Invar effect)")
    if comp > 5 and temp > 723:
        return PhaseRegionResult("Fe-Ni", comp, temp, "Austenite (FCC)", ["gamma"])
    return PhaseRegionResult("Fe-Ni", comp, temp, "BCC Ferrite + FCC", ["alpha", "gamma"])


def al_cu_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Al-Cu binary (0–33 wt% Cu)."""
    if not 0 <= comp <= 33:
        raise InvalidInputError("Cu must be 0–33 wt%")
    solvus = 548 - 10 * comp
    solidus = 660 - 8.5 * comp
    if temp >= solidus:
        return PhaseRegionResult("Al-Cu", comp, temp, "Liquid", ["L"])
    if comp <= 5.65 and temp > solvus:
        return PhaseRegionResult("Al-Cu", comp, temp,
            "Alpha (Al solid solution)", ["alpha"], "Single phase, solutionised")
    if comp <= 5.65:
        return PhaseRegionResult("Al-Cu", comp, temp,
            "Alpha + Theta (Al2Cu)", ["alpha", "theta"],
            "Age-hardening precipitation region")
    return PhaseRegionResult("Al-Cu", comp, temp, "Alpha + Theta", ["alpha", "theta"])


def al_si_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Al-Si binary (0–30 wt% Si). Eutectic at 12.6% Si, 577 C."""
    if not 0 <= comp <= 30:
        raise InvalidInputError("Si must be 0–30 wt%")
    eutectic_t = 577
    liquidus = 660 - 6.5 * comp if comp <= 12.6 else 577 + 10 * (comp - 12.6)
    if temp > liquidus:
        return PhaseRegionResult("Al-Si", comp, temp, "Liquid", ["L"])
    if temp > eutectic_t:
        if comp < 12.6:
            return PhaseRegionResult("Al-Si", comp, temp,
                "Alpha + Liquid", ["alpha", "L"])
        else:
            return PhaseRegionResult("Al-Si", comp, temp,
                "Si + Liquid", ["Si", "L"])
    if comp < 1.6:
        return PhaseRegionResult("Al-Si", comp, temp,
            "Alpha (Al solid solution)", ["alpha"])
    if abs(comp - 12.6) < 1.0:
        return PhaseRegionResult("Al-Si", comp, temp,
            "Eutectic (Alpha + Si)", ["alpha", "Si"], "Near-eutectic casting alloy")
    return PhaseRegionResult("Al-Si", comp, temp, "Alpha + Si", ["alpha", "Si"])


def ti_al_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Ti-Al binary (0–25 at% Al). Beta-transus key for Ti-6Al-4V."""
    if not 0 <= comp <= 25:
        raise InvalidInputError("Al must be 0–25 at%")
    beta_transus = 882 + 21 * comp  # approximate
    if temp > 1670:
        return PhaseRegionResult("Ti-Al", comp, temp, "Liquid", ["L"])
    if temp > beta_transus:
        return PhaseRegionResult("Ti-Al", comp, temp, "Beta (BCC)", ["beta"],
            "Single-phase beta field")
    if temp > beta_transus - 100:
        return PhaseRegionResult("Ti-Al", comp, temp,
            "Alpha + Beta", ["alpha", "beta"],
            "Two-phase processing window for Ti-6Al-4V")
    return PhaseRegionResult("Ti-Al", comp, temp, "Alpha (HCP)", ["alpha"],
        "Alpha phase dominant at low temperature")


def ni_cr_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Ni-Cr binary (0–50 wt% Cr). Sigma phase window."""
    if not 0 <= comp <= 50:
        raise InvalidInputError("Cr must be 0–50 wt%")
    if temp > 1455:
        return PhaseRegionResult("Ni-Cr", comp, temp, "Liquid", ["L"])
    if 20 <= comp <= 45 and 600 <= temp <= 900:
        return PhaseRegionResult("Ni-Cr", comp, temp,
            "Sigma phase risk", ["gamma", "sigma"],
            "Long-term aging may form sigma phase")
    return PhaseRegionResult("Ni-Cr", comp, temp,
        "FCC Solid Solution (gamma)", ["gamma"])


def cu_zn_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Cu-Zn binary (0–70 wt% Zn). Brass alpha/beta/beta-prime."""
    if not 0 <= comp <= 70:
        raise InvalidInputError("Zn must be 0–70 wt%")
    # Approximate liquidus: 1085 at 0% Zn, 420 at 100% Zn
    liquidus = 1085 - 9.5 * comp
    if temp > liquidus:
        return PhaseRegionResult("Cu-Zn", comp, temp, "Liquid", ["L"])
    if comp <= 35:
        return PhaseRegionResult("Cu-Zn", comp, temp,
            "α (FCC Cu solid solution)", ["alpha"],
            "Ductile, cold-workable — cartridge brass at ~30% Zn")
    if comp <= 45:
        return PhaseRegionResult("Cu-Zn", comp, temp,
            "α+β (Naval brass / Muntz metal range)", ["alpha", "beta"],
            "Two-phase brass — good hot workability, naval brass ~40% Zn")
    if comp <= 55:
        return PhaseRegionResult("Cu-Zn", comp, temp,
            "β (BCC ordered)", ["beta"], "Ordered BCC phase")
    return PhaseRegionResult("Cu-Zn", comp, temp,
        "β' (disordered BCC)", ["beta_prime"], "Disordered BCC phase")


def al_mg_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Al-Mg binary (0–37 wt% Mg). Basis of 5xxx series alloys.

    Key features:
    - α (Al) solid solution to ~2% Mg at RT, ~15% Mg at 450 °C
    - Al3Mg2 (β phase) precipitates in sensitised alloys (>3% Mg, 50–200 °C)
    - Relevant alloys: 5052, 5083, 5086 — marine/cryogenic use
    """
    if not 0 <= comp <= 37:
        raise InvalidInputError("Mg must be 0–37 wt%")
    if not 0 <= temp <= 700:
        raise InvalidInputError("Temperature must be 0–700 °C")

    # Approximate liquidus: 660 °C at 0% Mg, 450 °C at 37% Mg
    liquidus = 660 - 5.7 * comp
    if temp > liquidus:
        return PhaseRegionResult("Al-Mg", comp, temp, "Liquid", ["L"])

    # Sensitisation risk zone: 3–6% Mg, 50–200 °C
    if 3 <= comp <= 6 and 50 <= temp <= 200:
        return PhaseRegionResult("Al-Mg", comp, temp,
            "Sensitisation risk (avoid sustained exposure)",
            ["alpha", "beta"],
            "Al3Mg2 (β) precipitation along grain boundaries — "
            "risk of stress-corrosion cracking in 5xxx alloys")

    # α solid solution boundary: solvus line from ~2% Mg at RT to ~15% Mg at 450 °C
    solvus_comp = 2.0 + (13.0 / 450.0) * min(temp, 450)
    if comp <= solvus_comp:
        return PhaseRegionResult("Al-Mg", comp, temp,
            "α (Al solid solution)", ["alpha"],
            "Single-phase aluminium solid solution")

    # α + Al3Mg2 (β) two-phase region
    if comp <= 15:
        return PhaseRegionResult("Al-Mg", comp, temp,
            "α + Al3Mg2 (β)", ["alpha", "beta"],
            "Two-phase field — Al3Mg2 strengthens 5xxx series alloys")

    return PhaseRegionResult("Al-Mg", comp, temp,
        "Al3Mg2 (β) + Al", ["beta", "alpha"],
        "Mg-rich region; β phase dominant")


def fe_mo_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-Mo binary phase diagram (0–30 wt% Mo, 0–2000°C)."""
    if not 0 <= comp <= 30:
        raise InvalidInputError("Mo must be 0–30 wt%")
    if not 0 <= temp <= 2000:
        raise InvalidInputError("Temperature must be 0–2000°C")

    # Approximate Fe-Mo phase boundaries
    # Liquidus/solidus (Mo melts at 2623°C, Fe at 1538°C)
    liquidus = 1538 + 36.5 * comp      # rises with Mo content
    solidus  = 1510 + 30.0 * comp

    # Mo stabilises ferrite (alpha/delta), suppresses austenite loop
    # Gamma loop closes at ~3 wt% Mo at ~1300°C
    # Fe2Mo (Laves phase) forms at ~33% Mo
    gamma_close_mo = 3.0
    if temp > liquidus:
        return PhaseRegionResult("Fe-Mo", comp, temp, "Liquid", ["L"])
    if temp > solidus:
        return PhaseRegionResult("Fe-Mo", comp, temp, "Liquid + delta-Fe", ["L", "delta"])
    if temp > 1200 and comp < gamma_close_mo:
        return PhaseRegionResult("Fe-Mo", comp, temp, "Austenite (gamma)", ["gamma"],
            "Mo-poor austenite; Mo < 3% keeps gamma stable")
    if temp > 900 and comp < gamma_close_mo:
        return PhaseRegionResult("Fe-Mo", comp, temp, "Austenite + alpha", ["gamma", "alpha"])
    if comp > 25:
        return PhaseRegionResult("Fe-Mo", comp, temp, "Fe2Mo (Laves) + alpha", ["Fe2Mo", "alpha"],
            "Laves phase embrittlement risk above 25% Mo")
    return PhaseRegionResult("Fe-Mo", comp, temp, "Ferrite (alpha)", ["alpha"],
        "Mo strongly stabilises BCC ferrite; used in 400-series SS and Mo tool steels")


def ni_al_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Ni-Al binary phase diagram (0–35 wt% Al, 0–1700°C) — key for superalloy gamma/gamma' design."""
    if not 0 <= comp <= 35:
        raise InvalidInputError("Al must be 0–35 wt%")
    if not 0 <= temp <= 1700:
        raise InvalidInputError("Temperature must be 0–1700°C")

    # Key features: gamma (FCC Ni solid solution), gamma' (Ni3Al ordered L12)
    liquidus  = 1455 + 2.5 * comp          # approximate
    solidus   = 1440 + 2.0 * comp
    gamma_solvus = 1150 + 20.0 * comp      # gamma' solvus temperature
    ni3al_boundary = 22.0                  # ~22 wt% Al is Ni3Al stoichiometry

    if temp > liquidus:
        return PhaseRegionResult("Ni-Al", comp, temp, "Liquid", ["L"])
    if temp > solidus:
        return PhaseRegionResult("Ni-Al", comp, temp, "Liquid + gamma", ["L", "gamma"])
    if comp < 10:
        if temp > gamma_solvus:
            return PhaseRegionResult("Ni-Al", comp, temp, "gamma (FCC)", ["gamma"],
                "Solid solution — no gamma prime at this Al level/temperature")
        return PhaseRegionResult("Ni-Al", comp, temp, "gamma + gamma'", ["gamma", "gamma_prime"],
            "Two-phase microstructure — basis of superalloy strength (Ni3Al precipitates)")
    if comp < ni3al_boundary:
        if temp > gamma_solvus + 50:
            return PhaseRegionResult("Ni-Al", comp, temp, "gamma (FCC)", ["gamma"])
        return PhaseRegionResult("Ni-Al", comp, temp, "gamma + gamma'", ["gamma", "gamma_prime"],
            "High gamma' fraction (>50%) — typical of single-crystal superalloys like CMSX-4")
    return PhaseRegionResult("Ni-Al", comp, temp, "gamma' (Ni3Al) + NiAl (beta)", ["gamma_prime", "beta"],
        "NiAl (B2) intermetallic — brittle, used in bond coats")


def cu_ni_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Cu-Ni isomorphous system (0–100 wt% Ni, 0–1500°C) — complete solid solubility."""
    if not 0 <= comp <= 100:
        raise InvalidInputError("Ni must be 0–100 wt%")
    if not 0 <= temp <= 1500:
        raise InvalidInputError("Temperature must be 0–1500°C")

    # Liquidus and solidus for complete solid solution (Vegard's law approximation)
    # Cu melts at 1084°C, Ni at 1455°C
    x_ni = comp / 100.0
    liquidus = 1084 + (1455 - 1084) * x_ni + 120 * x_ni * (1 - x_ni)   # slight asymmetry
    solidus  = 1084 + (1455 - 1084) * x_ni - 50  * x_ni * (1 - x_ni)

    if temp > liquidus:
        return PhaseRegionResult("Cu-Ni", comp, temp, "Liquid", ["L"],
            "Cu-Ni is fully miscible in liquid and solid state")
    if temp > solidus:
        return PhaseRegionResult("Cu-Ni", comp, temp, "Liquid + Solid Solution", ["L", "alpha"],
            "Two-phase liquid+solid region (mushy zone)")
    # Below solidus: single FCC solid solution at all compositions
    if comp < 5:
        note = "Copper-rich Cu-Ni alloy — UNS C70600 (90Cu-10Ni) region"
    elif comp < 35:
        note = "Cu-Ni alloys: 70Cu-30Ni (C71500) used in marine condensers"
    elif comp < 65:
        note = "Mid-range Cu-Ni — Monel K-500 region (~67Ni-30Cu)"
    else:
        note = "Ni-rich Cu-Ni — Monel 400 and similar"
    return PhaseRegionResult("Cu-Ni", comp, temp, "FCC Solid Solution (alpha)", ["alpha"], note)


def fe_cr_ni_simplified(comp: float, temp: float) -> PhaseRegionResult:
    """
    Fe-Cr (pseudo-binary with 8% Ni) — simplified ternary slice.
    Represents 300-series stainless steel microstructure vs Cr content.
    Composition axis = wt% Cr (8–30%), with ~8% Ni fixed.
    """
    if not 8 <= comp <= 30:
        raise InvalidInputError("Cr must be 8–30 wt% for this ternary slice")
    if not 0 <= temp <= 1600:
        raise InvalidInputError("Temperature must be 0–1600°C")

    # Boundaries for Fe-Cr-Ni ternary at 8% Ni (Schaeffler-type)
    # Austenite dominant at low Cr/high Ni; ferrite increases with Cr
    liquidus = 1480 + 4 * (comp - 18)
    if temp > liquidus:
        return PhaseRegionResult("Fe-Cr-Ni (8%Ni)", comp, temp, "Liquid", ["L"])
    if temp > 1300:
        if comp < 20:
            return PhaseRegionResult("Fe-Cr-Ni (8%Ni)", comp, temp, "Austenite (gamma)", ["gamma"])
        return PhaseRegionResult("Fe-Cr-Ni (8%Ni)", comp, temp, "delta-Fe + gamma", ["delta", "gamma"])
    if comp < 12:
        return PhaseRegionResult("Fe-Cr-Ni (8%Ni)", comp, temp, "Martensite (alpha')", ["martensite"],
            f"Low Cr ({comp:.0f}%) with 8% Ni — borderline austenitic/martensitic SS like 410/420")
    if comp < 16:
        return PhaseRegionResult("Fe-Cr-Ni (8%Ni)", comp, temp, "Austenite + Martensite", ["gamma", "martensite"],
            "Transition zone — duplex martensitic/austenitic")
    if comp < 22:
        return PhaseRegionResult("Fe-Cr-Ni (8%Ni)", comp, temp, "Austenite (gamma)", ["gamma"],
            f"Stable austenite: {comp:.0f}Cr-8Ni — typical 304 ({18:.0f}Cr) / 316 ({18:.0f}Cr-2Mo) region")
    # Above 22% Cr with only 8% Ni — sigma phase risk
    if 600 <= temp <= 1000 and comp > 25:
        return PhaseRegionResult("Fe-Cr-Ni (8%Ni)", comp, temp, "Sigma phase + gamma", ["sigma", "gamma"],
            "DANGER: sigma phase embrittlement zone (475°C-1000°C, Cr > 25%)")
    return PhaseRegionResult("Fe-Cr-Ni (8%Ni)", comp, temp, "Austenite + Ferrite (duplex)", ["gamma", "alpha"],
        f"Duplex SS region: {comp:.0f}Cr-8Ni — similar to 2205/2507 region")


def ti_v_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Ti-V binary (0–30 wt% V, 0–2000°C) — key for beta-Ti alloys."""
    if not 0 <= comp <= 30:
        raise InvalidInputError("V must be 0–30 wt%")
    if not 0 <= temp <= 2000:
        raise InvalidInputError("Temperature must be 0–2000°C")

    # Ti melts 1668°C, V melts 1910°C
    liquidus = 1668 + 8.1 * comp
    solidus  = 1630 + 7.5 * comp
    # Beta transus decreases initially then rises
    # Ti-6Al-4V has ~4% V; beta transus ~995°C
    # V strongly stabilises beta (BCC); beta_transus ≈ 882 - 17*V + 0.3*V²
    beta_transus = 882 - 17 * comp + 0.3 * comp**2
    beta_transus = max(beta_transus, 600)

    if temp > liquidus:
        return PhaseRegionResult("Ti-V", comp, temp, "Liquid", ["L"])
    if temp > solidus:
        return PhaseRegionResult("Ti-V", comp, temp, "Liquid + beta (BCC)", ["L", "beta"])
    if temp > beta_transus:
        return PhaseRegionResult("Ti-V", comp, temp, "Beta (BCC Ti-V)", ["beta"],
            f"Beta phase stable above {beta_transus:.0f}°C — solution treatment temperature for beta-Ti alloys")
    if comp < 5:
        if temp > 500:
            return PhaseRegionResult("Ti-V", comp, temp, "Alpha + Beta", ["alpha", "beta"],
                "Near-alpha/alpha-beta region (Ti-6Al-4V at 4% V has ~5-15% beta)")
        return PhaseRegionResult("Ti-V", comp, temp, "Alpha (HCP Ti)", ["alpha"],
            "Alpha-dominant microstructure (low V content)")
    if comp < 15:
        return PhaseRegionResult("Ti-V", comp, temp, "Alpha + Beta (alpha-beta alloy)", ["alpha", "beta"],
            f"Alpha+beta field: {comp:.0f}% V — typical of Ti-6Al-4V (4%V) to Ti-3Al-8V-6Cr-4Mo region")
    return PhaseRegionResult("Ti-V", comp, temp, "Beta (BCC) + omega", ["beta", "omega"],
        "Beta-rich: metastable beta + omega phase — Ti-15V-3Cr-3Al-3Sn region; athermal omega can embrittle")


def pb_sn_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Pb-Sn binary (0–100 wt% Sn, 0–400°C) — classic solder/eutectic system."""
    if not 0 <= comp <= 100:
        raise InvalidInputError("Sn must be 0–100 wt%")
    if not 0 <= temp <= 400:
        raise InvalidInputError("Temperature must be 0–400°C")

    # Pb-Sn eutectic: 61.9 wt% Sn at 183°C
    eutectic_comp = 61.9
    eutectic_temp = 183.0
    # Liquidus: parabolic from Pb (327°C) to eutectic to Sn (232°C)
    if comp <= eutectic_comp:
        liquidus = 327 - 2.33 * comp + 0.0057 * comp**2
    else:
        liquidus = 232 + (183 - 232) * ((comp - 100) / (eutectic_comp - 100))**2

    # Alpha (Pb-rich solid solution): max ~19 wt% Sn at 183°C
    alpha_solvus = 19.2 - 0.16 * (183 - temp) if temp < 183 else 19.2
    alpha_solvus = max(alpha_solvus, 2.0)

    # Beta (Sn-rich solid solution): max ~3 wt% Pb at 183°C
    beta_boundary = 97.5 + 0.02 * (183 - temp) if temp < 183 else 97.5

    if temp >= liquidus:
        return PhaseRegionResult("Pb-Sn", comp, temp, "Liquid", ["L"],
            f"Pb-Sn solder alloy; eutectic at 61.9% Sn, 183°C (60/40 solder: Sn60Pb40)")
    if comp < alpha_solvus:
        return PhaseRegionResult("Pb-Sn", comp, temp, "Alpha (Pb-rich solid solution)", ["alpha"],
            "Pb-rich phase; soft and ductile")
    if comp > beta_boundary:
        return PhaseRegionResult("Pb-Sn", comp, temp, "Beta (Sn-rich solid solution)", ["beta"],
            "Sn-rich phase; white tin structure")
    if abs(temp - eutectic_temp) < 5 and abs(comp - eutectic_comp) < 3:
        return PhaseRegionResult("Pb-Sn", comp, temp, "Eutectic (alpha + beta lamellar)", ["alpha", "beta"],
            "Classic 60/40 solder eutectic — finest lamellar spacing, best shear strength")
    return PhaseRegionResult("Pb-Sn", comp, temp, "Alpha + Beta (two-phase)", ["alpha", "beta"],
        "Sub-eutectic two-phase region — hypoeutectic (Pb-rich) or hypereutectic (Sn-rich)")


# ---------------------------------------------------------------------------
# Additional binary phase diagram systems
# ---------------------------------------------------------------------------

def fe_si_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-Si binary (0–20 wt% Si). Silicon steels and electrical steels.
    >2% Si fully stabilises ferrite (closes gamma loop). """
    if not 0 <= comp <= 20:
        raise InvalidInputError("Si must be 0–20 wt%")
    solidus = 1480.0 - comp * 20.0
    if temp >= solidus:
        return PhaseRegionResult("Fe-Si", comp, temp, "Liquid", ["L"],
            "Fe-Si melt; solidus depressed by Si")
    if comp > 2.0:
        return PhaseRegionResult("Fe-Si", comp, temp, "Ferrite (alpha)", ["alpha"],
            ">2% Si closes the gamma loop; fully ferritic at all temperatures below solidus")
    # Low Si: gamma loop exists
    ae3 = 910.0 - 20.0 * comp
    ae1 = 723.0
    if temp > ae3:
        return PhaseRegionResult("Fe-Si", comp, temp, "Austenite (gamma)", ["gamma"])
    if temp > ae1:
        return PhaseRegionResult("Fe-Si", comp, temp, "Austenite + Ferrite", ["gamma", "alpha"])
    return PhaseRegionResult("Fe-Si", comp, temp, "Ferrite + Pearlite", ["alpha", "P"],
        "Electrical steel region; Si reduces hysteresis losses")


def fe_mn_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-Mn binary (0–30 wt% Mn). Hadfield austenitic Mn steel (12-14% Mn)."""
    if not 0 <= comp <= 30:
        raise InvalidInputError("Mn must be 0–30 wt%")
    liquidus = 1500.0 - comp * 3.0
    if temp >= liquidus:
        return PhaseRegionResult("Fe-Mn", comp, temp, "Liquid", ["L"])
    ms = 550.0 - 30.0 * comp   # Ms temperature approximation
    if comp > 12.0 and temp > max(ms, -50.0):
        return PhaseRegionResult("Fe-Mn", comp, temp, "Austenite (FCC)", ["gamma"],
            "Hadfield steel region (12-14% Mn); fully austenitic; excellent work hardening")
    if comp < 5.0 and temp < ms:
        return PhaseRegionResult("Fe-Mn", comp, temp, "Martensite", ["M"],
            "Low Mn; martensite forms on quenching")
    if 5.0 <= comp <= 12.0:
        return PhaseRegionResult("Fe-Mn", comp, temp, "Austenite + Ferrite", ["gamma", "alpha"],
            "Two-phase region; Mn stabilises austenite progressively")
    return PhaseRegionResult("Fe-Mn", comp, temp, "Ferrite", ["alpha"])


def fe_w_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-W binary (0–25 wt% W). Tool steels (M2 ~6% W)."""
    if not 0 <= comp <= 25:
        raise InvalidInputError("W must be 0–25 wt%")
    liquidus = 1535.0 + comp * 20.0
    if temp >= liquidus:
        return PhaseRegionResult("Fe-W", comp, temp, "Liquid", ["L"])
    if comp >= 20.0 and temp < 900.0:
        return PhaseRegionResult("Fe-W", comp, temp, "Mu phase + Ferrite", ["mu", "alpha"],
            "WARNING: mu-phase embrittlement above 20% W below 900°C")
    if comp > 5.0 and temp < 900.0:
        return PhaseRegionResult("Fe-W", comp, temp, "Ferrite + M6C carbide", ["alpha", "M6C"],
            "W forms M6C (Fe3W3C) carbide; key hardener in high-speed steels")
    if comp <= 5.0 and 900.0 <= temp <= 1200.0:
        return PhaseRegionResult("Fe-W", comp, temp, "Austenite (gamma)", ["gamma"],
            "W dissolves in austenite; raises A3 temperature")
    return PhaseRegionResult("Fe-W", comp, temp, "Ferrite + M6C", ["alpha", "M6C"])


def fe_v_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-V binary (0–10 wt% V). Vanadium carbide former; grain refiner."""
    if not 0 <= comp <= 10:
        raise InvalidInputError("V must be 0–10 wt%")
    liquidus = 1535.0 + comp * 50.0
    if temp >= liquidus:
        return PhaseRegionResult("Fe-V", comp, temp, "Liquid", ["L"])
    if comp > 2.0 and temp < 900.0:
        return PhaseRegionResult("Fe-V", comp, temp, "Ferrite + MC carbide (VC)", ["alpha", "VC"],
            "V is a strong carbide former; VC precipitates pin grain boundaries")
    if comp <= 1.0 and 850.0 <= temp <= 1200.0:
        return PhaseRegionResult("Fe-V", comp, temp, "Austenite (gamma)", ["gamma"],
            "V in solution; raises Ae3 slightly")
    if comp > 2.0 and temp > 900.0:
        return PhaseRegionResult("Fe-V", comp, temp, "Ferrite", ["alpha"],
            "V stabilises ferrite (closes gamma loop above ~2% V)")
    return PhaseRegionResult("Fe-V", comp, temp, "Ferrite + Pearlite", ["alpha", "P"])


def al_zn_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Al-Zn binary (0–40 wt% Zn). 7xxx series age-hardening alloys."""
    if not 0 <= comp <= 40:
        raise InvalidInputError("Zn must be 0–40 wt%")
    liquidus = 660.0 - comp * 3.5
    if temp >= liquidus:
        return PhaseRegionResult("Al-Zn", comp, temp, "Liquid", ["L"])
    # GP zones / MgZn2 precipitation window (simplified — ignores Mg)
    if 5.0 <= comp <= 10.0 and temp <= 150.0:
        return PhaseRegionResult("Al-Zn", comp, temp,
            "Alpha + MgZn2 precipitate (age hardening)", ["alpha", "MgZn2"],
            "7075 T6 peak aging window ~120°C; GP zones → eta (MgZn2)")
    if comp <= 10.0 and temp <= 200.0:
        return PhaseRegionResult("Al-Zn", comp, temp, "Alpha (Al solid solution)", ["alpha"],
            "Zn in solid solution; 7xxx alloys solution-treated above 450°C")
    if comp > 10.0:
        return PhaseRegionResult("Al-Zn", comp, temp, "Alpha + Beta (Zn-rich)", ["alpha", "beta"])
    return PhaseRegionResult("Al-Zn", comp, temp, "Alpha (Al solid solution)", ["alpha"])


def mg_al_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Mg-Al binary (0–30 wt% Al). AZ series: AZ31 (3%Al), AZ91 (9%Al)."""
    if not 0 <= comp <= 30:
        raise InvalidInputError("Al must be 0–30 wt%")
    liquidus = 650.0 - comp * 5.0
    eutectic_t = 437.0
    if temp >= liquidus:
        return PhaseRegionResult("Mg-Al", comp, temp, "Liquid", ["L"])
    if comp > 32.0:
        return PhaseRegionResult("Mg-Al", comp, temp, "Beta (Mg17Al12)", ["beta"],
            "Intermetallic Mg17Al12; brittle; detrimental to corrosion")
    if 2.0 <= comp <= 12.0 and temp < eutectic_t:
        return PhaseRegionResult("Mg-Al", comp, temp,
            "Alpha-Mg + Beta (Mg17Al12)", ["alpha_Mg", "beta"],
            "AZ91 9%Al: beta phase at grain boundaries reduces corrosion resistance; "
            "solution treat at 415°C to dissolve beta")
    if comp < 2.0:
        return PhaseRegionResult("Mg-Al", comp, temp, "Alpha-Mg (solid solution)", ["alpha_Mg"],
            "AZ31 3%Al; single-phase wrought alloy; good formability")
    return PhaseRegionResult("Mg-Al", comp, temp, "Alpha-Mg + Beta", ["alpha_Mg", "beta"])


def ni_mo_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Ni-Mo binary (0–35 wt% Mo). Hastelloy B alloys (~28% Mo)."""
    if not 0 <= comp <= 35:
        raise InvalidInputError("Mo must be 0–35 wt%")
    liquidus = 1455.0 - comp * 8.0
    if temp >= liquidus:
        return PhaseRegionResult("Ni-Mo", comp, temp, "Liquid", ["L"])
    if comp >= 15.0 and temp < 600.0:
        return PhaseRegionResult("Ni-Mo", comp, temp,
            "Gamma + Ni4Mo (ordered)", ["gamma", "Ni4Mo"],
            "WARNING: Ni4Mo ordering embrittlement; avoid 540–870°C (sensitisation range)")
    if 15.0 <= comp <= 25.0 and 300.0 <= temp <= 600.0:
        return PhaseRegionResult("Ni-Mo", comp, temp,
            "Ni4Mo ordered phase", ["Ni4Mo"],
            "Ordered FCC superstructure; long-time ageing at 540°C causes embrittlement")
    if comp <= 15.0 and temp > 300.0:
        return PhaseRegionResult("Ni-Mo", comp, temp, "Gamma (FCC)", ["gamma"],
            "Hastelloy B region; Mo in solid solution; excellent reducing acid resistance")
    return PhaseRegionResult("Ni-Mo", comp, temp, "Gamma (FCC)", ["gamma"])


def co_cr_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Co-Cr binary (0–40 wt% Cr). Stellite, biomedical implant alloys."""
    if not 0 <= comp <= 40:
        raise InvalidInputError("Cr must be 0–40 wt%")
    liquidus = 1495.0 - comp * 3.0
    if temp >= liquidus:
        return PhaseRegionResult("Co-Cr", comp, temp, "Liquid", ["L"])
    if 20.0 <= comp <= 35.0 and 600.0 <= temp <= 900.0:
        return PhaseRegionResult("Co-Cr", comp, temp,
            "Sigma phase warning", ["sigma"],
            "Stellite 6 (28%Cr): sigma risk at 700–900°C; avoid long-time exposure")
    if temp < 500.0 and comp > 20.0:
        return PhaseRegionResult("Co-Cr", comp, temp,
            "HCP Co + Cr23C6", ["hcp_Co", "Cr23C6"],
            "Low-temp: HCP Co phase + carbide precipitates; hard and wear resistant")
    if comp <= 30.0 and temp >= 500.0:
        return PhaseRegionResult("Co-Cr", comp, temp, "FCC Co (gamma)", ["gamma"],
            "High-temperature FCC; Cr in solid solution; excellent wear and corrosion resistance")
    return PhaseRegionResult("Co-Cr", comp, temp, "FCC + HCP Co", ["gamma", "hcp_Co"])


def cu_sn_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Cu-Sn binary (0–25 wt% Sn). Tin bronze; bearing and wear alloys."""
    if not 0 <= comp <= 25:
        raise InvalidInputError("Sn must be 0–25 wt%")
    liquidus = 1083.0 - comp * 12.0
    if temp >= liquidus:
        return PhaseRegionResult("Cu-Sn", comp, temp, "Liquid", ["L"])
    if comp < 8.0:
        return PhaseRegionResult("Cu-Sn", comp, temp, "Alpha (Cu solid solution)", ["alpha"],
            "90-10 bronze (10%Sn) is alpha; good corrosion resistance and ductility")
    if 8.0 <= comp <= 15.0:
        return PhaseRegionResult("Cu-Sn", comp, temp, "Alpha + Delta (Cu41Sn11)", ["alpha", "delta"],
            "Alpha+delta two-phase; harder and more wear resistant than alpha alone")
    if comp > 15.0:
        return PhaseRegionResult("Cu-Sn", comp, temp, "Alpha + Epsilon", ["alpha", "epsilon"],
            "High-Sn bronze; brittle epsilon phase; used for bell metal and cymbal alloys")
    return PhaseRegionResult("Cu-Sn", comp, temp, "Alpha", ["alpha"])


def cu_al_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Cu-Al binary (0–16 wt% Al). Aluminum bronze and NAB alloys (~9% Al)."""
    if not 0 <= comp <= 16:
        raise InvalidInputError("Al must be 0–16 wt%")
    liquidus = 1083.0 - comp * 20.0
    if temp >= liquidus:
        return PhaseRegionResult("Cu-Al", comp, temp, "Liquid", ["L"])
    if comp > 11.0 and temp < 565.0:
        return PhaseRegionResult("Cu-Al", comp, temp,
            "Gamma2 WARNING (Cu9Al4)", ["gamma2"],
            "CRITICAL: gamma2 (Cu9Al4) is brittle; avoid slow cooling >11% Al — quench to suppress")
    if 9.0 <= comp <= 11.0:
        return PhaseRegionResult("Cu-Al", comp, temp, "Alpha + Beta (CuAl)", ["alpha", "beta"],
            "NAB 9%Al: alpha+kappa phases after heat treatment; excellent marine corrosion resistance")
    if comp <= 9.0 and temp > 565.0:
        return PhaseRegionResult("Cu-Al", comp, temp, "Beta (CuAl disordered)", ["beta"],
            "Beta phase field; quench to retain beta or decompose to alpha+kappa")
    if comp <= 9.0:
        return PhaseRegionResult("Cu-Al", comp, temp, "Alpha (Cu-rich FCC)", ["alpha"],
            "NAB: quench + temper at 650°C gives alpha+kappa; superior seawater resistance")
    return PhaseRegionResult("Cu-Al", comp, temp, "Alpha + Beta", ["alpha", "beta"])


def w_c_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """W-C binary (0–8 wt% C). Cemented carbide (WC, W2C) cutting tools."""
    if not 0 <= comp <= 8:
        raise InvalidInputError("C must be 0–8 wt%")
    if comp < 2.5:
        return PhaseRegionResult("W-C", comp, temp, "W (BCC) + W2C", ["W", "W2C"],
            "Sub-stoichiometric; tungsten metal + hemi-carbide W2C (~3 wt%C)")
    if abs(comp - 3.0) < 0.5:
        return PhaseRegionResult("W-C", comp, temp, "W2C (hemi-carbide)", ["W2C"],
            "W2C stoichiometric; hexagonal; less hard than WC; used in some coatings")
    # Check stoichiometric WC first before the mixed range
    if abs(comp - 6.13) < 0.55:
        if temp > 2785.0:
            return PhaseRegionResult("W-C", comp, temp, "Liquid + WC", ["L", "WC"],
                "WC melts at 2785°C; sintered with Co binder in cemented carbide manufacture")
        return PhaseRegionResult("W-C", comp, temp, "WC (mono-carbide)", ["WC"],
            "Stoichiometric WC (6.13 wt%C); hardness HV 2400; cutting tools and wear parts")
    if 3.5 <= comp < 5.5:
        return PhaseRegionResult("W-C", comp, temp, "W2C + WC", ["W2C", "WC"],
            "Mixed carbide region; WC content increases with C")
    if comp > 6.7:
        if temp > 2600.0:
            return PhaseRegionResult("W-C", comp, temp, "Liquid + WC", ["L", "WC"])
        return PhaseRegionResult("W-C", comp, temp, "WC + Free carbon", ["WC", "C"],
            "Hypereutectic; excess graphite; avoid in cemented carbide")
    return PhaseRegionResult("W-C", comp, temp, "WC", ["WC"])


# ── NEW BINARY SYSTEMS ──────────────────────────────────────────────────────

def fe_nb_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-Nb binary (0–15 wt% Nb). HSLA/microalloying context."""
    if not 0 <= comp <= 15:
        raise InvalidInputError("Nb must be 0–15 wt%")
    liquidus = 1538.0 - comp * 12.0
    if temp >= liquidus:
        return PhaseRegionResult("Fe-Nb", comp, temp, "Liquid", ["L"])
    if comp < 0.05:
        return PhaseRegionResult("Fe-Nb", comp, temp, "Ferrite (solid solution)", ["alpha"],
            "Nb in solution; no NbC precipitates")
    if comp <= 6.2:
        if temp > 1200.0:
            return PhaseRegionResult("Fe-Nb", comp, temp, "Austenite + delta-Fe2Nb", ["gamma", "Fe2Nb"])
        if temp > 912.0:
            return PhaseRegionResult("Fe-Nb", comp, temp, "Ferrite + Fe2Nb (Laves)", ["alpha", "Fe2Nb"],
                "Nb Laves phase embrittles; avoid in HSLA; keep Nb<0.1% in steel")
        return PhaseRegionResult("Fe-Nb", comp, temp, "Ferrite + Fe2Nb", ["alpha", "Fe2Nb"])
    return PhaseRegionResult("Fe-Nb", comp, temp, "Fe2Nb (Laves) + Ferrite", ["Fe2Nb", "alpha"],
        "Laves-dominated microstructure; brittle — industrial Nb additions limited to <0.1 wt%")


def fe_ti_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Fe-Ti binary (0–20 wt% Ti). Microalloying and intermetallic context."""
    if not 0 <= comp <= 20:
        raise InvalidInputError("Ti must be 0–20 wt%")
    liquidus = 1538.0 - comp * 10.0
    if temp >= liquidus:
        return PhaseRegionResult("Fe-Ti", comp, temp, "Liquid", ["L"])
    if comp < 0.05:
        return PhaseRegionResult("Fe-Ti", comp, temp, "Ferrite", ["alpha"])
    if comp <= 10.0:
        if temp > 1085.0:
            return PhaseRegionResult("Fe-Ti", comp, temp, "Austenite + FeTi", ["gamma", "FeTi"])
        return PhaseRegionResult("Fe-Ti", comp, temp, "Ferrite + FeTi", ["alpha", "FeTi"],
            "TiC/TiN precipitates strengthen HSLA; TiC formation preferred above 1050°C")
    return PhaseRegionResult("Fe-Ti", comp, temp, "FeTi + Fe2Ti", ["FeTi", "Fe2Ti"],
        "Intermetallic-rich region; brittle; Ti addition to steel limited to <0.2 wt%")


def ni_ti_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Ni-Ti binary (0–60 wt% Ti). Nitinol shape-memory alloys."""
    if not 0 <= comp <= 60:
        raise InvalidInputError("Ti must be 0–60 wt%")
    liquidus = 1455.0 - comp * 12.0
    if temp >= liquidus:
        return PhaseRegionResult("Ni-Ti", comp, temp, "Liquid", ["L"])
    if abs(comp - 44.8) < 5.0:
        if temp > 1310.0:
            return PhaseRegionResult("Ni-Ti", comp, temp, "Liquid + NiTi (B2)", ["L", "NiTi"])
        if temp > 600.0:
            return PhaseRegionResult("Ni-Ti", comp, temp, "NiTi (B2 austenite)", ["NiTi-B2"],
                "Shape-memory austenite phase; transforms to B19' martensite on cooling below ~100°C")
        return PhaseRegionResult("Ni-Ti", comp, temp, "NiTi (B19' martensite)", ["NiTi-B19prime"],
            "Martensite phase; superelastic / shape-memory active; Ms depends on composition")
    if comp < 44.8:
        return PhaseRegionResult("Ni-Ti", comp, temp, "Ni3Ti + NiTi", ["Ni3Ti", "NiTi"],
            "Ni-rich; Ni3Ti precipitates; not shape-memory active")
    return PhaseRegionResult("Ni-Ti", comp, temp, "NiTi2 + NiTi", ["NiTi2", "NiTi"],
        "Ti-rich; NiTi2 intermetallic; brittle")


def ti_mo_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Ti-Mo binary (0–40 wt% Mo). Beta-Ti alloys (beta-C, Beta 21S)."""
    if not 0 <= comp <= 40:
        raise InvalidInputError("Mo must be 0–40 wt%")
    liquidus = 1668.0 + comp * 5.0
    beta_transus = 882.0 + comp * 19.0
    if temp >= liquidus:
        return PhaseRegionResult("Ti-Mo", comp, temp, "Liquid", ["L"])
    if comp < 4.0:
        if temp > beta_transus:
            return PhaseRegionResult("Ti-Mo", comp, temp, "Beta (BCC)", ["beta"])
        return PhaseRegionResult("Ti-Mo", comp, temp, "Alpha + Beta", ["alpha", "beta"],
            "alpha-beta alloy; Mo acts as beta-stabiliser; beta-transus ~882+19Mo°C")
    if comp >= 10.0:
        return PhaseRegionResult("Ti-Mo", comp, temp, "Beta (BCC metastable)", ["beta"],
            "Beta alloy retained; Mo > 10% stabilises beta to RT; Ti-15Mo: excellent biomedical alloy")
    return PhaseRegionResult("Ti-Mo", comp, temp, "Beta + omega", ["beta", "omega"],
        "Omega phase embrittlement risk at intermediate Mo 4–10%; ageing > 450°C triggers omega")


def al_li_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Al-Li binary (0–5 wt% Li). Al-Li aerospace alloys (2090, 2195, 8090)."""
    if not 0 <= comp <= 5:
        raise InvalidInputError("Li must be 0–5 wt%")
    liquidus = 660.0 - comp * 40.0
    solidus = 600.0 - comp * 20.0
    if temp >= liquidus:
        return PhaseRegionResult("Al-Li", comp, temp, "Liquid", ["L"])
    if temp >= solidus:
        return PhaseRegionResult("Al-Li", comp, temp, "Liquid + Alpha(Al)", ["L", "alpha-Al"])
    if comp <= 1.5:
        return PhaseRegionResult("Al-Li", comp, temp, "Alpha(Al) solid solution", ["alpha-Al"],
            "Li in solid solution; density reduced ~3% per 1 wt% Li")
    if comp <= 4.0:
        if temp > 200.0:
            return PhaseRegionResult("Al-Li", comp, temp, "Alpha(Al) + delta' (Al3Li, metastable)", ["alpha-Al", "Al3Li-prime"],
                "delta' (L1_2 ordered) coherent precipitate; primary strengthening phase in Al-Li alloys")
        return PhaseRegionResult("Al-Li", comp, temp, "Alpha(Al) + delta (AlLi)", ["alpha-Al", "AlLi"],
            "Equilibrium delta AlLi phase; over-ageing; reduces strength; optimal T6 avoids this")
    return PhaseRegionResult("Al-Li", comp, temp, "AlLi + Alpha(Al)", ["AlLi", "alpha-Al"],
        "Li-rich composition; not industrially useful; AlLi eutectic at 4.7 wt% Li, 600°C")


def cu_be_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Cu-Be binary (0–4 wt% Be). Beryllium copper alloys (C17200, C17500)."""
    if not 0 <= comp <= 4:
        raise InvalidInputError("Be must be 0–4 wt%")
    liquidus = 1083.0 - comp * 80.0
    if temp >= liquidus:
        return PhaseRegionResult("Cu-Be", comp, temp, "Liquid", ["L"])
    solvus = 350.0 + comp * 160.0
    if comp <= 1.0:
        return PhaseRegionResult("Cu-Be", comp, temp, "Alpha (Cu-Be ss)", ["alpha"],
            "Solution-treated condition; age to form gamma' precipitates for peak hardness")
    if temp > solvus:
        return PhaseRegionResult("Cu-Be", comp, temp, "Alpha (Cu-Be ss)", ["alpha"],
            "Supersaturated solid solution; solution treat at 800°C, quench, age 315°C/3h")
    if comp <= 2.1:
        return PhaseRegionResult("Cu-Be", comp, temp, "Alpha + gamma' (Be4Cu precipitate)", ["alpha", "gamma-prime"],
            "Peak-aged condition (C17200, C17500); UTS 1380 MPa; highest strength Cu alloy; TOXIC DUST")
    return PhaseRegionResult("Cu-Be", comp, temp, "Alpha + gamma (CuBe intermetallic)", ["alpha", "gamma"],
        "Two-phase + intermetallic; over-aged; Be >2.1% industrially unusual; Be dust: SEVERE health hazard")


def al_mn_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Al-Mn binary (0–6 wt% Mn). 3xxx series alloys."""
    if not 0 <= comp <= 6:
        raise InvalidInputError("Mn must be 0–6 wt%")
    liquidus = 660.0 - comp * 7.0
    if temp >= liquidus:
        return PhaseRegionResult("Al-Mn", comp, temp, "Liquid", ["L"])
    solvus_alpha = 1.5 - comp * 0.1
    if comp <= 1.82:
        if temp > 600.0:
            return PhaseRegionResult("Al-Mn", comp, temp, "Alpha(Al) solid solution", ["alpha-Al"],
                "3003 / 3004 range; Mn in solution inhibits recrystallisation; corrosion-resistant")
        return PhaseRegionResult("Al-Mn", comp, temp, "Alpha(Al) + Al6Mn dispersoids", ["alpha-Al", "Al6Mn"],
            "Dispersoids pin grain boundaries; 3xxx non-heat-treatable; moderate strength")
    return PhaseRegionResult("Al-Mn", comp, temp, "Al6Mn + Alpha(Al)", ["Al6Mn", "alpha-Al"],
        "Mn-rich; Al6Mn eutectic; commercial alloys limited to ~1.5 wt% Mn due to coarse dispersoids")


def ni_fe_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Ni-Fe binary (0–100 wt% Ni). Invar, Permalloy, Kovar base systems."""
    if not 0 <= comp <= 100:
        raise InvalidInputError("Ni must be 0–100 wt%")
    # Liquidus approximately linear between Fe (1538°C) and Ni (1455°C)
    liquidus = 1538.0 - comp * 0.83
    if temp >= liquidus:
        return PhaseRegionResult("Ni-Fe", comp, temp, "Liquid", ["L"])
    if comp < 5.0:
        return PhaseRegionResult("Ni-Fe", comp, temp, "Ferrite (BCC Fe-Ni)", ["alpha"])
    if comp < 30.0:
        if temp > 500.0:
            return PhaseRegionResult("Ni-Fe", comp, temp, "Austenite (FCC)", ["gamma"],
                "Austenitic Fe-Ni; ordered FeNi3 forms below ~500°C in Ni-rich end")
        return PhaseRegionResult("Ni-Fe", comp, temp, "Austenite + FeNi3 (ordered)", ["gamma", "FeNi3"])
    if abs(comp - 36.0) < 4.0:
        return PhaseRegionResult("Ni-Fe", comp, temp, "Austenite (FCC) — INVAR", ["gamma"],
            "INVAR composition (~36% Ni); near-zero thermal expansion 0–200°C; precision instruments, LNG tanks")
    if abs(comp - 45.0) < 5.0:
        return PhaseRegionResult("Ni-Fe", comp, temp, "Austenite — Permalloy range", ["gamma"],
            "High magnetic permeability (Permalloy ~78%Ni, Hymu ~50%Ni); transformer cores, magnetic shields")
    return PhaseRegionResult("Ni-Fe", comp, temp, "Austenite (FCC Ni-rich)", ["gamma"],
        "Ni-rich; fully austenitic; base for Incoloy 800 / Alloy 20 compositions")


def zr_nb_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Zr-Nb binary (0–25 wt% Nb). Nuclear cladding alloys (ZIRLO, E110)."""
    if not 0 <= comp <= 25:
        raise InvalidInputError("Nb must be 0–25 wt%")
    liquidus = 1855.0 - comp * 10.0
    beta_transus = 862.0 + comp * 8.0
    if temp >= liquidus:
        return PhaseRegionResult("Zr-Nb", comp, temp, "Liquid", ["L"])
    if temp > beta_transus:
        return PhaseRegionResult("Zr-Nb", comp, temp, "Beta (BCC)", ["beta-Zr"])
    if comp <= 0.5:
        return PhaseRegionResult("Zr-Nb", comp, temp, "Alpha-Zr (HCP)", ["alpha-Zr"],
            "Zircaloy range; Nb in solid solution improves corrosion resistance")
    if comp <= 2.5:
        return PhaseRegionResult("Zr-Nb", comp, temp, "Alpha-Zr + Beta-Nb precipitates", ["alpha-Zr", "beta-Nb"],
            "ZIRLO (Zr-1Nb-1Sn), E110 (Zr-1Nb): nuclear fuel cladding alloys; Nb-rich beta precipitates improve corrosion")
    return PhaseRegionResult("Zr-Nb", comp, temp, "Alpha-Zr + Beta-Zr", ["alpha-Zr", "beta-Zr"],
        "Two-phase alpha+beta; Nb > 2.5% stabilises beta; not used for nuclear cladding")


def mg_zr_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Mg-Zr binary (0–1.5 wt% Zr). Grain refiner in Mg alloys (WE43, ZK60)."""
    if not 0 <= comp <= 1.5:
        raise InvalidInputError("Zr must be 0–1.5 wt%")
    liquidus = 650.0 - comp * 15.0
    if temp >= liquidus:
        return PhaseRegionResult("Mg-Zr", comp, temp, "Liquid", ["L"])
    if comp <= 0.6:
        return PhaseRegionResult("Mg-Zr", comp, temp, "Alpha-Mg (HCP)", ["alpha-Mg"],
            "Zr in solid solution; maximum solubility ~0.6 wt% at 654°C; primary grain refiner role")
    return PhaseRegionResult("Mg-Zr", comp, temp, "Alpha-Mg + Zr particles", ["alpha-Mg", "Zr"],
        "Excess Zr particles act as potent grain nuclei; Zr most effective Mg grain refiner; incompatible with Al/Si/Mn")


def co_ni_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Co-Ni binary (0–100 wt% Ni). Cobalt superalloy base."""
    if not 0 <= comp <= 100:
        raise InvalidInputError("Ni must be 0–100 wt%")
    liquidus = 1495.0 + (100.0 - comp) * 0.0  # near-ideal; Co melts 1495, Ni 1455
    liquidus = 1495.0 - comp * 0.40
    if temp >= liquidus:
        return PhaseRegionResult("Co-Ni", comp, temp, "Liquid", ["L"])
    fcc_hcp_transus = 422.0 - comp * 2.0
    if temp > fcc_hcp_transus:
        return PhaseRegionResult("Co-Ni", comp, temp, "FCC (gamma)", ["gamma"],
            "FCC stable at elevated T; Ni stabilises FCC to RT; base for Haynes 25 / Stellite compositions")
    if comp < 35.0:
        return PhaseRegionResult("Co-Ni", comp, temp, "HCP (epsilon-Co) + FCC", ["epsilon", "gamma"],
            "Co-rich; HCP epsilon forms below ~422°C in pure Co; stacking faults; room temp metastable FCC common")
    return PhaseRegionResult("Co-Ni", comp, temp, "FCC (gamma) stable", ["gamma"],
        "Ni > 35%: FCC stabilised to RT; no HCP transformation; Haynes 25 uses ~10% Ni for FCC stability")


def al_fe_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Al-Fe binary (0–20 wt% Fe). Al casting alloys, hot-dip coatings."""
    if not 0 <= comp <= 20:
        raise InvalidInputError("Fe must be 0–20 wt%")
    liquidus = 660.0 + comp * 30.0
    if temp >= liquidus:
        return PhaseRegionResult("Al-Fe", comp, temp, "Liquid", ["L"])
    if comp < 0.05:
        return PhaseRegionResult("Al-Fe", comp, temp, "Alpha(Al)", ["alpha-Al"])
    if comp <= 1.8:
        return PhaseRegionResult("Al-Fe", comp, temp, "Alpha(Al) + Al3Fe (beta)", ["alpha-Al", "Al3Fe"],
            "Fe impurity in Al; needle-like Al3Fe (beta) reduces ductility; keep Fe <0.2% in structural Al")
    if comp <= 5.5:
        return PhaseRegionResult("Al-Fe", comp, temp, "Alpha(Al) + Al13Fe4 + FeAl3", ["alpha-Al", "Al13Fe4"],
            "Aluminide particles; Aluminized coatings (Galvalume) use ~55% Al-Zn-Si on steel")
    return PhaseRegionResult("Al-Fe", comp, temp, "FeAl3 + FeAl intermetallics", ["FeAl3", "FeAl"],
        "Fe-Al intermetallics; brittle; Al-Fe reaction coatings on steel at >670°C form this layer")


def si_c_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Si-C binary (0–30 wt% C). Silicon carbide ceramics and composites."""
    if not 0 <= comp <= 30:
        raise InvalidInputError("C must be 0–30 wt%")
    if comp < 1.0:
        if temp > 1414.0:
            return PhaseRegionResult("Si-C", comp, temp, "Liquid Si", ["L-Si"])
        return PhaseRegionResult("Si-C", comp, temp, "Silicon (crystalline)", ["Si"],
            "Pure Si; no SiC; semiconductor / solar applications")
    stoich_wt = 100.0 * 12.01 / (28.09 + 12.01)  # ~29.95 wt% C = stoichiometric SiC
    if abs(comp - 29.95) < 5.0:
        if temp > 2545.0:
            return PhaseRegionResult("Si-C", comp, temp, "Liquid + SiC", ["L", "SiC"])
        return PhaseRegionResult("Si-C", comp, temp, "SiC (beta or alpha)", ["SiC"],
            "Stoichiometric SiC; beta-SiC cubic stable <2100°C; alpha-SiC hexagonal >2100°C; E=415 GPa; Hv=2500")
    if comp < 29.95:
        return PhaseRegionResult("Si-C", comp, temp, "Si + SiC", ["Si", "SiC"],
            "Si-rich SiC composite; reaction-bonded SiC uses Si matrix; Sic/Si armor plates")
    return PhaseRegionResult("Si-C", comp, temp, "SiC + C (graphite)", ["SiC", "C"],
        "C-rich; excess graphite in matrix; SiC-C composites for brake discs and reentry shields")


def ni_cu_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Ni-Cu binary (0–100 wt% Cu). Monel alloys (400, K-500)."""
    if not 0 <= comp <= 100:
        raise InvalidInputError("Cu must be 0–100 wt%")
    liquidus = 1455.0 - comp * 4.04
    solidus = liquidus - 15.0 - comp * 0.05
    if temp >= liquidus:
        return PhaseRegionResult("Ni-Cu", comp, temp, "Liquid", ["L"])
    if temp >= solidus:
        return PhaseRegionResult("Ni-Cu", comp, temp, "Liquid + FCC solid solution", ["L", "ss"])
    if abs(comp - 68.0) < 10.0:
        return PhaseRegionResult("Ni-Cu", comp, temp, "FCC solid solution — MONEL", ["FCC-ss"],
            "Monel 400 (~30Ni-67Cu); excellent corrosion resistance in seawater and HF acid; "
            "Monel K-500 adds Al+Ti for precipitation hardening; UTS 690 MPa")
    return PhaseRegionResult("Ni-Cu", comp, temp, "FCC solid solution (complete miscibility)", ["FCC-ss"],
        "Ni-Cu isomorphous system; complete solid solubility; corrosion-resistant across full range")


def zr_sn_phase_region(comp: float, temp: float) -> PhaseRegionResult:
    """Zr-Sn binary (0–5 wt% Sn). Zircaloy-2 and Zircaloy-4 nuclear alloys."""
    if not 0 <= comp <= 5:
        raise InvalidInputError("Sn must be 0–5 wt%")
    liquidus = 1855.0 - comp * 60.0
    beta_transus = 862.0 - comp * 10.0
    if temp >= liquidus:
        return PhaseRegionResult("Zr-Sn", comp, temp, "Liquid", ["L"])
    if temp > beta_transus:
        return PhaseRegionResult("Zr-Sn", comp, temp, "Beta-Zr (BCC)", ["beta-Zr"],
            "Beta phase; Sn in solid solution; homogenised before Zircaloy tube fabrication")
    if comp <= 2.0:
        return PhaseRegionResult("Zr-Sn", comp, temp, "Alpha-Zr (HCP) + Zr4Sn precipitates", ["alpha-Zr", "Zr4Sn"],
            "Zircaloy-2 (1.5Sn-0.15Fe-0.1Cr-0.05Ni) / Zircaloy-4 (1.5Sn-0.2Fe-0.1Cr): "
            "nuclear fuel cladding; low neutron absorption cross-section 0.18 barn; "
            "Sn improves creep strength and reduces H uptake")
    return PhaseRegionResult("Zr-Sn", comp, temp, "Alpha-Zr + Zr4Sn", ["alpha-Zr", "Zr4Sn"],
        "Sn-rich Zr; above 2% Sn: coarser precipitates reduce corrosion performance; not used in nuclear")


# ── TERNARY SYSTEMS ──────────────────────────────────────────────────────────

def fe_cr_c_ternary(cr: float, c: float, temp: float) -> PhaseRegionResult:
    """Fe-Cr-C ternary pseudo-section (0–30 wt% Cr, 0–2 wt% C). Stainless/tool steels."""
    if not 0 <= cr <= 30:
        raise InvalidInputError("Cr must be 0–30 wt%")
    if not 0 <= c <= 2.0:
        raise InvalidInputError("C must be 0–2 wt%")
    composition = f"Fe-{cr}Cr-{c}C"
    # Simplified pseudo-section logic
    cr_carbide_stability = cr * 0.06 + c * 30.0  # Empirical carbide factor
    if temp > 1450.0:
        return PhaseRegionResult("Fe-Cr-C", c, temp, "Liquid", ["L"],
            f"Composition: {composition}")
    if cr >= 11.5 and c <= 0.1:
        if temp > 1050.0:
            return PhaseRegionResult("Fe-Cr-C", c, temp, "Austenite (gamma)", ["gamma"],
                f"Stainless steel range; {composition}; PREN = Cr + 3.3Mo + 16N")
        return PhaseRegionResult("Fe-Cr-C", c, temp, "Ferrite (alpha) + M23C6", ["alpha", "M23C6"],
            f"Sensitisation risk; M23C6 precipitates at 550–850°C; {composition}")
    if c > 0.6 and cr >= 10.0:
        return PhaseRegionResult("Fe-Cr-C", c, temp, "Ledeburite + M7C3 carbides", ["gamma", "M7C3"],
            f"High-Cr tool/white cast iron range; {composition}; M7C3 hard (1500 HV)")
    if temp > 727.0:
        return PhaseRegionResult("Fe-Cr-C", c, temp, "Austenite + M23C6", ["gamma", "M23C6"],
            f"{composition}; Cr23C6 stable in austenite above 650°C")
    return PhaseRegionResult("Fe-Cr-C", c, temp, "Ferrite + M23C6 + M3C", ["alpha", "M23C6", "M3C"],
        f"{composition}; complex carbide mixture; tempered tool steel microstructure")


def ni_cr_al_ternary(cr: float, al: float, temp: float) -> PhaseRegionResult:
    """Ni-Cr-Al ternary pseudo-section (0–25 wt% Cr, 0–15 wt% Al). Superalloy basis."""
    if not 0 <= cr <= 25:
        raise InvalidInputError("Cr must be 0–25 wt%")
    if not 0 <= al <= 15:
        raise InvalidInputError("Al must be 0–15 wt%")
    composition = f"Ni-{cr}Cr-{al}Al"
    gamma_prime_solvus = 1150.0 + al * 15.0 - cr * 2.0
    if temp > 1400.0:
        return PhaseRegionResult("Ni-Cr-Al", al, temp, "Liquid", ["L"], f"{composition}")
    if al >= 5.0 and temp < gamma_prime_solvus:
        vol_frac = min(0.7, al * 0.05)
        return PhaseRegionResult("Ni-Cr-Al", al, temp, "gamma + gamma' (Ni3Al)", ["gamma", "gamma-prime"],
            f"{composition}; gamma' vol. frac. ~{vol_frac:.0%}; gamma' solvus ~{gamma_prime_solvus:.0f}°C; "
            f"gamma' coherent precipitate; primary hardener in IN718, Waspaloy, Rene 41")
    if cr >= 15.0 and al < 5.0:
        return PhaseRegionResult("Ni-Cr-Al", al, temp, "gamma + alpha-Cr", ["gamma", "alpha-Cr"],
            f"{composition}; Cr-rich sigma/alpha precipitates; oxidation-resistant but embrittling above 25% Cr")
    if al >= 8.0 and cr < 10.0:
        return PhaseRegionResult("Ni-Cr-Al", al, temp, "gamma + beta (NiAl)", ["gamma", "beta-NiAl"],
            f"{composition}; beta-NiAl in high-Al compositions; bond coat basis (MCrAlY alloys); Al2O3 scale former")
    return PhaseRegionResult("Ni-Cr-Al", al, temp, "gamma (FCC solid solution)", ["gamma"],
        f"{composition}; single-phase austenite; typical solid-solution superalloy base")


def al_si_mg_ternary(si: float, mg: float, temp: float) -> PhaseRegionResult:
    """Al-Si-Mg ternary pseudo-section (0–13 wt% Si, 0–5 wt% Mg). 6xxx / cast alloys."""
    if not 0 <= si <= 13:
        raise InvalidInputError("Si must be 0–13 wt%")
    if not 0 <= mg <= 5:
        raise InvalidInputError("Mg must be 0–5 wt%")
    composition = f"Al-{si}Si-{mg}Mg"
    liquidus = 660.0 - si * 8.5 - mg * 5.0
    if temp >= liquidus:
        return PhaseRegionResult("Al-Si-Mg", si, temp, "Liquid", ["L"], f"{composition}")
    mg2si_solvus = 200.0 + mg * 40.0 + si * 5.0
    if mg >= 0.3 and si >= 0.3 and temp < mg2si_solvus:
        return PhaseRegionResult("Al-Si-Mg", si, temp, "Alpha(Al) + Mg2Si (beta'')", ["alpha-Al", "Mg2Si"],
            f"{composition}; Mg2Si precipitation hardening; 6061/6082 basis; peak T6 at 175°C/8h; "
            f"beta'' → beta' → beta on over-ageing; UTS up to 310 MPa")
    if si > 11.0:
        return PhaseRegionResult("Al-Si-Mg", si, temp, "Alpha(Al) + Si eutectic", ["alpha-Al", "Si"],
            f"{composition}; hyper/near-eutectic; A380/A356 casting alloy range; Si eutectic morphology "
            f"modified by 150 ppm Sr or Na addition")
    return PhaseRegionResult("Al-Si-Mg", si, temp, "Alpha(Al) solid solution", ["alpha-Al"],
        f"{composition}; solution-treated 6xxx/casting; quench and age for Mg2Si strengthening")


def ti_al_v_ternary(al: float, v: float, temp: float) -> PhaseRegionResult:
    """Ti-Al-V ternary pseudo-section (0–10 wt% Al, 0–15 wt% V). Ti-6Al-4V centrepiece."""
    if not 0 <= al <= 10:
        raise InvalidInputError("Al must be 0–10 wt%")
    if not 0 <= v <= 15:
        raise InvalidInputError("V must be 0–15 wt%")
    composition = f"Ti-{al}Al-{v}V"
    # Beta transus: 882 + 4.5*Al - 2.6*V (approximate)
    beta_transus = 882.0 + 4.5 * al - 2.6 * v
    liquidus = 1668.0 - al * 20.0 + v * 3.0
    if temp >= liquidus:
        return PhaseRegionResult("Ti-Al-V", al, temp, "Liquid", ["L"], f"{composition}")
    if temp > beta_transus:
        return PhaseRegionResult("Ti-Al-V", al, temp, "Beta (BCC)", ["beta"],
            f"{composition}; beta-transus ~{beta_transus:.0f}°C; single-phase beta above transus")
    if abs(al - 6.0) < 1.5 and abs(v - 4.0) < 1.5:
        return PhaseRegionResult("Ti-Al-V", al, temp, "Alpha + Beta (Ti-6Al-4V)", ["alpha", "beta"],
            f"Ti-6Al-4V (Grade 5); most widely used Ti alloy; alpha:beta ~9:1 vol; "
            f"UTS 950 MPa; density 4.43 g/cm³; aerospace, medical implants, pressure vessels")
    if v > 8.0:
        return PhaseRegionResult("Ti-Al-V", al, temp, "Beta-rich (Ti-beta)", ["beta", "alpha"],
            f"{composition}; beta-stabilised; Ti-6246 / Beta-C range; high strength after ageing")
    return PhaseRegionResult("Ti-Al-V", al, temp, "Alpha + Beta", ["alpha", "beta"],
        f"{composition}; alpha-beta alloy; Al raises beta-transus, V lowers it")


def fe_ni_cr_ternary(ni: float, cr: float, temp: float) -> PhaseRegionResult:
    """Fe-Ni-Cr ternary (extended Schaeffler pseudo-section, 0–35 wt% Ni, 0–35 wt% Cr)."""
    if not 0 <= ni <= 35:
        raise InvalidInputError("Ni must be 0–35 wt%")
    if not 0 <= cr <= 35:
        raise InvalidInputError("Cr must be 0–35 wt%")
    composition = f"Fe-{ni}Ni-{cr}Cr"
    # Simplified temperature-dependent Schaeffler-style prediction
    cr_eq = cr + 1.0  # simplified (no Mo/Si/Nb in this binary representation)
    ni_eq = ni + 0.0
    if temp > 1450.0:
        return PhaseRegionResult("Fe-Ni-Cr", ni, temp, "Liquid", ["L"], f"{composition}")
    if ni_eq > 12.0 and cr_eq > 15.0:
        sigma_risk = cr > 22.0 and temp < 875.0
        note = (f"{composition}; austenitic stainless steel range; " +
                ("SIGMA PHASE RISK at this temperature — embrittlement 540–875°C" if sigma_risk else
                 "stable austenite; corrosion-resistant"))
        return PhaseRegionResult("Fe-Ni-Cr", ni, temp, "Austenite (gamma)", ["gamma"], note)
    if cr_eq > ni_eq * 1.5:
        return PhaseRegionResult("Fe-Ni-Cr", ni, temp, "Ferrite (alpha) dominant", ["alpha"],
            f"{composition}; ferritic SS range (409, 430); BCC structure; limited ductility at low temp")
    if ni_eq > 6.0:
        return PhaseRegionResult("Fe-Ni-Cr", ni, temp, "Austenite + Ferrite (duplex)", ["gamma", "alpha"],
            f"{composition}; duplex SS territory; 2205=22Cr5Ni; high strength, SCC-resistant")
    return PhaseRegionResult("Fe-Ni-Cr", ni, temp, "Ferrite + Martensite", ["alpha", "alpha-prime"],
        f"{composition}; martensitic SS range (410, 420); hardened on quenching")


def cu_zn_sn_ternary(zn: float, sn: float, temp: float) -> PhaseRegionResult:
    """Cu-Zn-Sn ternary pseudo-section. Gunmetal / admiralty bronzes."""
    if not 0 <= zn <= 40:
        raise InvalidInputError("Zn must be 0–40 wt%")
    if not 0 <= sn <= 12:
        raise InvalidInputError("Sn must be 0–12 wt%")
    composition = f"Cu-{zn}Zn-{sn}Sn"
    liquidus = 1083.0 - zn * 5.0 - sn * 8.0
    if temp >= liquidus:
        return PhaseRegionResult("Cu-Zn-Sn", zn, temp, "Liquid", ["L"], f"{composition}")
    if zn < 15.0 and sn < 3.0:
        return PhaseRegionResult("Cu-Zn-Sn", zn, temp, "Alpha (FCC Cu ss)", ["alpha"],
            f"{composition}; red brass / gunmetal base; Cu-10Sn (C90700) casting alloy: UTS 240 MPa")
    if zn >= 25.0 and zn <= 35.0 and sn <= 2.0:
        return PhaseRegionResult("Cu-Zn-Sn", zn, temp, "Alpha + Beta", ["alpha", "beta"],
            f"{composition}; naval brass range (Cu-40Zn-1Sn); dezincification-resistant")
    if sn >= 4.0 and zn < 10.0:
        return PhaseRegionResult("Cu-Zn-Sn", zn, temp, "Alpha + Cu3Sn (epsilon) precipitates", ["alpha", "Cu3Sn"],
            f"{composition}; tin bronze; delta Cu31Sn8 at Sn>8%; Admiralty metal at ~70Cu-29Zn-1Sn")
    return PhaseRegionResult("Cu-Zn-Sn", zn, temp, "Alpha + Beta + Cu3Sn", ["alpha", "beta", "Cu3Sn"],
        f"{composition}; complex three-phase; gunmetal alloys: excellent castability, marine hardware")


def mg_al_zn_ternary(al: float, zn: float, temp: float) -> PhaseRegionResult:
    """Mg-Al-Zn ternary pseudo-section (0–12 wt% Al, 0–8 wt% Zn). AZ series alloys."""
    if not 0 <= al <= 12:
        raise InvalidInputError("Al must be 0–12 wt%")
    if not 0 <= zn <= 8:
        raise InvalidInputError("Zn must be 0–8 wt%")
    composition = f"Mg-{al}Al-{zn}Zn"
    liquidus = 650.0 - al * 8.0 - zn * 5.0
    if temp >= liquidus:
        return PhaseRegionResult("Mg-Al-Zn", al, temp, "Liquid", ["L"], f"{composition}")
    beta_solvus = 100.0 + al * 30.0 + zn * 5.0
    if al > 2.0 and temp < beta_solvus:
        return PhaseRegionResult("Mg-Al-Zn", al, temp, "Alpha-Mg + Mg17Al12 (beta)", ["alpha-Mg", "Mg17Al12"],
            f"{composition}; AZ alloy range; AZ31=3Al1Zn, AZ91=9Al1Zn; Mg17Al12 precipitates "
            f"strengthen but reduce corrosion resistance; T6 treatment dissolves beta")
    if al < 2.0 and zn > 3.0:
        return PhaseRegionResult("Mg-Al-Zn", al, temp, "Alpha-Mg + MgZn (tau phase)", ["alpha-Mg", "MgZn"],
            f"{composition}; Zn-dominant; ZK60 base composition (with Zr); high-strength wrought alloy")
    return PhaseRegionResult("Mg-Al-Zn", al, temp, "Alpha-Mg solid solution", ["alpha-Mg"],
        f"{composition}; solution-treated; heat-treatable range; low density 1.78 g/cm³")


def fe_cr_mo_ternary(cr: float, mo: float, temp: float) -> PhaseRegionResult:
    """Fe-Cr-Mo ternary pseudo-section (0–30 wt% Cr, 0–10 wt% Mo). Ferritic SS and Cr-Mo steels."""
    if not 0 <= cr <= 30:
        raise InvalidInputError("Cr must be 0–30 wt%")
    if not 0 <= mo <= 10:
        raise InvalidInputError("Mo must be 0–10 wt%")
    composition = f"Fe-{cr}Cr-{mo}Mo"
    liquidus = 1538.0 - cr * 3.0 - mo * 10.0
    if temp >= liquidus:
        return PhaseRegionResult("Fe-Cr-Mo", cr, temp, "Liquid", ["L"], f"{composition}")
    sigma_susceptibility = cr > 20.0 and mo > 2.0
    chi_susceptibility = mo > 4.0
    if temp > 1050.0:
        return PhaseRegionResult("Fe-Cr-Mo", cr, temp, "Ferrite (delta/alpha) + Austenite", ["alpha", "gamma"],
            f"{composition}; solution-annealed; single or duplex phase depending on Creq/Nieq balance")
    if temp < 900.0 and sigma_susceptibility:
        return PhaseRegionResult("Fe-Cr-Mo", cr, temp, "Ferrite + Sigma phase", ["alpha", "sigma"],
            f"{composition}; SIGMA PHASE: Cr-Mo rich intermetallic; brittle; forms 600–900°C; "
            f"embrittles 25Cr-Mo steels; dissolution requires >1050°C anneal. Mo accelerates sigma!")
    if temp < 800.0 and chi_susceptibility:
        return PhaseRegionResult("Fe-Cr-Mo", cr, temp, "Ferrite + Chi phase (Fe36Cr12Mo10)", ["alpha", "chi"],
            f"{composition}; Chi phase: Mo-rich intermetallic; forms 700–800°C alongside sigma; "
            f"highly embrittling; Mo>4% in 2507 super-duplex requires controlled cooling")
    if cr >= 11.5:
        return PhaseRegionResult("Fe-Cr-Mo", cr, temp, "Ferrite (ferritic SS)", ["alpha"],
            f"{composition}; ferritic stainless range; Mo improves pitting resistance; "
            f"PREN = Cr + 3.3×Mo = {cr + 3.3*mo:.1f}; 444 (18Cr-2Mo), 317LM (20Cr-4.5Mo)")
    return PhaseRegionResult("Fe-Cr-Mo", cr, temp, "Ferrite + M23C6 + M6C", ["alpha", "M23C6", "M6C"],
        f"{composition}; Cr-Mo low-alloy steel range (P11, P22, P91); M23C6 forms on tempering; "
        f"Mo in M6C provides creep strength; typical heat treatment: N+T at 700–760°C")


# Dispatcher for all systems
_SYSTEMS = {
    "fe_c":     fe_c_phase_region,
    "fe_cr":    fe_cr_phase_region,
    "fe_ni":    fe_ni_phase_region,
    "fe_mo":    fe_mo_phase_region,
    "al_cu":    al_cu_phase_region,
    "al_si":    al_si_phase_region,
    "al_mg":    al_mg_phase_region,
    "ti_al":    ti_al_phase_region,
    "ti_v":     ti_v_phase_region,
    "ni_cr":    ni_cr_phase_region,
    "ni_al":    ni_al_phase_region,
    "cu_zn":    cu_zn_phase_region,
    "cu_ni":    cu_ni_phase_region,
    "fe_cr_ni": fe_cr_ni_simplified,
    "pb_sn":    pb_sn_phase_region,
    # Batch 2 binary systems
    "fe_si":    fe_si_phase_region,
    "fe_mn":    fe_mn_phase_region,
    "fe_w":     fe_w_phase_region,
    "fe_v":     fe_v_phase_region,
    "al_zn":    al_zn_phase_region,
    "mg_al":    mg_al_phase_region,
    "ni_mo":    ni_mo_phase_region,
    "co_cr":    co_cr_phase_region,
    "cu_sn":    cu_sn_phase_region,
    "cu_al":    cu_al_phase_region,
    "w_c":      w_c_phase_region,
    # Batch 3 binary systems
    "fe_nb":    fe_nb_phase_region,
    "fe_ti":    fe_ti_phase_region,
    "ni_ti":    ni_ti_phase_region,
    "ti_mo":    ti_mo_phase_region,
    "al_li":    al_li_phase_region,
    "cu_be":    cu_be_phase_region,
    "al_mn":    al_mn_phase_region,
    "ni_fe":    ni_fe_phase_region,
    "zr_nb":    zr_nb_phase_region,
    "mg_zr":    mg_zr_phase_region,
    "co_ni":    co_ni_phase_region,
    "al_fe":    al_fe_phase_region,
    "si_c":     si_c_phase_region,
    "ni_cu":    ni_cu_phase_region,
    "zr_sn":    zr_sn_phase_region,
    # Ternary systems (3-component)
    "fe_cr_c":      fe_cr_c_ternary,
    "ni_cr_al":     ni_cr_al_ternary,
    "al_si_mg":     al_si_mg_ternary,
    "ti_al_v":      ti_al_v_ternary,
    "fe_ni_cr":     fe_ni_cr_ternary,
    "cu_zn_sn":     cu_zn_sn_ternary,
    "mg_al_zn":     mg_al_zn_ternary,
    "fe_cr_mo":     fe_cr_mo_ternary,
}

# Public mapping of supported binary systems
BINARY_SYSTEMS: dict = _SYSTEMS


TERNARY_SYSTEMS = {
    "fe_cr_c", "ni_cr_al", "al_si_mg", "ti_al_v",
    "fe_ni_cr", "cu_zn_sn", "mg_al_zn", "fe_cr_mo",
}


def query_phase_diagram(system: str, composition,
                        temperature_c: float) -> PhaseRegionResult:
    """
    Query any supported phase diagram.

    For binary systems: composition is a float (wt% of the second element).
    For ternary systems: composition is a (comp_a, comp_b) tuple or list.
    """
    key = system.lower()
    fn = _SYSTEMS.get(key)
    if fn is None:
        raise InvalidInputError(
            f"Unknown system '{system}'. Available: {list(_SYSTEMS)}")
    if key in TERNARY_SYSTEMS:
        if not isinstance(composition, (tuple, list)) or len(composition) != 2:
            raise InvalidInputError(
                f"Ternary system '{system}' requires composition=(a_wt%, b_wt%)"
            )
        return fn(float(composition[0]), float(composition[1]), temperature_c)
    # binary path: composition must be scalar
    if isinstance(composition, (tuple, list)):
        raise InvalidInputError(
            f"Binary system '{system}' requires a scalar composition (wt%)"
        )
    return fn(float(composition), temperature_c)


def schaeffler_prediction(
    Cr: float, Ni: float, Mo: float = 0, Mn: float = 0,
    Si: float = 0, Nb: float = 0, C: float = 0, N: float = 0,
) -> SchaefflerResult:
    """Schaeffler constitution diagram (Hull 1973 FN regression)."""
    # Schaeffler equivalents (1949, with N contribution)
    cr_eq = Cr + Mo + 1.5 * Si + 0.5 * Nb
    ni_eq = Ni + 30 * C + 30 * N + 0.5 * Mn

    # Hull (1973) linear FN regression — valid for Cr_eq 17-28, Ni_eq 5-18
    fn = max(0.0, 3.0 * (cr_eq - ni_eq) - 8.7)

    if fn < 3:
        struct = "Fully austenitic (A mode)"
    elif fn < 20:
        struct = f"Austenite + Ferrite ({fn:.0f} FN, AF mode)"
    elif fn < 50:
        struct = f"Ferrite + Austenite ({fn:.0f} FN, FA mode)"
    else:
        struct = f"Primarily ferritic ({fn:.0f} FN, F mode)"

    notes = ""
    if fn < 3:
        notes = "Risk of hot cracking — consider higher-ferrite filler"
    elif 5 <= fn <= 15:
        notes = "Optimal range for solidification crack resistance"

    return SchaefflerResult(
        cr_eq=round(cr_eq, 2), ni_eq=round(ni_eq, 2),
        microstructure=struct, ferrite_number=round(fn, 1), notes=notes)
