"""
Fatigue analysis: S-N curves, mean stress corrections, Miner's rule, Paris law.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import CalculationError, InvalidInputError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class SNResult:
    stress_amplitude_mpa: float
    cycles_to_failure: float
    log_cycles: float
    curve_name: str
    infinite_life: bool


@dataclass
class GoodmanResult:
    mean_stress_mpa: float
    alternating_stress_mpa: float
    criterion: str
    safety_factor: float
    passed: bool


@dataclass
class MinersResult:
    damage_sum: float
    passed: bool
    remaining_life_fraction: float
    cycle_blocks: list[dict]


@dataclass
class ParisResult:
    initial_crack_mm: float
    final_crack_mm: float
    cycles: float
    da_dN_at_start: float


@dataclass
class SNcurve:
    name: str
    ultimate_strength_mpa: Optional[float]  # None for code-based weld classes
    endurance_limit_mpa: Optional[float]
    slope_b: float        # log(S) vs log(N) slope (negative)
    ref_cycles: float     # reference cycles (usually 10^6)
    ref_stress_mpa: float # stress at ref_cycles

    def cycles(self, stress_amplitude_mpa: float) -> SNResult:
        if stress_amplitude_mpa <= 0:
            raise InvalidInputError("Stress amplitude must be positive")

        if self.endurance_limit_mpa and stress_amplitude_mpa <= self.endurance_limit_mpa:
            return SNResult(
                stress_amplitude_mpa=stress_amplitude_mpa,
                cycles_to_failure=float('inf'),
                log_cycles=float('inf'),
                curve_name=self.name,
                infinite_life=True,
            )

        # S-N: N = N_ref * (S_ref / S)^(1/b)  where b is negative
        if self.slope_b == 0:
            raise CalculationError("S-N slope cannot be zero")
        exponent = 1.0 / abs(self.slope_b)
        n = self.ref_cycles * (self.ref_stress_mpa / stress_amplitude_mpa) ** exponent
        n = max(1.0, n)
        return SNResult(
            stress_amplitude_mpa=stress_amplitude_mpa,
            cycles_to_failure=n,
            log_cycles=math.log10(n),
            curve_name=self.name,
            infinite_life=False,
        )


# Pre-built S-N curves
SN_CURVES = {
    "steel_smooth": SNcurve(
        name="Steel (smooth, R=-1)",
        ultimate_strength_mpa=800,
        endurance_limit_mpa=400,
        slope_b=-0.085,
        ref_cycles=1e6,
        ref_stress_mpa=400,
    ),
    "steel_notched": SNcurve(
        name="Steel (notched, Kt=2)",
        ultimate_strength_mpa=800,
        endurance_limit_mpa=200,
        slope_b=-0.1,
        ref_cycles=1e6,
        ref_stress_mpa=200,
    ),
    "aluminum_smooth": SNcurve(
        name="Aluminum (smooth, R=-1)",
        ultimate_strength_mpa=450,
        endurance_limit_mpa=None,  # Al has no true endurance limit
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=140,
    ),
    "weld_class_d": SNcurve(
        name="Weld Class D (BS 7608)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,  # slope m=3
        ref_cycles=1e6,
        ref_stress_mpa=68,
    ),
    "weld_class_e": SNcurve(
        name="Weld Class E (BS 7608)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=1e6,
        ref_stress_mpa=53,
    ),

    # ----------------------------------------------------------------
    # BS 7608:2014+A1:2015 weld detail classes (m=3, ref at 2e6 cycles)
    # ----------------------------------------------------------------
    "bs7608_B": SNcurve(
        name="BS 7608 Class B (weld detail)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=70,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=100,
    ),
    "bs7608_C": SNcurve(
        name="BS 7608 Class C (weld detail)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=53,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=78,
    ),
    "bs7608_D": SNcurve(
        name="BS 7608 Class D (weld detail, 2e6 ref)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=36,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=53,
    ),
    "bs7608_E": SNcurve(
        name="BS 7608 Class E (weld detail, 2e6 ref)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=29,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=47,
    ),
    "bs7608_F": SNcurve(
        name="BS 7608 Class F (weld detail)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=25,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=40,
    ),
    "bs7608_F2": SNcurve(
        name="BS 7608 Class F2 (weld detail)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=23,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=35,
    ),
    "bs7608_G": SNcurve(
        name="BS 7608 Class G (weld detail)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=18,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=29,
    ),
    "bs7608_W": SNcurve(
        name="BS 7608 Class W (weld detail)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=8,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=25,
    ),
    "bs7608_T": SNcurve(
        name="BS 7608 Class T (tubular joint)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=36,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=53,
    ),
    "bs7608_S": SNcurve(
        name="BS 7608 Class S (shear, m=5)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=82,
        slope_b=-0.2,
        ref_cycles=2e6,
        ref_stress_mpa=103,
    ),

    # ----------------------------------------------------------------
    # ASME Section VIII Div 2 fatigue design curves (Table 3-F.1)
    # ----------------------------------------------------------------
    "asme_carbon_steel": SNcurve(
        name="ASME Sec VIII Div 2 - Carbon/Low-Alloy Steel",
        ultimate_strength_mpa=550,
        endurance_limit_mpa=207,
        slope_b=-0.2,
        ref_cycles=1e4,
        ref_stress_mpa=345,
    ),
    "asme_stainless_steel": SNcurve(
        name="ASME Sec VIII Div 2 - Austenitic Stainless Steel",
        ultimate_strength_mpa=480,
        endurance_limit_mpa=207,
        slope_b=-0.2,
        ref_cycles=1e4,
        ref_stress_mpa=310,
    ),
    "asme_high_alloy": SNcurve(
        name="ASME Sec VIII Div 2 - Nickel High Alloy",
        ultimate_strength_mpa=900,
        endurance_limit_mpa=None,
        slope_b=-0.18,
        ref_cycles=1e4,
        ref_stress_mpa=480,
    ),

    # ----------------------------------------------------------------
    # Material-specific S-N curves (smooth bar, R=-1, from literature)
    # ----------------------------------------------------------------
    "ss316l_smooth": SNcurve(
        name="316L Stainless Steel (smooth, R=-1)",
        ultimate_strength_mpa=485,
        endurance_limit_mpa=210,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=210,
    ),
    "in625_smooth": SNcurve(
        name="Inconel 625 (smooth, R=-1)",
        ultimate_strength_mpa=827,
        endurance_limit_mpa=None,
        slope_b=-0.09,
        ref_cycles=1e7,
        ref_stress_mpa=330,
    ),
    "ti64_smooth": SNcurve(
        name="Ti-6Al-4V (smooth, R=-1)",
        ultimate_strength_mpa=950,
        endurance_limit_mpa=510,
        slope_b=-0.08,
        ref_cycles=1e7,
        ref_stress_mpa=510,
    ),
    "al7075_t6_smooth": SNcurve(
        name="7075-T6 Aluminum (smooth, R=-1)",
        ultimate_strength_mpa=572,
        endurance_limit_mpa=None,
        slope_b=-0.11,
        ref_cycles=1e7,
        ref_stress_mpa=230,
    ),
    "al6061_t6_smooth": SNcurve(
        name="6061-T6 Aluminum (smooth, R=-1)",
        ultimate_strength_mpa=310,
        endurance_limit_mpa=None,
        slope_b=-0.12,
        ref_cycles=1e7,
        ref_stress_mpa=96,
    ),
    "api5l_x65_smooth": SNcurve(
        name="API 5L X65 Pipeline Steel (smooth, R=-1)",
        ultimate_strength_mpa=530,
        endurance_limit_mpa=220,
        slope_b=-0.089,
        ref_cycles=1e6,
        ref_stress_mpa=220,
    ),
    "hs_steel_notched": SNcurve(
        name="High-Strength Steel (notched, Kt=2)",
        ultimate_strength_mpa=1200,
        endurance_limit_mpa=280,
        slope_b=-0.08,
        ref_cycles=1e6,
        ref_stress_mpa=280,
    ),
    "cast_iron_smooth": SNcurve(
        name="Gray Cast Iron (smooth, no true endurance limit)",
        ultimate_strength_mpa=250,
        endurance_limit_mpa=None,
        slope_b=-0.15,
        ref_cycles=1e7,
        ref_stress_mpa=80,
    ),

    # ----------------------------------------------------------------
    # Titanium alloys
    # ----------------------------------------------------------------
    "Ti6Al4V_R-1": SNcurve(
        name="Ti-6Al-4V (smooth, R=-1, fully reversed)",
        ultimate_strength_mpa=950,
        endurance_limit_mpa=480,
        slope_b=-0.1,
        ref_cycles=1e6,
        ref_stress_mpa=480,
    ),
    "Ti6Al4V_R01": SNcurve(
        name="Ti-6Al-4V (smooth, R=0.1, mean tensile)",
        ultimate_strength_mpa=950,
        endurance_limit_mpa=420,
        slope_b=-0.1,
        ref_cycles=1e6,
        ref_stress_mpa=420,
    ),
    "Ti6Al4V_seawater": SNcurve(
        name="Ti-6Al-4V (seawater environment)",
        ultimate_strength_mpa=950,
        endurance_limit_mpa=350,
        slope_b=-0.11,
        ref_cycles=1e6,
        ref_stress_mpa=350,
    ),

    # ----------------------------------------------------------------
    # Nickel superalloys — multi R-ratio
    # ----------------------------------------------------------------
    "IN625_R-1": SNcurve(
        name="Inconel 625 (smooth, R=-1)",
        ultimate_strength_mpa=965,
        endurance_limit_mpa=420,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=420,
    ),
    "IN625_R01": SNcurve(
        name="Inconel 625 (smooth, R=0.1)",
        ultimate_strength_mpa=965,
        endurance_limit_mpa=370,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=370,
    ),
    "IN718_R-1": SNcurve(
        name="Inconel 718 (smooth, R=-1)",
        ultimate_strength_mpa=1380,
        endurance_limit_mpa=620,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=620,
    ),
    "IN718_R01": SNcurve(
        name="Inconel 718 (smooth, R=0.1)",
        ultimate_strength_mpa=1380,
        endurance_limit_mpa=550,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=550,
    ),

    # ----------------------------------------------------------------
    # Elevated temperature / Cr-Mo steels
    # ----------------------------------------------------------------
    "P91_elevated": SNcurve(
        name="P91 (9Cr-1Mo-V, elevated temperature)",
        ultimate_strength_mpa=585,
        endurance_limit_mpa=220,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=220,
    ),

    # ----------------------------------------------------------------
    # Stainless steels — duplex
    # ----------------------------------------------------------------
    "2205_duplex": SNcurve(
        name="2205 Duplex Stainless Steel (smooth, R=-1)",
        ultimate_strength_mpa=800,
        endurance_limit_mpa=380,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=380,
    ),
    "2507_duplex": SNcurve(
        name="2507 Super Duplex Stainless Steel (smooth, R=-1)",
        ultimate_strength_mpa=900,
        endurance_limit_mpa=430,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=430,
    ),

    # ----------------------------------------------------------------
    # Alloy steels
    # ----------------------------------------------------------------
    "4140_steel": SNcurve(
        name="AISI 4140 (Q&T, smooth, R=-1)",
        ultimate_strength_mpa=1000,
        endurance_limit_mpa=500,
        slope_b=-0.1,
        ref_cycles=1e6,
        ref_stress_mpa=500,
    ),
    "4340_steel": SNcurve(
        name="AISI 4340 (Q&T, smooth, R=-1)",
        ultimate_strength_mpa=1240,
        endurance_limit_mpa=620,
        slope_b=-0.1,
        ref_cycles=1e6,
        ref_stress_mpa=620,
    ),
    "300M_steel": SNcurve(
        name="300M Ultra-High-Strength Steel (smooth, R=-1)",
        ultimate_strength_mpa=1900,
        endurance_limit_mpa=760,
        slope_b=-0.085,
        ref_cycles=1e6,
        ref_stress_mpa=760,
    ),
    "HY80_steel": SNcurve(
        name="HY-80 Naval Steel (smooth, R=-1)",
        ultimate_strength_mpa=690,
        endurance_limit_mpa=345,
        slope_b=-0.1,
        ref_cycles=1e6,
        ref_stress_mpa=345,
    ),
    "A516_Gr70": SNcurve(
        name="ASTM A516 Grade 70 (smooth, R=-1)",
        ultimate_strength_mpa=485,
        endurance_limit_mpa=200,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=200,
    ),

    # ----------------------------------------------------------------
    # Cast iron / cast alloys
    # ----------------------------------------------------------------
    "gray_cast_iron": SNcurve(
        name="Gray Cast Iron (smooth, R=-1)",
        ultimate_strength_mpa=260,
        endurance_limit_mpa=110,
        slope_b=-0.12,
        ref_cycles=1e6,
        ref_stress_mpa=110,
    ),
    "ductile_iron_65_45": SNcurve(
        name="Ductile Iron 65-45 (smooth, R=-1)",
        ultimate_strength_mpa=450,
        endurance_limit_mpa=190,
        slope_b=-0.11,
        ref_cycles=1e6,
        ref_stress_mpa=190,
    ),

    # ----------------------------------------------------------------
    # ASME code design curves
    # ----------------------------------------------------------------
    "ASME_III_carbon_steel": SNcurve(
        name="ASME Section III Carbon Steel design curve",
        ultimate_strength_mpa=550,
        endurance_limit_mpa=195,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=195,
    ),
    "ASME_III_stainless": SNcurve(
        name="ASME Section III Austenitic Stainless design curve",
        ultimate_strength_mpa=620,
        endurance_limit_mpa=260,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=260,
    ),
    "ASME_VIII_Div2_CS_300": SNcurve(
        name="ASME VIII Div 2 Carbon Steel (Su≤550 MPa) design curve",
        ultimate_strength_mpa=550,
        endurance_limit_mpa=195,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=195,
    ),

    # ----------------------------------------------------------------
    # DNV offshore fatigue curves (in-air, Nref=1e7, slope m=3 → b=-0.1)
    # ----------------------------------------------------------------
    "DNV_B1": SNcurve(
        name="DNV GL B1 weld class (in-air)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=280,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=280,
    ),
    "DNV_C1": SNcurve(
        name="DNV GL C1 weld class (in-air)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=210,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=210,
    ),
    "DNV_D1": SNcurve(
        name="DNV GL D weld class (in-air)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=180,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=180,
    ),
    "DNV_E1": SNcurve(
        name="DNV GL E weld class (in-air)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=150,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=150,
    ),
    "DNV_F1": SNcurve(
        name="DNV GL F weld class (in-air)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=120,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=120,
    ),
    "DNV_F3": SNcurve(
        name="DNV GL F3 weld class (in-air)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=100,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=100,
    ),
    "DNV_G1": SNcurve(
        name="DNV GL G weld class (in-air)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=90,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=90,
    ),
    "DNV_W1": SNcurve(
        name="DNV GL W weld class (in-air)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=71,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=71,
    ),

    # ----------------------------------------------------------------
    # API pipeline fatigue curves
    # ----------------------------------------------------------------
    "API_5L_X65_base": SNcurve(
        name="API 5L X65 base metal (smooth, R=-1)",
        ultimate_strength_mpa=530,
        endurance_limit_mpa=245,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=245,
    ),
    "API_5L_X65_weld": SNcurve(
        name="API 5L X65 girth weld (R=-1)",
        ultimate_strength_mpa=530,
        endurance_limit_mpa=180,
        slope_b=-0.1,
        ref_cycles=1e6,
        ref_stress_mpa=180,
    ),
    "API_5L_X80_base": SNcurve(
        name="API 5L X80 base metal (smooth, R=-1)",
        ultimate_strength_mpa=620,
        endurance_limit_mpa=285,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=285,
    ),

    # ================================================================
    # EXPANSION BLOCK — pushing S-N curves to 100 total
    # ================================================================

    # ----------------------------------------------------------------
    # Additional aluminum alloys — multi R-ratio and environment
    # ----------------------------------------------------------------
    "al2024_t3_smooth": SNcurve(
        name="2024-T3 Aluminum (smooth, R=-1)",
        ultimate_strength_mpa=483,
        endurance_limit_mpa=None,
        slope_b=-0.11,
        ref_cycles=1e7,
        ref_stress_mpa=138,
    ),
    "al2024_t3_notched": SNcurve(
        name="2024-T3 Aluminum (notched, Kt=3)",
        ultimate_strength_mpa=483,
        endurance_limit_mpa=None,
        slope_b=-0.13,
        ref_cycles=1e7,
        ref_stress_mpa=80,
    ),
    "al2024_t3_seawater": SNcurve(
        name="2024-T3 Aluminum (seawater, R=-1)",
        ultimate_strength_mpa=483,
        endurance_limit_mpa=None,
        slope_b=-0.14,
        ref_cycles=1e7,
        ref_stress_mpa=90,
    ),
    "al7050_t7451": SNcurve(
        name="7050-T7451 Aluminum (smooth, R=-1)",
        ultimate_strength_mpa=524,
        endurance_limit_mpa=None,
        slope_b=-0.10,
        ref_cycles=1e7,
        ref_stress_mpa=155,
    ),
    "al6082_t6_smooth": SNcurve(
        name="6082-T6 Aluminum (smooth, R=-1)",
        ultimate_strength_mpa=310,
        endurance_limit_mpa=None,
        slope_b=-0.115,
        ref_cycles=1e7,
        ref_stress_mpa=96,
    ),
    "al5083_h116": SNcurve(
        name="5083-H116 Aluminum (smooth, marine, R=-1)",
        ultimate_strength_mpa=303,
        endurance_limit_mpa=None,
        slope_b=-0.12,
        ref_cycles=1e7,
        ref_stress_mpa=85,
    ),
    "al_weld_class_D": SNcurve(
        name="Aluminum Weld Class D (Eurocode 9 detail)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=36,
    ),
    "al_weld_class_E": SNcurve(
        name="Aluminum Weld Class E (Eurocode 9 detail)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=28,
    ),

    # ----------------------------------------------------------------
    # Additional titanium alloys
    # ----------------------------------------------------------------
    "Ti6Al4V_ELI_R-1": SNcurve(
        name="Ti-6Al-4V ELI (smooth, R=-1, medical grade)",
        ultimate_strength_mpa=860,
        endurance_limit_mpa=450,
        slope_b=-0.095,
        ref_cycles=1e7,
        ref_stress_mpa=450,
    ),
    "Ti6Al4V_notched_Kt2": SNcurve(
        name="Ti-6Al-4V (notched, Kt=2, R=-1)",
        ultimate_strength_mpa=950,
        endurance_limit_mpa=310,
        slope_b=-0.11,
        ref_cycles=1e6,
        ref_stress_mpa=310,
    ),
    "Ti_CP_grade2": SNcurve(
        name="Commercially Pure Ti Grade 2 (smooth, R=-1)",
        ultimate_strength_mpa=345,
        endurance_limit_mpa=200,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=200,
    ),
    "Ti3Al2_5V": SNcurve(
        name="Ti-3Al-2.5V (smooth, R=-1)",
        ultimate_strength_mpa=620,
        endurance_limit_mpa=310,
        slope_b=-0.095,
        ref_cycles=1e7,
        ref_stress_mpa=310,
    ),

    # ----------------------------------------------------------------
    # Nickel superalloys — additional grades
    # ----------------------------------------------------------------
    "Waspaloy_R-1": SNcurve(
        name="Waspaloy (smooth, R=-1, RT)",
        ultimate_strength_mpa=1275,
        endurance_limit_mpa=590,
        slope_b=-0.085,
        ref_cycles=1e6,
        ref_stress_mpa=590,
    ),
    "Rene41_R-1": SNcurve(
        name="Rene 41 (smooth, R=-1)",
        ultimate_strength_mpa=1420,
        endurance_limit_mpa=620,
        slope_b=-0.085,
        ref_cycles=1e6,
        ref_stress_mpa=620,
    ),
    "Haynes230_R-1_870C": SNcurve(
        name="Haynes 230 (smooth, R=-1, 870°C)",
        ultimate_strength_mpa=400,
        endurance_limit_mpa=None,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=200,
    ),
    "IN617_R-1_900C": SNcurve(
        name="Inconel 617 (smooth, R=-1, 900°C)",
        ultimate_strength_mpa=390,
        endurance_limit_mpa=None,
        slope_b=-0.10,
        ref_cycles=1e6,
        ref_stress_mpa=185,
    ),

    # ----------------------------------------------------------------
    # Stainless steels — additional grades and conditions
    # ----------------------------------------------------------------
    "ss304_smooth": SNcurve(
        name="304 Stainless Steel (smooth, R=-1)",
        ultimate_strength_mpa=515,
        endurance_limit_mpa=240,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=240,
    ),
    "ss316_smooth": SNcurve(
        name="316 Stainless Steel (smooth, R=-1)",
        ultimate_strength_mpa=515,
        endurance_limit_mpa=220,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=220,
    ),
    "ss316l_notched": SNcurve(
        name="316L Stainless Steel (notched, Kt=2, R=-1)",
        ultimate_strength_mpa=485,
        endurance_limit_mpa=None,
        slope_b=-0.11,
        ref_cycles=1e6,
        ref_stress_mpa=140,
    ),
    "ss316l_seawater": SNcurve(
        name="316L Stainless Steel (seawater, R=-1)",
        ultimate_strength_mpa=485,
        endurance_limit_mpa=None,
        slope_b=-0.11,
        ref_cycles=1e6,
        ref_stress_mpa=150,
    ),
    "ss321_smooth": SNcurve(
        name="321 Stainless Steel (smooth, R=-1)",
        ultimate_strength_mpa=515,
        endurance_limit_mpa=230,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=230,
    ),
    "ss347_smooth": SNcurve(
        name="347 Stainless Steel (smooth, R=-1)",
        ultimate_strength_mpa=515,
        endurance_limit_mpa=235,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=235,
    ),
    "17_4PH_H900": SNcurve(
        name="17-4PH H900 Stainless (smooth, R=-1)",
        ultimate_strength_mpa=1310,
        endurance_limit_mpa=620,
        slope_b=-0.085,
        ref_cycles=1e6,
        ref_stress_mpa=620,
    ),
    "17_4PH_H1025": SNcurve(
        name="17-4PH H1025 Stainless (smooth, R=-1)",
        ultimate_strength_mpa=1070,
        endurance_limit_mpa=520,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=520,
    ),
    "15_5PH_H900": SNcurve(
        name="15-5PH H900 Stainless (smooth, R=-1)",
        ultimate_strength_mpa=1310,
        endurance_limit_mpa=600,
        slope_b=-0.085,
        ref_cycles=1e6,
        ref_stress_mpa=600,
    ),

    # ----------------------------------------------------------------
    # Additional alloy steels — aerospace and structural
    # ----------------------------------------------------------------
    "4140_notched_Kt2": SNcurve(
        name="AISI 4140 Q&T (notched, Kt=2, R=-1)",
        ultimate_strength_mpa=1000,
        endurance_limit_mpa=310,
        slope_b=-0.11,
        ref_cycles=1e6,
        ref_stress_mpa=310,
    ),
    "4140_R01": SNcurve(
        name="AISI 4140 Q&T (smooth, R=0.1)",
        ultimate_strength_mpa=1000,
        endurance_limit_mpa=440,
        slope_b=-0.10,
        ref_cycles=1e6,
        ref_stress_mpa=440,
    ),
    "4340_R01": SNcurve(
        name="AISI 4340 Q&T (smooth, R=0.1)",
        ultimate_strength_mpa=1240,
        endurance_limit_mpa=550,
        slope_b=-0.10,
        ref_cycles=1e6,
        ref_stress_mpa=550,
    ),
    "4340_notched": SNcurve(
        name="AISI 4340 Q&T (notched, Kt=3, R=-1)",
        ultimate_strength_mpa=1240,
        endurance_limit_mpa=380,
        slope_b=-0.10,
        ref_cycles=1e6,
        ref_stress_mpa=380,
    ),
    "D6AC_steel": SNcurve(
        name="D6AC Ultra-High-Strength Steel (smooth, R=-1)",
        ultimate_strength_mpa=1724,
        endurance_limit_mpa=700,
        slope_b=-0.09,
        ref_cycles=1e6,
        ref_stress_mpa=700,
    ),
    "A36_smooth": SNcurve(
        name="ASTM A36 Structural Steel (smooth, R=-1)",
        ultimate_strength_mpa=400,
        endurance_limit_mpa=180,
        slope_b=-0.10,
        ref_cycles=1e6,
        ref_stress_mpa=180,
    ),
    "A514_HSLA": SNcurve(
        name="ASTM A514 HSLA Steel T-1 (smooth, R=-1)",
        ultimate_strength_mpa=760,
        endurance_limit_mpa=365,
        slope_b=-0.095,
        ref_cycles=1e6,
        ref_stress_mpa=365,
    ),

    # ----------------------------------------------------------------
    # EN 1993 (Eurocode 3) structural weld detail categories
    # ----------------------------------------------------------------
    "EC3_FAT160": SNcurve(
        name="Eurocode 3 FAT 160 (unwelded base plate)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=74,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=160,
    ),
    "EC3_FAT125": SNcurve(
        name="Eurocode 3 FAT 125 (plain base metal)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=58,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=125,
    ),
    "EC3_FAT90": SNcurve(
        name="Eurocode 3 FAT 90 (butt weld ground flush)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=40,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=90,
    ),
    "EC3_FAT71": SNcurve(
        name="Eurocode 3 FAT 71 (butt weld as-welded)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=31,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=71,
    ),
    "EC3_FAT50": SNcurve(
        name="Eurocode 3 FAT 50 (fillet weld toe)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=23,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=50,
    ),
    "EC3_FAT36": SNcurve(
        name="Eurocode 3 FAT 36 (weld root / partial pen)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=16,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=36,
    ),

    # ----------------------------------------------------------------
    # IIW (International Institute of Welding) FAT classes
    # ----------------------------------------------------------------
    "IIW_FAT140": SNcurve(
        name="IIW FAT 140 (base metal, smooth surface)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=140,
    ),
    "IIW_FAT100": SNcurve(
        name="IIW FAT 100 (butt weld, ground flush, RT)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=100,
    ),
    "IIW_FAT80": SNcurve(
        name="IIW FAT 80 (butt weld, as-welded)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=80,
    ),
    "IIW_FAT63": SNcurve(
        name="IIW FAT 63 (fillet weld, transverse attachment)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=63,
    ),

    # ----------------------------------------------------------------
    # Cast materials
    # ----------------------------------------------------------------
    "cast_steel_smooth": SNcurve(
        name="Cast Carbon Steel (smooth, R=-1)",
        ultimate_strength_mpa=450,
        endurance_limit_mpa=180,
        slope_b=-0.11,
        ref_cycles=1e6,
        ref_stress_mpa=180,
    ),
    "ductile_iron_notched": SNcurve(
        name="Ductile Iron 65-45 (notched, Kt=2)",
        ultimate_strength_mpa=450,
        endurance_limit_mpa=None,
        slope_b=-0.13,
        ref_cycles=1e6,
        ref_stress_mpa=130,
    ),
    "ADI_grade1": SNcurve(
        name="Austempered Ductile Iron Grade 1 (smooth, R=-1)",
        ultimate_strength_mpa=900,
        endurance_limit_mpa=400,
        slope_b=-0.10,
        ref_cycles=1e6,
        ref_stress_mpa=400,
    ),

    # ----------------------------------------------------------------
    # Copper alloys
    # ----------------------------------------------------------------
    "cu_c11000_smooth": SNcurve(
        name="Copper C11000 ETP (smooth, R=-1)",
        ultimate_strength_mpa=220,
        endurance_limit_mpa=70,
        slope_b=-0.14,
        ref_cycles=1e8,
        ref_stress_mpa=70,
    ),
    "cu_brass_c26000": SNcurve(
        name="Cartridge Brass C26000 (smooth, R=-1)",
        ultimate_strength_mpa=340,
        endurance_limit_mpa=110,
        slope_b=-0.12,
        ref_cycles=1e8,
        ref_stress_mpa=110,
    ),
    "cu_al_bronze": SNcurve(
        name="Aluminum Bronze C63000 (smooth, R=-1)",
        ultimate_strength_mpa=690,
        endurance_limit_mpa=220,
        slope_b=-0.11,
        ref_cycles=1e7,
        ref_stress_mpa=220,
    ),

    # ----------------------------------------------------------------
    # Magnesium alloys
    # ----------------------------------------------------------------
    "mg_AZ31B_smooth": SNcurve(
        name="Mg AZ31B (smooth, R=-1)",
        ultimate_strength_mpa=262,
        endurance_limit_mpa=90,
        slope_b=-0.14,
        ref_cycles=1e7,
        ref_stress_mpa=90,
    ),
    "mg_AZ91D_smooth": SNcurve(
        name="Mg AZ91D die cast (smooth, R=-1)",
        ultimate_strength_mpa=230,
        endurance_limit_mpa=70,
        slope_b=-0.15,
        ref_cycles=1e7,
        ref_stress_mpa=70,
    ),

    # ----------------------------------------------------------------
    # DNV seawater cathodically protected curves
    # ----------------------------------------------------------------
    "DNV_B1_seawater_CP": SNcurve(
        name="DNV GL B1 weld class (seawater, cathodic protection)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=None,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=190,
    ),
    "DNV_C1_seawater_CP": SNcurve(
        name="DNV GL C1 weld class (seawater, cathodic protection)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=None,
        slope_b=-0.1,
        ref_cycles=1e7,
        ref_stress_mpa=149,
    ),
    "DNV_D1_seawater_free": SNcurve(
        name="DNV GL D weld class (seawater, free corrosion)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=None,
        slope_b=-0.125,
        ref_cycles=1e7,
        ref_stress_mpa=120,
    ),
    "DNV_tubular_T": SNcurve(
        name="DNV GL T tubular joint (in-air)",
        ultimate_strength_mpa=600,
        endurance_limit_mpa=None,
        slope_b=-0.25,
        ref_cycles=1e7,
        ref_stress_mpa=80,
    ),

    # ----------------------------------------------------------------
    # ASME VIII Div 2 extended curves
    # ----------------------------------------------------------------
    "asme_VIII_high_strength": SNcurve(
        name="ASME Sec VIII Div 2 - High Strength Steel (Su > 550 MPa)",
        ultimate_strength_mpa=690,
        endurance_limit_mpa=240,
        slope_b=-0.18,
        ref_cycles=1e4,
        ref_stress_mpa=420,
    ),
    "asme_VIII_bolting": SNcurve(
        name="ASME Sec VIII Div 2 - Bolting (SA-193 B7)",
        ultimate_strength_mpa=1000,
        endurance_limit_mpa=320,
        slope_b=-0.13,
        ref_cycles=1e6,
        ref_stress_mpa=320,
    ),

    # ----------------------------------------------------------------
    # NORSOK N-006 offshore
    # ----------------------------------------------------------------
    "NORSOK_C": SNcurve(
        name="NORSOK N-006 Class C (in-air, structural)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=73,
    ),
    "NORSOK_D": SNcurve(
        name="NORSOK N-006 Class D (in-air, weld)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=52,
    ),
    "NORSOK_E": SNcurve(
        name="NORSOK N-006 Class E (in-air, weld toe)",
        ultimate_strength_mpa=None,
        endurance_limit_mpa=None,
        slope_b=-0.333,
        ref_cycles=2e6,
        ref_stress_mpa=46,
    ),
}


def goodman_criterion(
    mean_mpa: float,
    alternating_mpa: float,
    ultimate_mpa: float,
    yield_mpa: float,
) -> GoodmanResult:
    """Modified Goodman mean stress correction."""
    if ultimate_mpa <= 0 or yield_mpa <= 0:
        raise InvalidInputError("Strengths must be positive")
    endurance = ultimate_mpa * 0.5  # approximate endurance limit
    # Goodman: Sa/Se + Sm/Su = 1/SF
    denominator = alternating_mpa / endurance + mean_mpa / ultimate_mpa
    sf = 1.0 / denominator if denominator > 0 else float('inf')
    return GoodmanResult(
        mean_stress_mpa=mean_mpa,
        alternating_stress_mpa=alternating_mpa,
        criterion="Goodman",
        safety_factor=round(sf, 3),
        passed=sf >= 1.0,
    )


def gerber_criterion(
    mean_mpa: float,
    alternating_mpa: float,
    ultimate_mpa: float,
) -> GoodmanResult:
    """Gerber parabolic criterion."""
    endurance = ultimate_mpa * 0.5
    ratio = mean_mpa / ultimate_mpa
    # Gerber: Sa/Se + (Sm/Su)^2 = 1
    sa_limit = endurance * (1 - ratio ** 2)
    sf = sa_limit / alternating_mpa if alternating_mpa > 0 else float('inf')
    return GoodmanResult(
        mean_stress_mpa=mean_mpa,
        alternating_stress_mpa=alternating_mpa,
        criterion="Gerber",
        safety_factor=round(sf, 3),
        passed=sf >= 1.0,
    )


def soderberg_criterion(
    mean_mpa: float,
    alternating_mpa: float,
    yield_mpa: float,
) -> GoodmanResult:
    """Soderberg (most conservative)."""
    endurance = yield_mpa * 0.5
    denom = alternating_mpa / endurance + mean_mpa / yield_mpa
    sf = 1.0 / denom if denom > 0 else float('inf')
    return GoodmanResult(
        mean_stress_mpa=mean_mpa,
        alternating_stress_mpa=alternating_mpa,
        criterion="Soderberg",
        safety_factor=round(sf, 3),
        passed=sf >= 1.0,
    )


def miners_rule(cycle_blocks: list[dict]) -> MinersResult:
    """
    Miner's rule cumulative damage.
    cycle_blocks: list of {"stress_mpa": float, "cycles_applied": float, "curve": SNcurve}
    """
    damage = 0.0
    processed = []
    for block in cycle_blocks:
        sa = block["stress_mpa"]
        n_applied = block["cycles_applied"]
        curve: SNcurve = block["curve"]
        result = curve.cycles(sa)
        if result.infinite_life:
            n_failure = float('inf')
            d = 0.0
        else:
            n_failure = result.cycles_to_failure
            d = n_applied / n_failure
        damage += d
        processed.append({
            "stress_mpa": sa,
            "cycles_applied": n_applied,
            "cycles_to_failure": n_failure,
            "damage_fraction": d,
        })

    return MinersResult(
        damage_sum=round(damage, 6),
        passed=damage < 1.0,
        remaining_life_fraction=max(0.0, round(1.0 - damage, 6)),
        cycle_blocks=processed,
    )


def paris_crack_growth(
    initial_crack_mm: float,
    final_crack_mm: float,
    delta_k_range_func,  # callable(a_mm) -> ΔK in MPa√m
    C: float,
    m: float,
    da_step_mm: float = 0.01,
) -> ParisResult:
    """
    Paris law: da/dN = C * ΔK^m
    Integrate from initial to final crack size.
    """
    if initial_crack_mm >= final_crack_mm:
        raise InvalidInputError("Final crack must be larger than initial crack")
    a = initial_crack_mm
    N = 0.0
    dk_start = delta_k_range_func(a)
    da_dN_start = C * (dk_start ** m)

    while a < final_crack_mm:
        step = min(da_step_mm, final_crack_mm - a)
        dk = delta_k_range_func(a)
        if dk <= 0:
            raise CalculationError(f"ΔK ≤ 0 at a={a:.3f} mm")
        da_dN = C * (dk ** m)
        if da_dN <= 0:
            raise CalculationError("Paris law da/dN ≤ 0")
        N += step / da_dN
        a += step

    return ParisResult(
        initial_crack_mm=initial_crack_mm,
        final_crack_mm=final_crack_mm,
        cycles=round(N, 0),
        da_dN_at_start=da_dN_start,
    )
