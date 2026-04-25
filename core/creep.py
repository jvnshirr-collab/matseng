"""
Creep life prediction: Larson-Miller (Kelvin calibrated), Monkman-Grant, Robinson rule.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Optional

from core.exceptions import CalculationError, InvalidInputError, MaterialNotFoundError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class RuptureResult:
    alloy: str
    stress_mpa: float
    temp_c: float
    rupture_hours: float
    lmp: float
    creep_regime: str


@dataclass
class MonkmanGrantResult:
    rupture_hours: float
    min_creep_rate_per_hr: float
    C_mg: float
    m_mg: float


@dataclass
class RobinsonResult:
    damage_sum: float
    passed: bool
    remaining_life_fraction: float


class LarsonMillerCurve:
    """
    Larson-Miller Parameter curve calibrated in KELVIN.
    LMP = T(K) * (C + log10(tr))
    Points list: [(stress_mpa, LMP), ...] in descending stress order.
    LMP values should be in range ~17,000 - 28,000 for typical steels.
    """

    def __init__(self, name: str, C: float, points: list[tuple[float, float]]):
        self.name = name
        self.C = C
        self._pts = sorted(points, key=lambda p: p[1])

    def rupture_life(self, stress_mpa: float, temp_c: float) -> RuptureResult:
        if stress_mpa <= 0:
            raise InvalidInputError("Stress must be positive")
        T_K = temp_c + 273.15

        stresses = [p[0] for p in self._pts]
        lmps = [p[1] for p in self._pts]

        pairs = sorted(zip(stresses, lmps), key=lambda x: x[0], reverse=True)
        s_list = [p[0] for p in pairs]
        l_list = [p[1] for p in pairs]

        if stress_mpa >= s_list[0]:
            if len(s_list) < 2:
                lmp = l_list[0]
            else:
                ds = s_list[0] - s_list[1]
                dl = l_list[0] - l_list[1]
                lmp = l_list[0] + dl / ds * (stress_mpa - s_list[0]) if ds != 0 else l_list[0]
        elif stress_mpa <= s_list[-1]:
            if len(s_list) < 2:
                lmp = l_list[-1]
            else:
                n = len(s_list)
                ds = s_list[n - 2] - s_list[n - 1]
                dl = l_list[n - 2] - l_list[n - 1]
                lmp = l_list[-1] + dl / ds * (stress_mpa - s_list[-1]) if ds != 0 else l_list[-1]
        else:
            lmp = l_list[-1]
            for i in range(len(s_list) - 1):
                if s_list[i + 1] <= stress_mpa <= s_list[i]:
                    frac = (math.log10(stress_mpa) - math.log10(s_list[i + 1])) / \
                           (math.log10(s_list[i]) - math.log10(s_list[i + 1]))
                    lmp = l_list[i + 1] + frac * (l_list[i] - l_list[i + 1])
                    break

        exponent = lmp / T_K - self.C
        if exponent > 30:
            log.warning("Creep exponent very large - check LM curve calibration",
                        exponent=exponent, alloy=self.name)
        tr = 10.0 ** exponent

        if tr < 1:
            regime = "Short-term (< 1h) - stress too high for this temperature"
        elif tr < 1000:
            regime = "Short-term creep service (< 1,000h)"
        elif tr < 100_000:
            regime = "Medium-term service (1,000-100,000h)"
        else:
            regime = "Long-term service (> 100,000h)"

        log.debug("Creep rupture life", alloy=self.name, stress=stress_mpa,
                  temp_c=temp_c, lmp=round(lmp, 1), hours=round(tr, 0))
        return RuptureResult(
            alloy=self.name,
            stress_mpa=stress_mpa,
            temp_c=temp_c,
            rupture_hours=round(tr, 1),
            lmp=round(lmp, 1),
            creep_regime=regime,
        )


# Pre-built Larson-Miller curves (Kelvin calibrated)
# At 600C (873K) with C=20: LMP = 873*(20+log10(tr))
# For tr=100,000h: LMP = 873*25 = 21,825
# All LMP values are in range 17,000-28,000

LM_CURVES: dict[str, LarsonMillerCurve] = {
    "316L": LarsonMillerCurve(
        name="316L Stainless Steel", C=18,
        points=[
            (200, 17_800), (150, 18_800), (100, 19_900),
            (70, 20_800), (50, 21_700), (30, 22_900), (20, 24_000),
        ],
    ),
    "Gr22_2.25Cr1Mo": LarsonMillerCurve(
        name="2.25Cr-1Mo (Grade 22)", C=20,
        points=[
            (200, 18_200), (150, 19_200), (100, 20_200),
            (70, 21_100), (50, 21_900), (30, 23_100), (20, 24_200),
        ],
    ),
    "IN625": LarsonMillerCurve(
        name="Inconel 625", C=17,
        points=[
            (400, 19_000), (300, 20_000), (200, 21_200),
            (150, 22_000), (100, 23_000), (70, 24_000), (50, 25_000),
        ],
    ),
    "IN718": LarsonMillerCurve(
        name="Inconel 718", C=16,
        points=[
            (600, 18_500), (500, 19_200), (400, 20_100),
            (300, 21_200), (200, 22_400), (150, 23_300), (100, 24_500),
        ],
    ),
    "Grade91_9Cr1Mo": LarsonMillerCurve(
        name="9Cr-1Mo-V (Grade 91)", C=20,
        points=[
            (200, 18_500), (150, 19_600), (100, 20_700),
            (80, 21_200), (60, 21_900), (40, 22_800),
            (30, 23_500), (20, 24_500),
        ],
    ),
    "Alloy800H": LarsonMillerCurve(
        name="Alloy 800H", C=18,
        points=[
            (150, 18_800), (100, 19_900), (70, 21_000),
            (50, 22_000), (30, 23_300), (20, 24_500), (15, 25_500),
        ],
    ),
    "P91_9Cr1MoV": LarsonMillerCurve(
        name="SA-335 P91 / 9Cr-1Mo-V (Grade 91)", C=30,
        points=[
            (200, 23_000), (160, 24_000), (130, 24_800),
            (100, 25_600), (80, 26_200), (60, 27_000),
            (40, 27_900), (25, 28_900),
        ],
    ),
    "P92_9Cr2MoW": LarsonMillerCurve(
        name="SA-335 P92 / 9Cr-2Mo-W (Grade 92)", C=30,
        points=[
            (220, 23_100), (180, 23_900), (140, 24_700),
            (110, 25_500), (85, 26_200), (65, 27_000),
            (45, 27_900), (30, 28_800),
        ],
    ),
    "SS304H": LarsonMillerCurve(
        name="304H Stainless Steel (high carbon)", C=17,
        points=[
            (150, 18_200), (100, 19_500), (70, 20_600),
            (50, 21_600), (35, 22_600), (25, 23_600), (18, 24_600),
        ],
    ),
    "SS347H": LarsonMillerCurve(
        name="347H Stainless Steel (Nb-stabilised)", C=17,
        points=[
            (160, 18_300), (110, 19_400), (75, 20_500),
            (55, 21_400), (40, 22_400), (28, 23_400), (20, 24_400),
        ],
    ),
    "IN617": LarsonMillerCurve(
        name="Inconel / Alloy 617 (Ni-Co-Cr-Mo)", C=20,
        points=[
            (350, 20_000), (280, 21_000), (210, 22_000),
            (150, 23_000), (100, 24_000), (70, 25_000), (50, 26_000),
        ],
    ),
    "Gr11_1Cr0.5Mo": LarsonMillerCurve(
        name="SA-335 P11 / 1.25Cr-0.5Mo (Grade 11)", C=20,
        points=[
            (140, 18_500), (100, 19_600), (70, 20_600),
            (50, 21_600), (35, 22_600), (25, 23_600),
        ],
    ),
    "Alloy800": LarsonMillerCurve(
        name="Alloy 800 / Incoloy 800", C=18,
        points=[
            (100, 18_500), (70, 19_700), (50, 20_700),
            (35, 21_700), (25, 22_700), (18, 23_700),
        ],
    ),
    "Waspaloy": LarsonMillerCurve(
        name="Waspaloy (Ni-Cr-Co-Mo superalloy)", C=20,
        points=[
            (600, 20_000), (500, 21_000), (400, 22_000),
            (300, 23_000), (200, 24_200), (150, 25_000), (100, 26_000),
        ],
    ),

    # ── Ferritic Cr-Mo steels ─────────────────────────────────────────
    "P5_5Cr0.5Mo": LarsonMillerCurve(
        name="P5 / T5 (5Cr-0.5Mo)", C=20.0,
        points=[
            (200, 19_200), (150, 20_100), (100, 21_000),
            (80, 21_600), (60, 22_400), (40, 23_500),
        ],
    ),
    "P9_9Cr1Mo": LarsonMillerCurve(
        name="P9 / T9 (9Cr-1Mo original)", C=20.0,
        points=[
            (200, 19_800), (150, 20_600), (100, 21_500),
            (80, 22_000), (60, 22_800), (40, 23_800),
        ],
    ),
    "P23_2.25CrWV": LarsonMillerCurve(
        name="P23 (2.25Cr-1.6W-V-Nb)", C=20.0,
        points=[
            (200, 20_200), (150, 21_000), (100, 22_000),
            (80, 22_600), (60, 23_400), (40, 24_500),
        ],
    ),

    # ── High-alloy austenitic stainless steels ────────────────────────
    "SS310H": LarsonMillerCurve(
        name="310H Stainless Steel", C=17.0,
        points=[
            (150, 21_500), (100, 22_500), (80, 23_100),
            (60, 23_900), (40, 25_000), (25, 26_200),
        ],
    ),
    "SS321H": LarsonMillerCurve(
        name="321H Stainless Steel", C=17.0,
        points=[
            (150, 20_800), (100, 21_800), (80, 22_400),
            (60, 23_200), (40, 24_300), (25, 25_500),
        ],
    ),

    # ── Nickel superalloys ────────────────────────────────────────────
    "Haynes230": LarsonMillerCurve(
        name="Haynes 230 (Ni-Cr-W-Mo)", C=18.0,
        points=[
            (300, 20_500), (200, 21_500), (150, 22_200),
            (100, 23_200), (70, 24_000), (50, 24_900),
        ],
    ),
    "Haynes282": LarsonMillerCurve(
        name="Haynes 282 (Ni-Cr-Co-Mo)", C=18.0,
        points=[
            (400, 20_800), (300, 21_600), (200, 22_500),
            (150, 23_200), (100, 24_100), (70, 25_000),
        ],
    ),
    "MarM247": LarsonMillerCurve(
        name="Mar-M 247 (Ni superalloy, cast)", C=19.0,
        points=[
            (600, 20_500), (500, 21_200), (400, 22_000),
            (300, 22_900), (200, 24_000), (150, 24_900),
        ],
    ),
    "Alloy617creep": LarsonMillerCurve(
        name="Alloy 617 (Ni-Cr-Co-Mo) creep", C=18.0,
        points=[
            (300, 21_000), (200, 22_000), (150, 22_700),
            (100, 23_700), (70, 24_500), (50, 25_400),
        ],
    ),
    "IN625creep": LarsonMillerCurve(
        name="Inconel 625 creep", C=18.0,
        points=[
            (300, 20_200), (200, 21_200), (150, 21_900),
            (100, 22_900), (70, 23_700), (50, 24_600),
        ],
    ),

    # ── Heat-resistant cast alloys ────────────────────────────────────
    "CastHP": LarsonMillerCurve(
        name="Cast HP (25Cr-35Ni)", C=16.0,
        points=[
            (100, 21_000), (80, 21_800), (60, 22_600),
            (40, 23_600), (25, 24_800), (15, 26_000),
        ],
    ),
    "CastHK": LarsonMillerCurve(
        name="Cast HK (25Cr-20Ni)", C=16.0,
        points=[
            (100, 20_500), (80, 21_300), (60, 22_100),
            (40, 23_100), (25, 24_300), (15, 25_500),
        ],
    ),

    # ── Other high-temperature alloys ─────────────────────────────────
    "RA330": LarsonMillerCurve(
        name="RA 330 (35Ni-19Cr)", C=17.0,
        points=[
            (120, 20_800), (90, 21_600), (70, 22_300),
            (50, 23_200), (35, 24_100), (20, 25_300),
        ],
    ),
    "Alloy800HT": LarsonMillerCurve(
        name="Alloy 800HT (high Ti+Al)", C=17.5,
        points=[
            (150, 20_500), (100, 21_500), (80, 22_100),
            (60, 22_900), (40, 24_000), (25, 25_200),
        ],
    ),

    # ── Additional ferritic / bainitic Cr-Mo steels ───────────────────
    "P1_0.5Mo": LarsonMillerCurve(
        name="P1 / T1 (0.5Mo seamless tube)", C=20.0,
        points=[
            (130, 18_200), (100, 19_000), (70, 19_900),
            (50, 20_800), (35, 21_700), (25, 22_600),
        ],
    ),
    "P2_0.5Cr0.5Mo": LarsonMillerCurve(
        name="P2 / T2 (0.5Cr-0.5Mo)", C=20.0,
        points=[
            (150, 18_600), (110, 19_400), (80, 20_200),
            (60, 21_000), (40, 22_000), (28, 22_900),
        ],
    ),
    "P12_1Cr0.5Mo": LarsonMillerCurve(
        name="P12 / T12 (1Cr-0.5Mo)", C=20.0,
        points=[
            (160, 18_900), (120, 19_700), (90, 20_500),
            (65, 21_300), (45, 22_200), (30, 23_200),
        ],
    ),
    "P36_SA508_Cl3": LarsonMillerCurve(
        name="SA-508 Cl.3 low-alloy HT vessel steel", C=20.0,
        points=[
            (180, 19_500), (140, 20_200), (100, 21_000),
            (75, 21_700), (55, 22_500), (35, 23_500),
        ],
    ),

    # ── Advanced martensitic steels ───────────────────────────────────
    "P93_9CrWCoVNb": LarsonMillerCurve(
        name="P93 (9Cr-W-Co-V-Nb, advanced USC)", C=30.0,
        points=[
            (240, 23_500), (200, 24_200), (160, 24_900),
            (130, 25_600), (100, 26_300), (70, 27_200),
            (50, 28_100),
        ],
    ),
    "VM12_SHC": LarsonMillerCurve(
        name="VM12-SHC (12Cr-0.4Mo-2W-Co-VNbCuB)", C=28.0,
        points=[
            (200, 22_800), (160, 23_600), (130, 24_300),
            (100, 25_100), (75, 25_900), (55, 26_800),
        ],
    ),

    # ── High-temperature austenitic stainless steels ──────────────────
    "SS316H": LarsonMillerCurve(
        name="316H Stainless Steel (high carbon, creep)", C=17.0,
        points=[
            (160, 19_000), (110, 20_000), (80, 20_900),
            (60, 21_800), (40, 22_900), (25, 24_100),
        ],
    ),
    "SS310S": LarsonMillerCurve(
        name="310S Stainless Steel (25Cr-20Ni)", C=17.0,
        points=[
            (140, 21_200), (100, 22_100), (75, 22_900),
            (55, 23_700), (35, 24_800), (22, 26_000),
        ],
    ),
    "Alloy20_Carpenter": LarsonMillerCurve(
        name="Alloy 20 / Carpenter 20 (Ni-Cr-Mo-Cu)", C=17.5,
        points=[
            (120, 19_500), (90, 20_400), (65, 21_300),
            (45, 22_200), (30, 23_200), (20, 24_300),
        ],
    ),

    # ── Cobalt base alloys ────────────────────────────────────────────
    "Haynes25_L605": LarsonMillerCurve(
        name="Haynes 25 / L-605 (Co-Cr-W-Ni)", C=20.0,
        points=[
            (350, 21_000), (280, 21_900), (210, 22_800),
            (160, 23_600), (120, 24_400), (80, 25_400),
        ],
    ),

    # ── More nickel superalloys ───────────────────────────────────────
    "IN100": LarsonMillerCurve(
        name="IN-100 (Ni-Cr-Co-Mo-Al-Ti)", C=20.0,
        points=[
            (700, 21_500), (580, 22_200), (460, 23_000),
            (350, 23_900), (250, 24_900), (180, 25_800),
        ],
    ),
    "Rene80": LarsonMillerCurve(
        name="Rene 80 (Ni superalloy, equiaxed cast)", C=19.5,
        points=[
            (600, 21_800), (500, 22_500), (400, 23_300),
            (300, 24_200), (200, 25_200), (150, 26_000),
        ],
    ),
    "CMSX4": LarsonMillerCurve(
        name="CMSX-4 (2nd-gen single crystal Ni superalloy)", C=20.0,
        points=[
            (800, 23_000), (650, 23_800), (500, 24_600),
            (380, 25_400), (280, 26_300), (200, 27_200),
        ],
    ),
    "MarM200": LarsonMillerCurve(
        name="Mar-M 200 (directionally solidified)", C=19.5,
        points=[
            (700, 22_000), (560, 22_800), (440, 23_600),
            (330, 24_500), (240, 25_400), (170, 26_300),
        ],
    ),

    # ── Refractory alloys ─────────────────────────────────────────────
    "TZM_moly": LarsonMillerCurve(
        name="TZM (Mo-0.5Ti-0.1Zr) refractory alloy", C=22.0,
        points=[
            (400, 22_000), (300, 23_000), (200, 24_200),
            (140, 25_200), (90, 26_300), (60, 27_500),
        ],
    ),

    # ── Nickel-iron precipitation-hardened ────────────────────────────
    "IN706": LarsonMillerCurve(
        name="Inconel 706 (Ni-Fe-Cr, disk alloy)", C=17.5,
        points=[
            (500, 19_500), (400, 20_300), (310, 21_200),
            (230, 22_200), (170, 23_100), (120, 24_100),
        ],
    ),
    "Alloy263": LarsonMillerCurve(
        name="Nimonic C-263 (Ni-Cr-Co-Mo)", C=18.5,
        points=[
            (400, 20_400), (320, 21_200), (250, 22_000),
            (190, 22_800), (140, 23_600), (100, 24_500),
        ],
    ),
}


def monkman_grant(
    min_creep_rate_per_hr: float,
    C_mg: float = 0.14,
    m_mg: float = 1.0,
) -> MonkmanGrantResult:
    """Monkman-Grant: tr * eps_min^m = C_mg."""
    if min_creep_rate_per_hr <= 0:
        raise InvalidInputError("Minimum creep rate must be positive")
    tr = C_mg / (min_creep_rate_per_hr ** m_mg)
    return MonkmanGrantResult(
        rupture_hours=round(tr, 1),
        min_creep_rate_per_hr=min_creep_rate_per_hr,
        C_mg=C_mg, m_mg=m_mg,
    )


def robinson_life_fraction(loading_blocks: list[dict]) -> RobinsonResult:
    """Robinson rule: sum(t_i / tr_i) < 1."""
    damage = sum(b["hours"] / b["rupture_hours"] for b in loading_blocks
                 if b["rupture_hours"] > 0)
    return RobinsonResult(
        damage_sum=round(damage, 6),
        passed=damage < 1.0,
        remaining_life_fraction=max(0.0, round(1.0 - damage, 6)),
    )
