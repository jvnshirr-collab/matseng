"""
TTT/CCT Diagrams and Hardenability for steels.

Provides:
  - Empirical Ms/Ae1/Ae3 temperature calculations
  - TTT nose parameters (time, temperature) for F, P, B, M transformations
  - CCT critical cooling rates
  - Jominy hardenability curves
  - Microstructure prediction from cooling rate

Reference data from:
  - Atlas of Isothermal Transformation and Cooling Transformation Diagrams (ASM 1977)
  - Andrews (1965) empirical equations
  - Kunitake (1971) Ae3 equation
  - Hollomon-Jaffe tempering equation
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# SECTION 1: Empirical temperature calculations
# ---------------------------------------------------------------------------

def calc_ms(C: float, Mn: float = 0, Ni: float = 0, Cr: float = 0,
            Mo: float = 0, Si: float = 0, Co: float = 0, Cu: float = 0,
            V: float = 0, W: float = 0) -> float:
    """
    Martensite start temperature (Andrews 1965):
    Ms = 539 - 423C - 30.4Mn - 17.7Ni - 12.1Cr - 7.5Mo + 10Co - 7.5Si  (deg C)

    Returns Ms in deg C.  Returns negative if C is very high.

    Parameters
    ----------
    C  : carbon, wt%
    Mn : manganese, wt%
    Ni : nickel, wt%
    Cr : chromium, wt%
    Mo : molybdenum, wt%
    Si : silicon, wt%
    Co : cobalt, wt%
    Cu : copper, wt%  (not in original Andrews equation, no contribution)
    V  : vanadium, wt%  (not in original Andrews equation)
    W  : tungsten, wt%  (not in original Andrews equation)
    """
    return (539
            - 423 * C
            - 30.4 * Mn
            - 17.7 * Ni
            - 12.1 * Cr
            - 7.5 * Mo
            + 10.0 * Co
            - 7.5 * Si)


def calc_ae1(C: float = 0, Mn: float = 0, Ni: float = 0, Cr: float = 0,
             Si: float = 0, Mo: float = 0) -> float:
    """
    Ae1 (lower critical temperature, Andrews 1965):
    Ae1 = 723 - 10.7Mn - 16.9Ni + 29.1Si + 16.9Cr  (deg C)

    Parameters
    ----------
    C  : carbon (not used in this formulation but kept for API consistency)
    Mn : manganese, wt%
    Ni : nickel, wt%
    Cr : chromium, wt%
    Si : silicon, wt%
    Mo : molybdenum, wt%  (not in original equation)
    """
    return (723
            - 10.7 * Mn
            - 16.9 * Ni
            + 29.1 * Si
            + 16.9 * Cr)


def calc_ae3(C: float, Mn: float = 0, Ni: float = 0, Cr: float = 0,
             Si: float = 0, Mo: float = 0, Al: float = 0, V: float = 0) -> float:
    """
    Ae3 (upper critical temperature, Andrews 1965):
    Ae3 = 910 - 203*sqrt(C) - 15.2Ni + 44.7Si + 104V + 31.5Mo - 30Mn - 11Cr + 83.4Al  (deg C)

    Parameters
    ----------
    C  : carbon, wt%
    Mn : manganese, wt%
    Ni : nickel, wt%
    Cr : chromium, wt%
    Si : silicon, wt%
    Mo : molybdenum, wt%
    Al : aluminum, wt%
    V  : vanadium, wt%
    """
    return (910
            - 203 * math.sqrt(max(C, 0.0))
            - 15.2 * Ni
            + 44.7 * Si
            + 104.0 * V
            + 31.5 * Mo
            - 30.0 * Mn
            - 11.0 * Cr
            + 83.4 * Al)


def calc_bainite_start(C: float, Mn: float = 0, Ni: float = 0, Cr: float = 0,
                       Mo: float = 0, Si: float = 0) -> float:
    """
    Bainite start temperature Bs (Steven & Haynes 1956):
    Bs = 830 - 270C - 90Mn - 37Ni - 70Cr - 83Mo  (deg C)

    Parameters
    ----------
    C  : carbon, wt%
    Mn : manganese, wt%
    Ni : nickel, wt%
    Cr : chromium, wt%
    Mo : molybdenum, wt%
    Si : silicon, wt%  (not in original equation, included for API consistency)
    """
    return (830
            - 270 * C
            - 90 * Mn
            - 37 * Ni
            - 70 * Cr
            - 83 * Mo)


def calc_jominy_hardness(distance_mm: float, C: float, Mn: float = 0,
                         Ni: float = 0, Cr: float = 0, Mo: float = 0,
                         Si: float = 0) -> float:
    """
    Estimate Jominy hardenability at distance d from quenched end.

    Uses empirical correlations (Just 1972 / Grossmann approach):
      - At J=0 (quenched end): HRC ≈ min(20 + 50*C, 67 - 67*exp(-0.34*C))
        — martensite hardness
      - Decay modelled as:
          H(d) = H_max * exp(-k*d) + H_min * (1 - exp(-k*d))
        where k depends on hardenability factors (Mn, Cr, Mo, Ni contributions)

    Parameters
    ----------
    distance_mm : distance from quenched end, mm
    C           : carbon, wt%
    Mn          : manganese, wt%
    Ni          : nickel, wt%
    Cr          : chromium, wt%
    Mo          : molybdenum, wt%
    Si          : silicon, wt%

    Returns
    -------
    HRC at the specified distance.
    """
    # Martensite hardness at quench end
    h_max = min(20.0 + 50.0 * C, 67.0 - 67.0 * math.exp(-0.34 * C))
    h_max = max(h_max, 20.0)

    # Minimum hardness (fully pearlitic/ferritic)
    h_min = 5.0 + 23.0 * C  # rough lower bound

    # Hardenability multiplier influences decay constant k
    # Higher alloy content -> smaller k -> slower decay -> better hardenability
    hardenability_factor = (1.0
                            + 3.5 * Mn
                            + 2.0 * Cr
                            + 3.0 * Mo
                            + 1.5 * Ni
                            + 1.0 * Si)
    # Base decay constant (mm^-1); tuned so plain C steel at 30mm = ~half hardness
    k = 0.05 / max(hardenability_factor, 0.1)

    h = h_max * math.exp(-k * distance_mm) + h_min * (1.0 - math.exp(-k * distance_mm))
    return round(h, 1)


# ---------------------------------------------------------------------------
# SECTION 2: TTT diagram data structures
# ---------------------------------------------------------------------------

@dataclass
class TTTNose:
    """Nose of a TTT curve for a given transformation product."""
    phase: str                                # "Ferrite", "Pearlite", "Bainite"
    nose_temp_c: float                        # nose temperature (deg C)
    nose_time_s: float                        # time to start at nose (seconds)
    start_curve: list[tuple[float, float]]    # [(temp_c, time_s), ...] transformation start
    finish_curve: list[tuple[float, float]]   # [(temp_c, time_s), ...] transformation finish


@dataclass
class TTTDiagram:
    """Isothermal transformation (TTT) diagram for a steel grade."""
    steel_name: str
    steel_uns: str
    austenitize_temp_c: float
    grain_size_astm: float
    Ae1_c: float
    Ae3_c: float
    Ms_c: float
    M50_c: float    # 50% martensite temperature
    M90_c: float    # 90% martensite temperature
    noses: list[TTTNose]
    source: str


@dataclass
class CCTDiagram:
    """Continuous Cooling Transformation (CCT) diagram for a steel grade."""
    steel_name: str
    steel_uns: str
    austenitize_temp_c: float
    critical_cooling_rate_martensite_c_s: float  # minimum rate for 100% martensite (deg C/s)
    critical_cooling_rate_bainite_c_s: float     # minimum rate for 100% bainite (deg C/s)
    hardness_at_critical_rates: dict[str, float] # phase -> HRC
    source: str


# ---------------------------------------------------------------------------
# SECTION 3: TTT_DATA — atlas data for 18 steel grades
# ---------------------------------------------------------------------------

TTT_DATA: dict[str, TTTDiagram] = {

    # ------------------------------------------------------------------
    # Plain-carbon steels
    # ------------------------------------------------------------------

    "G10200": TTTDiagram(
        steel_name="SAE 1020",
        steel_uns="G10200",
        austenitize_temp_c=871,
        grain_size_astm=7,
        Ae1_c=727, Ae3_c=854, Ms_c=420, M50_c=370, M90_c=320,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=650,
                nose_time_s=1.0,
                start_curve=[
                    (850, 0.5), (750, 0.3), (700, 0.4),
                    (650, 1.0), (600, 5.0), (550, 20.0), (500, 100.0),
                ],
                finish_curve=[
                    (700, 5.0), (650, 10.0), (600, 60.0),
                    (550, 200.0), (500, 1000.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.6",
    ),

    "G10400": TTTDiagram(
        steel_name="SAE 1040",
        steel_uns="G10400",
        austenitize_temp_c=843,
        grain_size_astm=7,
        Ae1_c=724, Ae3_c=798, Ms_c=360, M50_c=310, M90_c=260,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=640,
                nose_time_s=2.0,
                start_curve=[
                    (780, 0.5), (720, 0.8), (680, 1.0),
                    (640, 2.0), (600, 8.0), (550, 40.0), (500, 300.0),
                ],
                finish_curve=[
                    (680, 10.0), (640, 20.0), (600, 80.0),
                    (550, 500.0), (500, 3000.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.12",
    ),

    "G10600": TTTDiagram(
        steel_name="SAE 1060",
        steel_uns="G10600",
        austenitize_temp_c=830,
        grain_size_astm=7,
        Ae1_c=723, Ae3_c=766, Ms_c=300, M50_c=250, M90_c=200,
        noses=[
            TTTNose(
                phase="Pearlite",
                nose_temp_c=620,
                nose_time_s=1.5,
                start_curve=[
                    (720, 0.8), (680, 0.5), (650, 0.8),
                    (620, 1.5), (580, 5.0), (540, 30.0), (500, 200.0),
                ],
                finish_curve=[
                    (650, 8.0), (620, 15.0), (580, 60.0),
                    (540, 400.0), (500, 2000.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=420,
                nose_time_s=10.0,
                start_curve=[
                    (500, 30.0), (450, 12.0), (420, 10.0),
                    (380, 15.0), (340, 40.0),
                ],
                finish_curve=[
                    (500, 300.0), (450, 120.0), (420, 100.0),
                    (380, 150.0), (340, 400.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.18",
    ),

    "G10800": TTTDiagram(
        steel_name="SAE 1080",
        steel_uns="G10800",
        austenitize_temp_c=800,
        grain_size_astm=7,
        Ae1_c=723, Ae3_c=740, Ms_c=250, M50_c=195, M90_c=145,
        noses=[
            TTTNose(
                phase="Pearlite",
                nose_temp_c=605,
                nose_time_s=1.0,
                start_curve=[
                    (730, 1.0), (690, 0.5), (650, 0.6),
                    (605, 1.0), (560, 4.0), (520, 20.0), (480, 120.0),
                ],
                finish_curve=[
                    (650, 8.0), (605, 12.0), (560, 40.0),
                    (520, 200.0), (480, 1200.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=400,
                nose_time_s=8.0,
                start_curve=[
                    (480, 30.0), (440, 10.0), (400, 8.0),
                    (360, 12.0), (320, 40.0),
                ],
                finish_curve=[
                    (480, 300.0), (440, 100.0), (400, 80.0),
                    (360, 120.0), (320, 400.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.22",
    ),

    "G10950": TTTDiagram(
        steel_name="SAE 1095",
        steel_uns="G10950",
        austenitize_temp_c=790,
        grain_size_astm=7,
        Ae1_c=723, Ae3_c=729, Ms_c=210, M50_c=155, M90_c=105,
        noses=[
            TTTNose(
                phase="Pearlite",
                nose_temp_c=600,
                nose_time_s=1.0,
                start_curve=[
                    (720, 1.5), (680, 0.8), (640, 0.6),
                    (600, 1.0), (550, 4.0), (500, 25.0), (450, 200.0),
                ],
                finish_curve=[
                    (640, 8.0), (600, 12.0), (550, 50.0),
                    (500, 300.0), (450, 2000.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=390,
                nose_time_s=10.0,
                start_curve=[
                    (470, 40.0), (430, 12.0), (390, 10.0),
                    (350, 15.0), (310, 50.0),
                ],
                finish_curve=[
                    (470, 400.0), (430, 120.0), (390, 100.0),
                    (350, 150.0), (310, 500.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.26",
    ),

    # ------------------------------------------------------------------
    # Chromium-molybdenum steels
    # ------------------------------------------------------------------

    "G41300": TTTDiagram(
        steel_name="SAE 4130",
        steel_uns="G41300",
        austenitize_temp_c=871,
        grain_size_astm=7,
        Ae1_c=755, Ae3_c=810, Ms_c=395, M50_c=345, M90_c=295,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=620,
                nose_time_s=20.0,
                start_curve=[
                    (800, 5.0), (750, 8.0), (700, 10.0),
                    (650, 15.0), (620, 20.0), (580, 60.0), (550, 300.0),
                ],
                finish_curve=[
                    (700, 80.0), (650, 150.0), (620, 200.0),
                    (580, 600.0), (550, 3000.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=460,
                nose_time_s=50.0,
                start_curve=[
                    (550, 200.0), (500, 60.0), (460, 50.0),
                    (420, 70.0), (380, 150.0),
                ],
                finish_curve=[
                    (550, 2000.0), (500, 600.0), (460, 500.0),
                    (420, 700.0), (380, 1500.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.86",
    ),

    "G41400": TTTDiagram(
        steel_name="SAE 4140",
        steel_uns="G41400",
        austenitize_temp_c=871,
        grain_size_astm=7,
        Ae1_c=750, Ae3_c=805, Ms_c=355, M50_c=300, M90_c=250,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=610,
                nose_time_s=60.0,
                start_curve=[
                    (800, 10.0), (740, 15.0), (690, 20.0),
                    (640, 40.0), (610, 60.0), (570, 200.0), (540, 1000.0),
                ],
                finish_curve=[
                    (700, 200.0), (650, 400.0), (610, 600.0),
                    (570, 2000.0), (540, 10000.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=450,
                nose_time_s=100.0,
                start_curve=[
                    (540, 500.0), (490, 120.0), (450, 100.0),
                    (410, 130.0), (370, 300.0),
                ],
                finish_curve=[
                    (540, 5000.0), (490, 1200.0), (450, 1000.0),
                    (410, 1300.0), (370, 3000.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.92",
    ),

    "G43400": TTTDiagram(
        steel_name="SAE 4340",
        steel_uns="G43400",
        austenitize_temp_c=871,
        grain_size_astm=7,
        Ae1_c=740, Ae3_c=790, Ms_c=305, M50_c=255, M90_c=205,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=570,
                nose_time_s=300.0,
                start_curve=[
                    (780, 50.0), (730, 80.0), (680, 120.0),
                    (630, 200.0), (590, 280.0), (570, 300.0),
                    (550, 500.0), (520, 1500.0),
                ],
                finish_curve=[
                    (700, 2000.0), (650, 3000.0), (600, 5000.0),
                    (560, 10000.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=430,
                nose_time_s=100.0,
                start_curve=[
                    (520, 500.0), (480, 120.0), (430, 100.0),
                    (390, 130.0), (350, 300.0),
                ],
                finish_curve=[
                    (520, 5000.0), (480, 1200.0), (430, 1000.0),
                    (390, 1300.0), (350, 3000.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.106",
    ),

    # ------------------------------------------------------------------
    # Chromium steels
    # ------------------------------------------------------------------

    "G51400": TTTDiagram(
        steel_name="SAE 5140",
        steel_uns="G51400",
        austenitize_temp_c=860,
        grain_size_astm=7,
        Ae1_c=745, Ae3_c=800, Ms_c=370, M50_c=320, M90_c=270,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=635,
                nose_time_s=10.0,
                start_curve=[
                    (795, 2.0), (750, 3.0), (700, 5.0),
                    (660, 8.0), (635, 10.0), (600, 30.0), (560, 150.0),
                ],
                finish_curve=[
                    (700, 50.0), (660, 80.0), (635, 100.0),
                    (600, 300.0), (560, 1500.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=455,
                nose_time_s=60.0,
                start_curve=[
                    (540, 200.0), (500, 70.0), (455, 60.0),
                    (415, 80.0), (375, 200.0),
                ],
                finish_curve=[
                    (540, 2000.0), (500, 700.0), (455, 600.0),
                    (415, 800.0), (375, 2000.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.136",
    ),

    "G51600": TTTDiagram(
        steel_name="SAE 5160",
        steel_uns="G51600",
        austenitize_temp_c=855,
        grain_size_astm=7,
        Ae1_c=740, Ae3_c=775, Ms_c=275, M50_c=225, M90_c=175,
        noses=[
            TTTNose(
                phase="Pearlite",
                nose_temp_c=620,
                nose_time_s=8.0,
                start_curve=[
                    (760, 2.0), (720, 2.5), (680, 3.5),
                    (640, 6.0), (620, 8.0), (580, 30.0), (540, 200.0),
                ],
                finish_curve=[
                    (680, 50.0), (640, 80.0), (620, 100.0),
                    (580, 400.0), (540, 2500.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=420,
                nose_time_s=30.0,
                start_curve=[
                    (510, 100.0), (465, 35.0), (420, 30.0),
                    (380, 40.0), (340, 100.0),
                ],
                finish_curve=[
                    (510, 1000.0), (465, 350.0), (420, 300.0),
                    (380, 400.0), (340, 1000.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.142",
    ),

    # ------------------------------------------------------------------
    # Nickel-chromium-molybdenum steels
    # ------------------------------------------------------------------

    "G86200": TTTDiagram(
        steel_name="SAE 8620",
        steel_uns="G86200",
        austenitize_temp_c=871,
        grain_size_astm=7,
        Ae1_c=740, Ae3_c=820, Ms_c=420, M50_c=370, M90_c=320,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=625,
                nose_time_s=15.0,
                start_curve=[
                    (815, 2.0), (760, 4.0), (710, 6.0),
                    (660, 10.0), (625, 15.0), (590, 50.0), (550, 250.0),
                ],
                finish_curve=[
                    (710, 80.0), (660, 120.0), (625, 150.0),
                    (590, 500.0), (550, 2500.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=460,
                nose_time_s=80.0,
                start_curve=[
                    (550, 300.0), (510, 100.0), (460, 80.0),
                    (420, 100.0), (380, 250.0),
                ],
                finish_curve=[
                    (550, 3000.0), (510, 1000.0), (460, 800.0),
                    (420, 1000.0), (380, 2500.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.172",
    ),

    "G86400": TTTDiagram(
        steel_name="SAE 8640",
        steel_uns="G86400",
        austenitize_temp_c=860,
        grain_size_astm=7,
        Ae1_c=738, Ae3_c=800, Ms_c=355, M50_c=305, M90_c=255,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=615,
                nose_time_s=50.0,
                start_curve=[
                    (800, 8.0), (750, 12.0), (700, 18.0),
                    (650, 30.0), (615, 50.0), (580, 150.0), (550, 800.0),
                ],
                finish_curve=[
                    (700, 250.0), (650, 400.0), (615, 600.0),
                    (580, 1800.0), (550, 9000.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=440,
                nose_time_s=120.0,
                start_curve=[
                    (535, 500.0), (490, 140.0), (440, 120.0),
                    (400, 150.0), (360, 350.0),
                ],
                finish_curve=[
                    (535, 5000.0), (490, 1400.0), (440, 1200.0),
                    (400, 1500.0), (360, 3500.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.178",
    ),

    # ------------------------------------------------------------------
    # Bearing steel
    # ------------------------------------------------------------------

    "G52986": TTTDiagram(
        steel_name="SAE 52100",
        steel_uns="G52986",
        austenitize_temp_c=850,
        grain_size_astm=8,
        Ae1_c=745, Ae3_c=762, Ms_c=195, M50_c=140, M90_c=90,
        noses=[
            TTTNose(
                phase="Pearlite",
                nose_temp_c=610,
                nose_time_s=4.0,
                start_curve=[
                    (750, 1.5), (710, 1.5), (670, 2.0),
                    (630, 3.0), (610, 4.0), (570, 15.0), (530, 100.0),
                ],
                finish_curve=[
                    (670, 25.0), (630, 40.0), (610, 50.0),
                    (570, 200.0), (530, 1500.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=370,
                nose_time_s=25.0,
                start_curve=[
                    (450, 100.0), (410, 30.0), (370, 25.0),
                    (330, 35.0), (280, 100.0),
                ],
                finish_curve=[
                    (450, 1200.0), (410, 350.0), (370, 300.0),
                    (330, 400.0), (280, 1200.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.188",
    ),

    # ------------------------------------------------------------------
    # Cr-Mo heat-resistant steels
    # ------------------------------------------------------------------

    "K21590": TTTDiagram(  # 2.25Cr-1Mo (P22)
        steel_name="2.25Cr-1Mo (P22)",
        steel_uns="K21590",
        austenitize_temp_c=980,
        grain_size_astm=6,
        Ae1_c=760, Ae3_c=900, Ms_c=380, M50_c=330, M90_c=280,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=640,
                nose_time_s=500.0,
                start_curve=[
                    (895, 100.0), (830, 200.0), (770, 300.0),
                    (710, 400.0), (660, 500.0), (640, 500.0),
                    (610, 800.0), (580, 2500.0),
                ],
                finish_curve=[
                    (750, 3000.0), (700, 5000.0), (660, 7000.0),
                    (620, 20000.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=480,
                nose_time_s=200.0,
                start_curve=[
                    (580, 1000.0), (530, 250.0), (480, 200.0),
                    (440, 250.0), (400, 600.0),
                ],
                finish_curve=[
                    (580, 10000.0), (530, 2500.0), (480, 2000.0),
                    (440, 2500.0), (400, 6000.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.220; ASTM A335 P22",
    ),

    "K90901": TTTDiagram(  # 9Cr-1Mo (P91 / Grade 91)
        steel_name="9Cr-1Mo (P91)",
        steel_uns="K90901",
        austenitize_temp_c=1060,
        grain_size_astm=5,
        Ae1_c=830, Ae3_c=900, Ms_c=400, M50_c=350, M90_c=300,
        noses=[
            TTTNose(
                phase="Ferrite+Pearlite",
                nose_temp_c=700,
                nose_time_s=10000.0,
                start_curve=[
                    (895, 2000.0), (850, 4000.0), (800, 7000.0),
                    (760, 9000.0), (720, 10000.0), (700, 10000.0),
                    (680, 12000.0), (650, 30000.0),
                ],
                finish_curve=[
                    (800, 80000.0), (750, 100000.0), (720, 120000.0),
                    (700, 150000.0),
                ],
            ),
            TTTNose(
                phase="Bainite",
                nose_temp_c=550,
                nose_time_s=3000.0,
                start_curve=[
                    (650, 15000.0), (600, 4000.0), (550, 3000.0),
                    (510, 4000.0), (470, 10000.0),
                ],
                finish_curve=[
                    (650, 150000.0), (600, 40000.0), (550, 30000.0),
                    (510, 40000.0), (470, 100000.0),
                ],
            ),
        ],
        source="EPRI TR-107011; Masuyama (1999); ASTM A335 P91",
    ),

    # ------------------------------------------------------------------
    # Stainless steels (sigma/austenite stability diagrams)
    # ------------------------------------------------------------------

    "S30400": TTTDiagram(  # 304 SS — sigma/sensitisation nose data
        steel_name="304 Stainless Steel",
        steel_uns="S30400",
        austenitize_temp_c=1050,
        grain_size_astm=7,
        Ae1_c=900,  # approximate M23C6 solvus
        Ae3_c=1000,  # fully austenitic above ~1000°C
        Ms_c=-200,   # fully austenitic (no martensite except strain-induced)
        M50_c=-250,
        M90_c=-300,
        noses=[
            TTTNose(
                phase="Sensitisation (Cr carbide)",
                nose_temp_c=700,
                nose_time_s=300.0,  # ~5 min at nose
                start_curve=[
                    (850, 600.0), (800, 120.0), (750, 60.0),
                    (700, 300.0), (650, 1200.0), (600, 7200.0),
                    (550, 86400.0),
                ],
                finish_curve=[
                    (800, 3600.0), (750, 1200.0), (700, 3600.0),
                    (650, 14400.0), (600, 86400.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.300; Bruemmer (1991)",
    ),

    "S31603": TTTDiagram(  # 316L SS
        steel_name="316L Stainless Steel",
        steel_uns="S31603",
        austenitize_temp_c=1050,
        grain_size_astm=7,
        Ae1_c=870,
        Ae3_c=1000,
        Ms_c=-200,
        M50_c=-250,
        M90_c=-300,
        noses=[
            TTTNose(
                phase="Sensitisation (Cr carbide)",
                nose_temp_c=680,
                nose_time_s=3600.0,   # much more resistant than 304 (low C, Mo)
                start_curve=[
                    (850, 7200.0), (800, 3600.0), (750, 1800.0),
                    (700, 2400.0), (680, 3600.0), (650, 14400.0),
                    (600, 172800.0),
                ],
                finish_curve=[
                    (800, 86400.0), (750, 36000.0), (700, 36000.0),
                    (680, 86400.0), (650, 360000.0),
                ],
            ),
        ],
        source="ASM Atlas ITT 1977 p.304; ASTM A240 316L",
    ),

    "S17400": TTTDiagram(  # 17-4 PH — precipitation hardening
        steel_name="17-4 PH Stainless Steel",
        steel_uns="S17400",
        austenitize_temp_c=1040,
        grain_size_astm=7,
        Ae1_c=700,  # martensite start on cooling from solution
        Ae3_c=1040,
        Ms_c=130,   # transforms to martensite on cooling
        M50_c=100,
        M90_c=70,
        noses=[
            TTTNose(
                phase="Reverted Austenite / Precipitation",
                nose_temp_c=480,
                nose_time_s=3600.0,  # H900: 1 h @ 480°C
                start_curve=[
                    (560, 1800.0), (520, 2400.0), (480, 3600.0),
                    (450, 7200.0), (420, 21600.0),
                ],
                finish_curve=[
                    (560, 14400.0), (520, 18000.0), (480, 28800.0),
                    (450, 72000.0), (420, 216000.0),
                ],
            ),
        ],
        source="ASM Specialty Handbook: Stainless Steels (1994) p.218",
    ),

    # ── Additional grades ──────────────────────────────────────────────────

    "A516_Gr70": TTTDiagram(
        steel_name="ASTM A516 Grade 70",
        steel_uns="K02700",
        austenitize_temp_c=900,
        grain_size_astm=7,
        Ae1_c=723, Ae3_c=845,
        Ms_c=420, M50_c=370, M90_c=300,
        noses=[
            TTTNose("Ferrite", 750, 8.0,
                    [(750, 8.0), (700, 4.0), (650, 6.0), (600, 15.0)],
                    [(750, 80.0), (700, 40.0), (650, 60.0), (600, 150.0)]),
            TTTNose("Pearlite", 650, 15.0,
                    [(700, 15.0), (650, 10.0), (600, 20.0)],
                    [(700, 180.0), (650, 120.0), (600, 300.0)]),
            TTTNose("Bainite", 550, 40.0,
                    [(600, 40.0), (550, 25.0), (500, 60.0), (450, 180.0)],
                    [(600, 400.0), (550, 250.0), (500, 600.0), (450, 1800.0)]),
        ],
        source="ASM Handbook Vol 1",
    ),

    "G86200_ttt": TTTDiagram(
        steel_name="AISI 8620",
        steel_uns="G86200",
        austenitize_temp_c=925,
        grain_size_astm=7,
        Ae1_c=716, Ae3_c=830,
        Ms_c=400, M50_c=350, M90_c=280,
        noses=[
            TTTNose("Ferrite", 730, 15.0,
                    [(760, 15.0), (730, 10.0), (700, 20.0), (650, 60.0)],
                    [(760, 120.0), (730, 80.0), (700, 180.0), (650, 600.0)]),
            TTTNose("Bainite", 520, 80.0,
                    [(600, 80.0), (550, 50.0), (500, 120.0), (450, 400.0)],
                    [(600, 800.0), (550, 500.0), (500, 1200.0), (450, 4000.0)]),
        ],
        source="ASM Handbook Vol 1",
    ),

    "G52986_ttt": TTTDiagram(
        steel_name="AISI 52100 Bearing Steel",
        steel_uns="G52986",
        austenitize_temp_c=860,
        grain_size_astm=8,
        Ae1_c=727, Ae3_c=795,
        Ms_c=210, M50_c=160, M90_c=95,
        noses=[
            TTTNose("Pearlite", 660, 6.0,
                    [(700, 6.0), (660, 4.0), (620, 8.0), (580, 25.0)],
                    [(700, 60.0), (660, 40.0), (620, 80.0), (580, 250.0)]),
            TTTNose("Bainite", 480, 300.0,
                    [(550, 300.0), (500, 200.0), (450, 600.0), (400, 3600.0)],
                    [(550, 3000.0), (500, 2000.0), (450, 6000.0), (400, 36000.0)]),
        ],
        source="ASM Handbook Vol 1",
    ),

    "HY80_ttt": TTTDiagram(
        steel_name="HY-80 Naval Steel",
        steel_uns="K31820",
        austenitize_temp_c=899,
        grain_size_astm=6,
        Ae1_c=705, Ae3_c=800,
        Ms_c=350, M50_c=300, M90_c=220,
        noses=[
            TTTNose("Bainite", 540, 200.0,
                    [(600, 200.0), (560, 120.0), (520, 300.0), (480, 1200.0)],
                    [(600, 2000.0), (560, 1200.0), (520, 3000.0), (480, 12000.0)]),
        ],
        source="MIL-S-16216",
    ),

    "H13_ttt": TTTDiagram(
        steel_name="H13 Hot Work Tool Steel",
        steel_uns="T20813",
        austenitize_temp_c=1025,
        grain_size_astm=9,
        Ae1_c=855, Ae3_c=900,
        Ms_c=320, M50_c=270, M90_c=190,
        noses=[
            TTTNose("Bainite", 560, 600.0,
                    [(640, 600.0), (600, 400.0), (560, 800.0), (520, 3600.0)],
                    [(640, 6000.0), (600, 4000.0), (560, 8000.0), (520, 36000.0)]),
        ],
        source="ASM Handbook Vol 1",
    ),

    "D2_ttt": TTTDiagram(
        steel_name="D2 Cold Work Tool Steel",
        steel_uns="T30402",
        austenitize_temp_c=1040,
        grain_size_astm=9,
        Ae1_c=795, Ae3_c=860,
        Ms_c=180, M50_c=130, M90_c=60,
        noses=[
            TTTNose("Bainite", 500, 3600.0,
                    [(580, 3600.0), (540, 2400.0), (500, 7200.0), (460, 36000.0)],
                    [(580, 36000.0), (540, 24000.0), (500, 72000.0), (460, 360000.0)]),
        ],
        source="ASM Handbook Vol 1",
    ),

    "M2_ttt": TTTDiagram(
        steel_name="M2 High Speed Steel",
        steel_uns="T11302",
        austenitize_temp_c=1220,
        grain_size_astm=10,
        Ae1_c=815, Ae3_c=870,
        Ms_c=170, M50_c=120, M90_c=50,
        noses=[
            TTTNose("Bainite", 520, 7200.0,
                    [(600, 7200.0), (560, 5000.0), (520, 14400.0), (480, 72000.0)],
                    [(600, 72000.0), (560, 50000.0), (520, 144000.0), (480, 720000.0)]),
        ],
        source="ASM Handbook Vol 1",
    ),

    "SA508_Cl3": TTTDiagram(
        steel_name="SA-508 Class 3 (Nuclear RPV)",
        steel_uns="K12042",
        austenitize_temp_c=870,
        grain_size_astm=6,
        Ae1_c=700, Ae3_c=800,
        Ms_c=380, M50_c=330, M90_c=250,
        noses=[
            TTTNose("Bainite", 560, 100.0,
                    [(620, 100.0), (580, 60.0), (540, 150.0), (500, 600.0)],
                    [(620, 1000.0), (580, 600.0), (540, 1500.0), (500, 6000.0)]),
        ],
        source="ASME SA-508 / IAEA",
    ),

    "P22_2.25Cr1Mo_ttt": TTTDiagram(
        steel_name="P22 / T22 (2.25Cr-1Mo)",
        steel_uns="K21590",
        austenitize_temp_c=900,
        grain_size_astm=7,
        Ae1_c=760, Ae3_c=890,
        Ms_c=380, M50_c=330, M90_c=250,
        noses=[
            TTTNose("Bainite", 580, 60.0,
                    [(650, 60.0), (620, 40.0), (580, 100.0), (540, 400.0)],
                    [(650, 600.0), (620, 400.0), (580, 1000.0), (540, 4000.0)]),
        ],
        source="ASM Handbook Vol 1",
    ),

    "G51600_ttt": TTTDiagram(
        steel_name="AISI 5160 Spring Steel",
        steel_uns="G51600",
        austenitize_temp_c=870,
        grain_size_astm=7,
        Ae1_c=724, Ae3_c=800,
        Ms_c=280, M50_c=230, M90_c=155,
        noses=[
            TTTNose("Bainite", 500, 120.0,
                    [(580, 120.0), (540, 80.0), (500, 200.0), (460, 800.0)],
                    [(580, 1200.0), (540, 800.0), (500, 2000.0), (460, 8000.0)]),
        ],
        source="ASM Handbook Vol 1",
    ),
}


# ---------------------------------------------------------------------------
# SECTION 4: CCT_DATA
# ---------------------------------------------------------------------------

CCT_DATA: dict[str, CCTDiagram] = {

    "G10200": CCTDiagram(
        steel_name="SAE 1020",
        steel_uns="G10200",
        austenitize_temp_c=871,
        critical_cooling_rate_martensite_c_s=500.0,   # requires brine/water quench
        critical_cooling_rate_bainite_c_s=200.0,
        hardness_at_critical_rates={"Martensite": 45, "Bainite": 35, "Pearlite": 15},
        source="ASM Atlas CCT 1977",
    ),

    "G10400": CCTDiagram(
        steel_name="SAE 1040",
        steel_uns="G10400",
        austenitize_temp_c=843,
        critical_cooling_rate_martensite_c_s=300.0,   # fast oil quench needed
        critical_cooling_rate_bainite_c_s=50.0,
        hardness_at_critical_rates={"Martensite": 58, "Bainite": 42, "Pearlite": 25},
        source="ASM Atlas CCT 1977",
    ),

    "G10600": CCTDiagram(
        steel_name="SAE 1060",
        steel_uns="G10600",
        austenitize_temp_c=830,
        critical_cooling_rate_martensite_c_s=400.0,
        critical_cooling_rate_bainite_c_s=30.0,
        hardness_at_critical_rates={"Martensite": 65, "Bainite": 50, "Pearlite": 30},
        source="ASM Atlas CCT 1977",
    ),

    "G10800": CCTDiagram(
        steel_name="SAE 1080",
        steel_uns="G10800",
        austenitize_temp_c=800,
        critical_cooling_rate_martensite_c_s=500.0,
        critical_cooling_rate_bainite_c_s=20.0,
        hardness_at_critical_rates={"Martensite": 67, "Bainite": 55, "Pearlite": 32},
        source="ASM Atlas CCT 1977",
    ),

    "G41300": CCTDiagram(
        steel_name="SAE 4130",
        steel_uns="G41300",
        austenitize_temp_c=871,
        critical_cooling_rate_martensite_c_s=30.0,    # oil quench sufficient
        critical_cooling_rate_bainite_c_s=5.0,
        hardness_at_critical_rates={"Martensite": 56, "Bainite": 43, "Pearlite": 27},
        source="ASM Atlas CCT 1977",
    ),

    "G41400": CCTDiagram(
        steel_name="SAE 4140",
        steel_uns="G41400",
        austenitize_temp_c=871,
        critical_cooling_rate_martensite_c_s=15.0,
        critical_cooling_rate_bainite_c_s=2.0,
        hardness_at_critical_rates={"Martensite": 60, "Bainite": 47, "Pearlite": 30},
        source="ASM Atlas CCT 1977",
    ),

    "G43400": CCTDiagram(
        steel_name="SAE 4340",
        steel_uns="G43400",
        austenitize_temp_c=871,
        critical_cooling_rate_martensite_c_s=5.0,     # excellent hardenability
        critical_cooling_rate_bainite_c_s=0.5,
        hardness_at_critical_rates={"Martensite": 60, "Bainite": 50, "Pearlite": 35},
        source="ASM Atlas CCT 1977",
    ),

    "G86200": CCTDiagram(
        steel_name="SAE 8620",
        steel_uns="G86200",
        austenitize_temp_c=871,
        critical_cooling_rate_martensite_c_s=60.0,
        critical_cooling_rate_bainite_c_s=10.0,
        hardness_at_critical_rates={"Martensite": 48, "Bainite": 38, "Pearlite": 22},
        source="ASM Atlas CCT 1977",
    ),

    "G86400": CCTDiagram(
        steel_name="SAE 8640",
        steel_uns="G86400",
        austenitize_temp_c=860,
        critical_cooling_rate_martensite_c_s=20.0,
        critical_cooling_rate_bainite_c_s=3.0,
        hardness_at_critical_rates={"Martensite": 58, "Bainite": 46, "Pearlite": 28},
        source="ASM Atlas CCT 1977",
    ),

    "G52986": CCTDiagram(
        steel_name="SAE 52100",
        steel_uns="G52986",
        austenitize_temp_c=850,
        critical_cooling_rate_martensite_c_s=50.0,
        critical_cooling_rate_bainite_c_s=5.0,
        hardness_at_critical_rates={"Martensite": 67, "Bainite": 58, "Pearlite": 38},
        source="ASM Atlas CCT 1977",
    ),

    "K21590": CCTDiagram(
        steel_name="2.25Cr-1Mo (P22)",
        steel_uns="K21590",
        austenitize_temp_c=980,
        critical_cooling_rate_martensite_c_s=1.0,
        critical_cooling_rate_bainite_c_s=0.05,
        hardness_at_critical_rates={"Martensite": 45, "Bainite": 35, "Pearlite": 22},
        source="EPRI TR-107011; ASTM A335 P22",
    ),

    "K90901": CCTDiagram(
        steel_name="9Cr-1Mo (P91)",
        steel_uns="K90901",
        austenitize_temp_c=1060,
        critical_cooling_rate_martensite_c_s=0.2,     # very high hardenability
        critical_cooling_rate_bainite_c_s=0.01,
        hardness_at_critical_rates={"Martensite": 48, "Bainite": 38, "Pearlite": 25},
        source="EPRI TR-107011; ASTM A335 P91",
    ),

    # ── Additional CCT entries ────────────────────────────────────────────

    "K02700_cct": CCTDiagram(
        steel_name="ASTM A516 Grade 70",
        steel_uns="K02700",
        austenitize_temp_c=900,
        critical_cooling_rate_martensite_c_s=40.0,   # water quench required
        critical_cooling_rate_bainite_c_s=10.0,
        hardness_at_critical_rates={"Martensite": 42, "Bainite": 33, "Pearlite": 18},
        source="ASM Atlas CCT 1977; ASTM A516",
    ),

    "K31820_cct": CCTDiagram(
        steel_name="HY-80 Naval Steel",
        steel_uns="K31820",
        austenitize_temp_c=899,
        critical_cooling_rate_martensite_c_s=8.0,
        critical_cooling_rate_bainite_c_s=1.0,
        hardness_at_critical_rates={"Martensite": 50, "Bainite": 40, "Pearlite": 25},
        source="MIL-S-16216; ASM Atlas CCT",
    ),

    "T20813_cct": CCTDiagram(
        steel_name="H13 Hot Work Tool Steel",
        steel_uns="T20813",
        austenitize_temp_c=1025,
        critical_cooling_rate_martensite_c_s=1.5,
        critical_cooling_rate_bainite_c_s=0.05,
        hardness_at_critical_rates={"Martensite": 55, "Bainite": 46, "Pearlite": 30},
        source="ASM Handbook Vol 1; NADCA",
    ),

    "T30402_cct": CCTDiagram(
        steel_name="D2 Cold Work Tool Steel",
        steel_uns="T30402",
        austenitize_temp_c=1040,
        critical_cooling_rate_martensite_c_s=0.8,
        critical_cooling_rate_bainite_c_s=0.02,
        hardness_at_critical_rates={"Martensite": 62, "Bainite": 52, "Pearlite": 38},
        source="ASM Handbook Vol 1",
    ),

    "T11302_cct": CCTDiagram(
        steel_name="M2 High Speed Steel",
        steel_uns="T11302",
        austenitize_temp_c=1220,
        critical_cooling_rate_martensite_c_s=0.5,
        critical_cooling_rate_bainite_c_s=0.01,
        hardness_at_critical_rates={"Martensite": 65, "Bainite": 55, "Pearlite": 40},
        source="ASM Handbook Vol 1",
    ),

    "K12042_cct": CCTDiagram(
        steel_name="SA-508 Class 3 (Nuclear RPV)",
        steel_uns="K12042",
        austenitize_temp_c=870,
        critical_cooling_rate_martensite_c_s=3.0,
        critical_cooling_rate_bainite_c_s=0.2,
        hardness_at_critical_rates={"Martensite": 46, "Bainite": 36, "Pearlite": 22},
        source="ASME SA-508 / IAEA TECDOCs",
    ),

    "G41300_ttt": CCTDiagram(
        steel_name="SAE 4130 (Cr-Mo alloy steel)",
        steel_uns="G41300",
        austenitize_temp_c=871,
        critical_cooling_rate_martensite_c_s=12.0,
        critical_cooling_rate_bainite_c_s=1.5,
        hardness_at_critical_rates={"Martensite": 54, "Bainite": 42, "Pearlite": 26},
        source="ASM Atlas CCT 1977",
    ),

    "G93106_cct": CCTDiagram(
        steel_name="SAE 9310 (Ni-Cr-Mo case hardening)",
        steel_uns="G93106",
        austenitize_temp_c=871,
        critical_cooling_rate_martensite_c_s=5.0,
        critical_cooling_rate_bainite_c_s=0.3,
        hardness_at_critical_rates={"Martensite": 50, "Bainite": 40, "Pearlite": 25},
        source="ASM Atlas CCT 1977",
    ),

    "K51550_cct": CCTDiagram(
        steel_name="300M Ultra-High-Strength Steel",
        steel_uns="K51550",
        austenitize_temp_c=870,
        critical_cooling_rate_martensite_c_s=4.0,
        critical_cooling_rate_bainite_c_s=0.1,
        hardness_at_critical_rates={"Martensite": 60, "Bainite": 50, "Pearlite": 35},
        source="AFRL / ASM Handbook Vol 1",
    ),

    "G51600_cct": CCTDiagram(
        steel_name="SAE 5160 Spring Steel",
        steel_uns="G51600",
        austenitize_temp_c=870,
        critical_cooling_rate_martensite_c_s=10.0,
        critical_cooling_rate_bainite_c_s=0.8,
        hardness_at_critical_rates={"Martensite": 55, "Bainite": 43, "Pearlite": 26},
        source="ASM Atlas CCT 1977",
    ),

    "X65_pipeline_cct": CCTDiagram(
        steel_name="API 5L X65 Pipeline Steel (TMCP)",
        steel_uns="K03014",
        austenitize_temp_c=900,
        critical_cooling_rate_martensite_c_s=20.0,
        critical_cooling_rate_bainite_c_s=3.0,
        hardness_at_critical_rates={"Martensite": 40, "Bainite": 32, "Pearlite": 20},
        source="API 5L / TWI; IIW Doc",
    ),

    "S31803_cct": CCTDiagram(
        steel_name="2205 Duplex Stainless Steel",
        steel_uns="S31803",
        austenitize_temp_c=1050,
        critical_cooling_rate_martensite_c_s=0.1,   # austenite very stable
        critical_cooling_rate_bainite_c_s=0.01,
        hardness_at_critical_rates={"Martensite": 35, "Bainite": 28, "Pearlite": 22},
        source="ASM Specialty Handbook Stainless Steels",
    ),

    "S17400_cct": CCTDiagram(
        steel_name="17-4 PH Stainless Steel",
        steel_uns="S17400",
        austenitize_temp_c=1040,
        critical_cooling_rate_martensite_c_s=50.0,   # fast air cool or oil quench
        critical_cooling_rate_bainite_c_s=5.0,
        hardness_at_critical_rates={"Martensite": 45, "Bainite": 36, "Pearlite": 25},
        source="ASM Specialty Handbook Stainless Steels",
    ),

    "K51550_300M_cct": CCTDiagram(
        steel_name="300M (Si-modified 4340)",
        steel_uns="K51550",
        austenitize_temp_c=870,
        critical_cooling_rate_martensite_c_s=4.0,
        critical_cooling_rate_bainite_c_s=0.2,
        hardness_at_critical_rates={"Martensite": 62, "Bainite": 52, "Pearlite": 38},
        source="AFRL Report; ASM Handbook Vol 1",
    ),

    "K21590_cct": CCTDiagram(
        steel_name="P22 / T22 (2.25Cr-1Mo)",
        steel_uns="K21590",
        austenitize_temp_c=900,
        critical_cooling_rate_martensite_c_s=2.0,
        critical_cooling_rate_bainite_c_s=0.08,
        hardness_at_critical_rates={"Martensite": 44, "Bainite": 34, "Pearlite": 21},
        source="EPRI TR-107011; ASTM A335 P22",
    ),
}


# ---------------------------------------------------------------------------
# SECTION 5: Charpy / DBTT helper data
# ---------------------------------------------------------------------------

@dataclass
class DBTTData:
    """Ductile-brittle transition temperature data (Charpy V-notch)."""
    material: str
    dbtt_15ftlb_c: float    # 15 ft-lb (20 J) transition temperature, deg C
    dbtt_35ftlb_c: float    # 35 ft-lb (47 J) transition temperature, deg C
    upper_shelf_j: float    # upper shelf energy, J
    lower_shelf_j: float    # lower shelf energy, J
    test_standard: str      # e.g. "ASTM E23"
    notes: str


DBTT_DATABASE: list[DBTTData] = [
    DBTTData(
        material="A36 Structural Steel",
        dbtt_15ftlb_c=+15.0,
        dbtt_35ftlb_c=+25.0,
        upper_shelf_j=80.0,
        lower_shelf_j=5.0,
        test_standard="ASTM E23",
        notes="Hot-rolled plate, as-rolled condition; DBTT varies with thickness and heat",
    ),
    DBTTData(
        material="A516-70 (normalized)",
        dbtt_15ftlb_c=-10.0,
        dbtt_35ftlb_c=0.0,
        upper_shelf_j=120.0,
        lower_shelf_j=5.0,
        test_standard="ASTM E23",
        notes="Pressure vessel plate, normalized; suitable for moderate low-temp service",
    ),
    DBTTData(
        material="A516-70 (normalized, impact tested)",
        dbtt_15ftlb_c=-30.0,
        dbtt_35ftlb_c=-18.0,
        upper_shelf_j=150.0,
        lower_shelf_j=5.0,
        test_standard="ASTM E23",
        notes="Impact-tested (Supplementary Requirement S5); better toughness via heat control",
    ),
    DBTTData(
        material="A333 Gr.6",
        dbtt_15ftlb_c=-55.0,
        dbtt_35ftlb_c=-40.0,
        upper_shelf_j=120.0,
        lower_shelf_j=6.0,
        test_standard="ASTM E23",
        notes="Low-temperature service pipe; Mn-Mo steel designed for -50°C service",
    ),
    DBTTData(
        material="SA-350 LF2 (Class 1)",
        dbtt_15ftlb_c=-50.0,
        dbtt_35ftlb_c=-35.0,
        upper_shelf_j=110.0,
        lower_shelf_j=5.0,
        test_standard="ASTM E23",
        notes="Flanges and fittings for low-temp service; 20 J required at -46°C per code",
    ),
    DBTTData(
        material="A553 Type I (9% Nickel Steel)",
        dbtt_15ftlb_c=-196.0,   # below liquid nitrogen temperature
        dbtt_35ftlb_c=-180.0,
        upper_shelf_j=180.0,
        lower_shelf_j=8.0,
        test_standard="ASTM E23",
        notes="LNG service; no classical DBTT in service range; austenite films arrest cleavage",
    ),
    DBTTData(
        material="SA-387 Gr.22 Cl.2 (P22)",
        dbtt_15ftlb_c=+20.0,
        dbtt_35ftlb_c=+35.0,
        upper_shelf_j=60.0,
        lower_shelf_j=4.0,
        test_standard="ASTM E23",
        notes="2.25Cr-1Mo creep-temperature steel; not impact-critical in design; PWHT required",
    ),
    DBTTData(
        material="SA-335 P91 (Grade 91)",
        dbtt_15ftlb_c=-20.0,
        dbtt_35ftlb_c=-5.0,
        upper_shelf_j=80.0,
        lower_shelf_j=5.0,
        test_standard="ASTM E23",
        notes="9Cr-1Mo-V; tempered martensite; PWHT at 730-760°C required for toughness",
    ),
    DBTTData(
        material="4340 Steel (Q&T, 1000 MPa)",
        dbtt_15ftlb_c=-40.0,
        dbtt_35ftlb_c=-25.0,
        upper_shelf_j=100.0,
        lower_shelf_j=6.0,
        test_standard="ASTM E23",
        notes="Quenched and tempered to ~1000 MPa UTS; temper embrittlement risk if 350-550°C range",
    ),
    DBTTData(
        material="304L Stainless Steel",
        dbtt_15ftlb_c=-200.0,   # nominal below test range — no DBTT
        dbtt_35ftlb_c=-200.0,
        upper_shelf_j=250.0,
        lower_shelf_j=50.0,
        test_standard="ASTM E23",
        notes="Austenitic FCC — no ductile-brittle transition; excellent cryogenic toughness",
    ),
    DBTTData(
        material="316L Stainless Steel",
        dbtt_15ftlb_c=-200.0,
        dbtt_35ftlb_c=-200.0,
        upper_shelf_j=280.0,
        lower_shelf_j=50.0,
        test_standard="ASTM E23",
        notes="Austenitic FCC with Mo; no DBTT; superior cryogenic toughness vs 304L",
    ),
    DBTTData(
        material="2205 Duplex Stainless Steel",
        dbtt_15ftlb_c=-50.0,
        dbtt_35ftlb_c=-30.0,
        upper_shelf_j=150.0,
        lower_shelf_j=10.0,
        test_standard="ASTM E23",
        notes="Duplex ferritic-austenitic; ferrite phase limits low-temp use; min service ~-40°C",
    ),
    DBTTData(
        material="2507 Super Duplex Stainless Steel",
        dbtt_15ftlb_c=-20.0,
        dbtt_35ftlb_c=-5.0,
        upper_shelf_j=100.0,
        lower_shelf_j=8.0,
        test_standard="ASTM E23",
        notes="Higher ferrite content than 2205; narrower low-temp window; embrittlement above 300°C",
    ),

    # ── Additional DBTT entries ───────────────────────────────────────────────

    DBTTData("A333 Grade 6", -60.0, -45.0, 180.0, 10.0, "ASTM E23",
             "Low-temperature piping grade; Mn-Mo composition; rated to -50°C service"),
    DBTTData("A333 Grade 1", -45.0, -30.0, 160.0, 8.0, "ASTM E23",
             "Low-temperature piping; carbon-manganese steel for -45°C service"),
    DBTTData("A553 Type I (9% Ni)", -196.0, -180.0, 220.0, 15.0, "ASTM E23",
             "LNG cryogenic service; 9% Ni austenite films arrest cleavage at -196°C"),
    DBTTData("A710 Grade A", -80.0, -65.0, 190.0, 12.0, "ASTM E23",
             "HSLA low-temperature; Cu-Ni-Cr precipitation hardened; good toughness"),
    DBTTData("HY-80", -120.0, -100.0, 200.0, 15.0, "MIL-STD-2149",
             "Naval structural steel; excellent low-temp toughness; tempered martensite"),
    DBTTData("HY-100", -100.0, -80.0, 195.0, 12.0, "MIL-STD-2149",
             "Naval structural; higher strength than HY-80; reduced toughness at -100°C"),
    DBTTData("API 5L X65 (normalized)", -20.0, -5.0, 170.0, 8.0, "API 5L Annex D",
             "Linepipe, normalized; acceptable at -20°C per ASME B31.8"),
    DBTTData("API 5L X65 (TMCP)", -40.0, -25.0, 185.0, 10.0, "API 5L Annex D",
             "Thermomechanically controlled process; improved toughness to -40°C"),
    DBTTData("API 5L X80", -30.0, -15.0, 175.0, 9.0, "API 5L Annex D",
             "High-strength pipeline; TMCP processed; lower toughness than X65 at low temp"),
    DBTTData("SA-508 Class 3", -30.0, -15.0, 190.0, 12.0, "ASME Code",
             "Nuclear reactor pressure vessel; Ni-Mo-Cr low-alloy; RTNDT determined by Charpy+drop-weight"),
    DBTTData("SA-533 Grade B", -25.0, -10.0, 185.0, 11.0, "ASME Code",
             "Nuclear RPV plate; Mn-Mo-Ni; RTNDT required per 10 CFR 50 Appendix G"),
    DBTTData("430 Ferritic SS", 20.0, 40.0, 80.0, 5.0, "ASTM E23",
             "Ferritic stainless; BCC structure; marked DBTT at room temperature; avoid sub-zero"),
    DBTTData("444 Ferritic SS", -20.0, 0.0, 100.0, 6.0, "ASTM E23",
             "Stabilised ferritic SS (Ti+Nb); lower DBTT than 430 due to grain refining"),
    DBTTData("2205 Duplex (wrought)", -50.0, -35.0, 160.0, 10.0, "ASTM E23",
             "Duplex ferritic-austenitic; ferrite phase limits use; min recommended -40°C"),
    DBTTData("F22 (2.25Cr-1Mo)", -20.0, -5.0, 150.0, 8.0, "ASME Code",
             "Cr-Mo forgings for elevated temperature; not suited for cryogenic service"),
    DBTTData("F91 (9Cr-1Mo-V)", -30.0, -15.0, 140.0, 7.0, "ASME Code",
             "P91 grade; tempered martensite; PWHT essential for adequate toughness"),
    DBTTData("A36 Carbon Steel", 0.0, 15.0, 140.0, 6.0, "ASTM E23",
             "Structural carbon steel; poor toughness below 0°C; ASTM min -20°C impact not required"),
    DBTTData("A572 Grade 50", -10.0, 5.0, 155.0, 8.0, "ASTM E23",
             "HSLA structural; slightly better toughness than A36 due to niobium grain refinement"),
    DBTTData("Maraging 250", -100.0, -80.0, 170.0, 20.0, "ASTM E23",
             "18Ni maraging steel, 250-ksi grade; excellent toughness at low temperature"),
    DBTTData("300M", -80.0, -60.0, 165.0, 18.0, "ASTM E23",
             "Ultra-high-strength Si-modified 4340; good low-temp toughness for aerospace"),
    DBTTData("4340", -60.0, -40.0, 160.0, 15.0, "ASTM E23",
             "High-strength alloy steel; Q&T to ~1000 MPa UTS; temper embrittlement risk"),
    DBTTData("17-4PH H900", -40.0, -20.0, 130.0, 10.0, "ASTM E23",
             "PH stainless in H900 condition; acceptable toughness to -40°C; avoid H1025+"),
]


# ---------------------------------------------------------------------------
# SECTION 6: Tempering response (Hollomon-Jaffe)
# ---------------------------------------------------------------------------

def tempering_hardness(initial_hrc: float, temp_c: float, time_h: float = 2.0,
                       C: float = 0.40) -> float:
    """
    Estimate as-tempered hardness using the Hollomon-Jaffe tempering parameter.

    Hollomon-Jaffe parameter:
        P = T * (C_HJ + log10(t)) x 1e-3
    where:
        T    = temperature in Rankine (°R = °C * 9/5 + 491.67)
        t    = time in hours
        C_HJ = 20 (dimensionless constant, typical for medium-carbon steels)

    Approximate hardness drop:
        HRC_tempered ≈ HRC_initial - 0.0025 * P²  (empirical fit)

    Parameters
    ----------
    initial_hrc : as-quenched hardness (HRC)
    temp_c      : tempering temperature (deg C)
    time_h      : tempering time (hours); default 2 h
    C           : carbon content, wt% (not used explicitly here but reserved
                  for future C_HJ adjustments)

    Returns
    -------
    Tempered hardness in HRC.
    """
    C_HJ = 20.0
    temp_r = temp_c * 9.0 / 5.0 + 491.67   # convert to Rankine
    t = max(time_h, 1e-6)
    P = temp_r * (C_HJ + math.log10(t)) * 1e-3
    hrc_tempered = initial_hrc - 0.0025 * P ** 2
    return max(round(hrc_tempered, 1), 0.0)


# ---------------------------------------------------------------------------
# Convenience: predict dominant microstructure from cooling rate
# ---------------------------------------------------------------------------

def predict_microstructure(cooling_rate_c_s: float, uns: str) -> str:
    """
    Predict dominant microstructure based on cooling rate (°C/s) and UNS grade.

    Uses CCT_DATA critical rates if the grade is in the database, otherwise
    falls back to generic plain-carbon thresholds.

    Parameters
    ----------
    cooling_rate_c_s : cooling rate in °C/s (positive value)
    uns              : UNS designation string (e.g. "G43400")

    Returns
    -------
    String describing dominant microstructure.
    """
    if uns in CCT_DATA:
        cct = CCT_DATA[uns]
        if cooling_rate_c_s >= cct.critical_cooling_rate_martensite_c_s:
            return "Martensite (fully hardened)"
        elif cooling_rate_c_s >= cct.critical_cooling_rate_bainite_c_s:
            return "Bainite (intermediate)"
        else:
            return "Ferrite + Pearlite (soft / normalised)"
    else:
        # Generic plain-carbon defaults
        if cooling_rate_c_s >= 200:
            return "Martensite"
        elif cooling_rate_c_s >= 30:
            return "Bainite"
        else:
            return "Ferrite + Pearlite"
