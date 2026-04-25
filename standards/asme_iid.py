"""
ASME BPVC Section II Part D — Allowable Stress Tables.

Provides allowable stress S (MPa) for material specifications
at design temperatures per ASME B31.3/VIII/B31.1.

Data from ASME BPVC-II-D 2023 Edition (Table 1A for ferrous,
Table 1B for nonferrous).

Usage:
    from standards.asme_iid import get_allowable_stress, ALLOWABLE_STRESS_TABLE
    s = get_allowable_stress("SA-516", "Gr. 70", 300)  # -> 121.3 MPa
"""
from __future__ import annotations

from typing import Optional
import math


# ---------------------------------------------------------------------------
# ALLOWABLE_STRESS_TABLE
# Maps (spec, grade) -> list of (temp_c, S_MPa) tuples sorted by temperature.
# Temperatures are approximate °C equivalents of the ASME Fahrenheit breakpoints.
# Source: ASME BPVC-II-D 2023, Table 1A (ferrous) and Table 1B (nonferrous).
# ---------------------------------------------------------------------------

ALLOWABLE_STRESS_TABLE: dict[tuple[str, str], list[tuple[float, float]]] = {

    # -----------------------------------------------------------------------
    # Carbon Steel — Table 1A Group A
    # -----------------------------------------------------------------------

    # SA-36 structural/plate carbon steel
    ("SA-36", ""): [
        (-29, 115.8), (38, 115.8), (100, 115.8), (150, 115.8),
        (200, 107.5), (250, 101.3), (300,  96.5), (350,  87.6),
        (375,  82.7), (400,  55.2),
    ],

    # SA-516 Gr.60 — pressure vessel plate, moderate/low temperature
    ("SA-516", "Gr. 60"): [
        (-29, 115.8), (38, 115.8), (100, 115.8), (150, 115.8),
        (200, 112.3), (250, 107.5), (300, 101.3), (350,  94.4),
        (375,  89.6), (400,  84.1), (425,  73.1), (450,  56.5),
    ],

    # SA-516 Gr.70 — pressure vessel plate, most common PV material
    ("SA-516", "Gr. 70"): [
        (-29, 138.0), (38, 138.0), (100, 138.0), (150, 138.0),
        (200, 132.7), (250, 126.1), (300, 121.3), (350, 115.1),
        (375, 111.0), (400, 105.8), (425,  93.1), (450,  72.4),
        (475,  49.6), (500,  33.1),
    ],

    # SA-537 CL.1 — normalized carbon-manganese plate
    ("SA-537", "CL. 1"): [
        (-29, 138.0), (38, 138.0), (100, 138.0), (150, 138.0),
        (200, 132.7), (250, 126.1), (300, 121.3), (350, 115.1),
        (375, 111.0), (400, 105.8), (425,  93.1), (450,  72.4),
    ],

    # SA-537 CL.2 — quenched and tempered carbon-manganese plate
    ("SA-537", "CL. 2"): [
        (-29, 158.6), (38, 158.6), (100, 158.6), (150, 155.1),
        (200, 148.2), (250, 143.4), (300, 138.0), (350, 131.0),
        (375, 125.5), (400, 118.6), (425, 103.4), (450,  79.3),
    ],

    # SA-105 — carbon steel forgings for piping components
    ("SA-105", ""): [
        (-29, 138.0), (38, 138.0), (100, 138.0), (150, 138.0),
        (200, 132.7), (250, 126.1), (300, 121.3), (350, 115.1),
        (375, 111.0), (400, 105.8), (425,  93.1), (450,  72.4),
    ],

    # SA-106 Gr.A — seamless carbon steel pipe (lower strength)
    ("SA-106", "Gr. A"): [
        (-29, 103.4), (38, 103.4), (100, 103.4), (150, 103.4),
        (200,  99.3), (250,  94.5), (300,  90.8), (350,  86.2),
        (375,  82.7), (400,  77.9), (425,  67.6), (450,  52.4),
    ],

    # SA-106 Gr.B — seamless carbon steel pipe (standard)
    ("SA-106", "Gr. B"): [
        (-29, 103.4), (38, 103.4), (100, 103.4), (150, 103.4),
        (200,  99.3), (250,  94.5), (300,  90.8), (350,  86.2),
        (375,  82.7), (400,  77.9), (425,  67.6), (450,  52.4),
    ],

    # SA-106 Gr.C — seamless carbon steel pipe (higher strength)
    ("SA-106", "Gr. C"): [
        (-29, 115.8), (38, 115.8), (100, 115.8), (150, 115.8),
        (200, 111.0), (250, 105.5), (300, 101.3), (350,  96.5),
        (375,  92.4), (400,  87.6), (425,  76.0), (450,  58.6),
    ],

    # -----------------------------------------------------------------------
    # Cr-Mo Alloy Steels — Table 1A Group B
    # -----------------------------------------------------------------------

    # SA-387 Gr.11 CL.2 — 1.25Cr-0.5Mo plate (Q&T)
    ("SA-387", "Gr. 11 CL. 2"): [
        (-29, 131.0), (38, 131.0), (100, 131.0), (150, 131.0),
        (200, 128.9), (250, 125.5), (300, 121.4), (350, 117.2),
        (375, 115.1), (400, 112.4), (425, 109.6), (450, 106.2),
        (475, 101.3), (500, 103.0), (525,  96.5), (550,  86.2),
        (575,  72.4), (600,  72.4),
    ],

    # SA-387 Gr.22 CL.2 — 2.25Cr-1Mo plate (Q&T)
    ("SA-387", "Gr. 22 CL. 2"): [
        (-29, 131.0), (38, 131.0), (100, 131.0), (150, 131.0),
        (200, 128.9), (250, 125.5), (300, 121.4), (350, 117.2),
        (375, 115.1), (400, 112.4), (425, 109.6), (450, 107.6),
        (475, 105.5), (500, 103.0), (525, 100.0), (550,  96.5),
        (575,  91.4), (600,  86.2),
    ],

    # SA-335 P11 — 1.25Cr-0.5Mo seamless pipe
    ("SA-335", "P11"): [
        (-29,  94.8), (38,  94.8), (100,  94.8), (150,  94.8),
        (200,  93.8), (250,  92.4), (300,  90.3), (350,  88.3),
        (375,  86.9), (400,  85.5), (425,  83.4), (450,  81.4),
        (475,  78.6), (500,  75.8), (525,  71.0), (550,  63.4),
        (575,  54.5), (600,  44.8),
    ],

    # SA-335 P22 — 2.25Cr-1Mo seamless pipe
    ("SA-335", "P22"): [
        (-29,  94.8), (38,  94.8), (100,  94.8), (150,  94.8),
        (200,  93.8), (250,  92.4), (300,  91.0), (350,  89.6),
        (375,  88.3), (400,  87.6), (425,  86.9), (450,  86.2),
        (475,  85.5), (500,  82.7), (525,  79.3), (550,  75.8),
        (575,  71.7), (600,  68.9),
    ],

    # SA-335 P91 — 9Cr-1Mo-V seamless pipe (modified, ASME 2007+)
    ("SA-335", "P91"): [
        (-29, 117.0), (38, 117.0), (100, 117.0), (150, 117.0),
        (200, 117.0), (250, 117.0), (300, 117.0), (350, 117.0),
        (375, 117.0), (400, 117.0), (425, 117.0), (450, 117.0),
        (475, 117.0), (500, 117.0), (525, 110.0), (550, 103.0),
        (575,  93.1), (600,  86.2), (625,  62.0),
    ],

    # SA-335 P92 — 9Cr-2W seamless pipe (stronger than P91 at temp)
    ("SA-335", "P92"): [
        (-29, 117.0), (38, 117.0), (100, 117.0), (150, 117.0),
        (200, 117.0), (250, 117.0), (300, 117.0), (350, 117.0),
        (375, 117.0), (400, 117.0), (425, 117.0), (450, 117.0),
        (475, 117.0), (500, 117.0), (525, 114.0), (550, 110.0),
        (575, 103.4), (600,  96.5), (625,  75.8),
    ],

    # -----------------------------------------------------------------------
    # Austenitic Stainless Steels — Table 1A Group C
    # -----------------------------------------------------------------------

    # SA-240 TP304 — 18Cr-8Ni plate/sheet
    ("SA-240", "TP304"): [
        (-29, 138.0), (38, 138.0), (100, 130.3), (150, 126.2),
        (200, 125.0), (250, 120.6), (300, 117.0), (350, 113.8),
        (375, 112.4), (400, 110.0), (425, 107.6), (450, 105.5),
        (475, 103.4), (500, 103.0), (525, 100.7), (550,  97.9),
        (575,  94.5), (600,  89.6),
    ],

    # SA-240 TP304L — 18Cr-8Ni low carbon (better weld corrosion resistance)
    ("SA-240", "TP304L"): [
        (-29, 115.8), (38, 115.8), (100, 109.6), (150, 105.5),
        (200, 103.0), (250,  99.3), (300,  94.8), (350,  91.7),
        (375,  90.3), (400,  86.2), (425,  84.1), (450,  81.4),
    ],

    # SA-240 TP316 — 16Cr-12Ni-2Mo plate/sheet (better pitting resistance)
    ("SA-240", "TP316"): [
        (-29, 138.0), (38, 138.0), (100, 130.3), (150, 126.2),
        (200, 125.0), (250, 120.6), (300, 117.0), (350, 113.8),
        (375, 112.4), (400, 110.0), (425, 107.6), (450, 105.5),
        (475, 103.4), (500, 103.0), (525, 100.7), (550,  97.9),
        (575,  96.5), (600,  94.8),
    ],

    # SA-240 TP316L — 16Cr-12Ni-2Mo low carbon
    ("SA-240", "TP316L"): [
        (-29, 115.8), (38, 115.8), (100, 109.6), (150, 105.5),
        (200, 103.0), (250,  99.3), (300,  94.8), (350,  91.7),
        (375,  90.3), (400,  86.2), (425,  82.7), (450,  79.3),
        (475,  79.3), (500,  79.3),
    ],

    # SA-240 TP321 — 18Cr-10Ni-Ti stabilized
    ("SA-240", "TP321"): [
        (-29, 138.0), (38, 138.0), (100, 130.3), (150, 126.2),
        (200, 125.0), (250, 120.6), (300, 117.0), (350, 113.8),
        (375, 112.4), (400, 110.0), (425, 107.6), (450, 105.5),
        (475, 103.4), (500, 103.0), (525, 100.7), (550,  97.9),
        (575,  96.5), (600,  94.8),
    ],

    # SA-240 TP347 — 18Cr-10Ni-Nb stabilized
    ("SA-240", "TP347"): [
        (-29, 138.0), (38, 138.0), (100, 130.3), (150, 126.2),
        (200, 125.0), (250, 120.6), (300, 117.0), (350, 113.8),
        (375, 112.4), (400, 110.0), (425, 107.6), (450, 105.5),
        (475, 103.4), (500, 103.0), (525, 100.7), (550,  97.9),
        (575,  96.5), (600,  94.8),
    ],

    # SA-240 TP310S — 25Cr-20Ni, high-temperature service
    ("SA-240", "TP310S"): [
        (-29, 124.0), (38, 124.0), (100, 120.0), (150, 118.6),
        (200, 117.0), (250, 114.4), (300, 110.0), (350, 107.6),
        (375, 106.2), (400, 103.0), (425, 100.0), (450,  97.9),
        (475,  96.5), (500,  96.5), (525,  94.5), (550,  92.4),
        (575,  91.0), (600,  90.0),
    ],

    # -----------------------------------------------------------------------
    # Nickel Alloys — Table 1B (nonferrous)
    # -----------------------------------------------------------------------

    # SB-443 N06625 — Alloy 625 (Inconel 625) plate/sheet/strip
    ("SB-443", "N06625"): [
        (-29, 172.0), (38, 172.0), (100, 165.0), (150, 162.0),
        (200, 159.0), (250, 155.2), (300, 152.0), (350, 148.2),
        (375, 146.2), (400, 145.0), (425, 143.4), (450, 141.3),
        (475, 139.3), (500, 138.0),
    ],

    # SB-424 N08825 — Alloy 825 (Incoloy 825) plate/sheet/strip
    ("SB-424", "N08825"): [
        (-29,  96.5), (38,  96.5), (100,  90.5), (150,  88.3),
        (200,  86.2), (250,  84.1), (300,  82.7), (350,  80.0),
        (375,  78.6), (400,  77.2),
    ],

    # SB-168 N06600 — Alloy 600 (Inconel 600) plate/sheet/strip
    ("SB-168", "N06600"): [
        (-29, 117.0), (38, 117.0), (100, 113.8), (150, 111.0),
        (200, 110.0), (250, 107.6), (300, 103.0), (350,  99.3),
        (375,  97.9), (400,  96.5),
    ],

    # SB-408 N08800 — Alloy 800 (Incoloy 800) rod/bar
    ("SB-408", "N08800"): [
        (-29,  82.7), (38,  82.7), (100,  81.4), (150,  80.0),
        (200,  79.3), (250,  77.9), (300,  75.8), (350,  73.8),
        (375,  72.4), (400,  72.4), (425,  71.0), (450,  70.3),
        (475,  69.6), (500,  69.0),
    ],

    # -----------------------------------------------------------------------
    # Pipeline Steels — API 5L (note: API spec, different qualification basis)
    # -----------------------------------------------------------------------

    # API 5L Grade B
    ("API-5L", "B"): [
        (-29,  96.5), (38,  96.5), (65,  96.5),
    ],

    # API 5L Grade X52
    ("API-5L", "X52"): [
        (-29, 144.0), (38, 144.0), (65, 144.0),
    ],

    # API 5L Grade X65
    ("API-5L", "X65"): [
        (-29, 172.0), (38, 172.0), (65, 172.0),
    ],
}


# ---------------------------------------------------------------------------
# P-NUMBER TABLE — ASME Section IX, QW-420
# Maps (spec, grade) -> P-number string
# ---------------------------------------------------------------------------

P_NUMBER_TABLE: dict[tuple[str, str], str] = {
    # P-1: Carbon steel
    ("SA-36",   ""):          "1",
    ("SA-516",  "Gr. 70"):    "1",
    ("SA-516",  "Gr. 60"):    "1",
    ("SA-537",  "CL. 1"):     "1",
    ("SA-537",  "CL. 2"):     "1",
    ("SA-105",  ""):          "1",
    ("SA-106",  "Gr. A"):     "1",
    ("SA-106",  "Gr. B"):     "1",
    ("SA-106",  "Gr. C"):     "1",
    ("SA-333",  "Gr. 6"):     "1",
    ("SA-350",  "LF2"):       "1",
    # P-4: 1Cr-0.5Mo low alloy
    ("SA-387",  "Gr. 11"):    "4",
    ("SA-387",  "Gr. 11 CL. 2"): "4",
    ("SA-335",  "P11"):       "4",
    # P-5A: 2.25Cr-1Mo low alloy
    ("SA-387",  "Gr. 22"):    "5A",
    ("SA-387",  "Gr. 22 CL. 2"): "5A",
    ("SA-335",  "P22"):       "5A",
    # P-5B: 9Cr-1Mo and 9Cr-2W
    ("SA-335",  "P91"):       "5B",
    ("SA-335",  "P92"):       "5B",
    # P-8: Austenitic stainless steels
    ("SA-240",  "TP304"):     "8",
    ("SA-240",  "TP304L"):    "8",
    ("SA-240",  "TP316"):     "8",
    ("SA-240",  "TP316L"):    "8",
    ("SA-240",  "TP321"):     "8",
    ("SA-240",  "TP347"):     "8",
    ("SA-240",  "TP310S"):    "8",
    # P-41 through P-49: Nickel alloys
    ("SB-168",  "N06600"):    "41",
    ("SB-443",  "N06625"):    "43",
    ("SB-424",  "N08825"):    "45",
    ("SB-408",  "N08800"):    "45",
    # P-51 through P-53: Titanium alloys
    ("SB-265",  "Gr. 2"):     "51",
    ("SB-265",  "Gr. 5"):     "51",
    # P-21 through P-26: Aluminum alloys
    ("SB-209",  "6061-T6"):   "22",
    ("SB-209",  "5083-H116"): "22",
}


# ---------------------------------------------------------------------------
# NACE MR0175 / ISO 15156 Hardness Limit Table
# ---------------------------------------------------------------------------

NACE_HARDNESS_LIMITS: dict[str, dict] = {
    "carbon_steel_low_alloy": {
        "max_hrc": 22,
        "max_hv":  248,
        "max_hb":  237,
        "notes":   "NACE MR0175/ISO 15156-2 Table B.1",
    },
    "13Cr_martensitic": {
        "max_hrc": 23,
        "max_hv":  255,
        "notes":   "NACE MR0175/ISO 15156-3 Table A.2",
    },
    "22Cr_duplex": {
        "max_hrc": 28,
        "max_hv":  280,
        "notes":   "NACE MR0175/ISO 15156-3 Table A.3",
    },
    "25Cr_super_duplex": {
        "max_hrc": 32,
        "max_hv":  310,
        "notes":   "NACE MR0175/ISO 15156-3 Table A.3",
    },
    "austenitic_ss": {
        "max_hrc": 35,
        "max_hv":  330,
        "notes":   "No SSC risk — hardness still limits weld HAZ",
    },
    "nickel_alloy_solid_solution": {
        "max_hrc": 35,
        "max_hv":  330,
        "notes":   "NACE MR0175 Table D.1",
    },
    "nickel_alloy_age_hardened": {
        "max_hrc": 40,
        "max_hv":  390,
        "notes":   "Alloy-specific limits apply — check ISO 15156-3 Annex",
    },
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def get_allowable_stress(spec: str, grade: str, temp_c: float) -> Optional[float]:
    """
    Interpolate ASME II-D allowable stress at temperature.

    Parameters
    ----------
    spec : str
        Material specification, e.g. ``"SA-516"``.
    grade : str
        Grade designation, e.g. ``"Gr. 70"``.  Use ``""`` for specs
        that carry no grade (e.g. SA-105, SA-36).
    temp_c : float
        Design temperature in degrees Celsius.

    Returns
    -------
    Optional[float]
        Allowable stress S in MPa, linearly interpolated between tabulated
        breakpoints.  Returns ``None`` if the (spec, grade) pair is not in
        the table, or if *temp_c* is above the maximum tabulated temperature
        (extrapolation is not performed).  Below the minimum tabulated
        temperature the value at the minimum temperature is returned
        (conservative, consistent with ASME practice).
    """
    key = (spec, grade)
    data = ALLOWABLE_STRESS_TABLE.get(key)
    if data is None:
        return None

    # data is already sorted by temperature (ascending) as constructed above,
    # but sort defensively in case a caller mutates the table.
    data = sorted(data, key=lambda t: t[0])

    temps = [row[0] for row in data]
    stresses = [row[1] for row in data]

    t_min = temps[0]
    t_max = temps[-1]

    # Beyond max tabulated temperature: return None (no extrapolation).
    if temp_c > t_max:
        return None

    # Below min tabulated temperature: return value at t_min.
    if temp_c <= t_min:
        return stresses[0]

    # Linear interpolation between bracketing points.
    for i in range(len(temps) - 1):
        t_lo, t_hi = temps[i], temps[i + 1]
        if t_lo <= temp_c <= t_hi:
            s_lo, s_hi = stresses[i], stresses[i + 1]
            frac = (temp_c - t_lo) / (t_hi - t_lo)
            return round(s_lo + frac * (s_hi - s_lo), 2)

    # Should never reach here, but guard anyway.
    return None


def get_p_number(spec: str, grade: str) -> Optional[str]:
    """
    Return ASME Section IX P-number for a given material.

    Parameters
    ----------
    spec : str
        Material specification, e.g. ``"SA-335"``.
    grade : str
        Grade designation, e.g. ``"P91"``.

    Returns
    -------
    Optional[str]
        P-number string (e.g. ``"1"``, ``"5B"``, ``"43"``), or ``None``
        if the (spec, grade) pair is not in the table.
    """
    return P_NUMBER_TABLE.get((spec, grade))


def list_specs() -> list[str]:
    """
    Return a sorted list of all ``"spec  grade"`` entries available in
    both the allowable stress table and the P-number table combined.

    Returns
    -------
    list[str]
        Deduplicated, sorted strings formatted as ``"spec  grade"``
        (double-space separator; trailing spaces stripped when grade is empty).
    """
    all_keys: set[tuple[str, str]] = set(ALLOWABLE_STRESS_TABLE.keys()) | set(
        P_NUMBER_TABLE.keys()
    )
    entries = []
    for spec, grade in sorted(all_keys):
        if grade:
            entries.append(f"{spec}  {grade}")
        else:
            entries.append(spec)
    return entries
