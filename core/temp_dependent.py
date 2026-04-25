"""
Temperature-dependent material properties:
11 alloys from -196 C to 1000 C, 8 properties each.
"""
from __future__ import annotations
from dataclasses import dataclass

from core.exceptions import InvalidInputError, MaterialNotFoundError
from core.logging import get_logger

log = get_logger(__name__)


@dataclass
class TempPropertyCurve:
    alloy: str
    property_name: str
    temperatures: list[float]
    values: list[float]
    unit: str

    def at_temp(self, temp_c: float) -> float:
        temps = self.temperatures
        vals = self.values
        if temp_c <= temps[0]:
            return vals[0]
        if temp_c >= temps[-1]:
            return vals[-1]
        for i in range(len(temps) - 1):
            if temps[i] <= temp_c <= temps[i + 1]:
                frac = (temp_c - temps[i]) / (temps[i + 1] - temps[i])
                return vals[i] + frac * (vals[i + 1] - vals[i])
        return vals[-1]


@dataclass
class MaterialTempData:
    uns: str
    name: str
    curves: dict[str, TempPropertyCurve]

    def get_property(self, prop_name: str, temp_c: float) -> float:
        if prop_name not in self.curves:
            raise InvalidInputError(f"Property '{prop_name}' not available for {self.uns}")
        return self.curves[prop_name].at_temp(temp_c)


def _mc(alloy, prop, temps, vals, unit):
    return TempPropertyCurve(alloy=alloy, property_name=prop,
                             temperatures=temps, values=vals, unit=unit)


_T = [-196, -100, 20, 100, 200, 300, 400, 500, 600]

TEMP_MATERIAL_DB: dict[str, MaterialTempData] = {
    "S31603": MaterialTempData("S31603", "316L Stainless Steel", {
        "yield_mpa": _mc("S31603", "yield_mpa", _T,
            [380, 280, 170, 150, 140, 130, 120, 115, 110], "MPa"),
        "tensile_mpa": _mc("S31603", "tensile_mpa", _T,
            [760, 620, 485, 430, 400, 375, 350, 330, 315], "MPa"),
        "elastic_modulus_gpa": _mc("S31603", "elastic_modulus_gpa", _T,
            [210, 206, 193, 190, 183, 175, 167, 159, 150], "GPa"),
        "conductivity_w_mk": _mc("S31603", "conductivity_w_mk",
            [-196, 20, 100, 300, 500, 700], [11, 15, 16, 19, 22, 26], "W/m-K"),
        "expansion_1e6_per_c": _mc("S31603", "expansion_1e6_per_c",
            [20, 100, 200, 300, 400, 500, 600],
            [15.9, 16.5, 17.0, 17.5, 18.0, 18.4, 18.8], "um/m-K"),
    }),
    "K02501": MaterialTempData("K02501", "A516-70 Carbon Steel", {
        "yield_mpa": _mc("K02501", "yield_mpa",
            [-196, -100, 20, 100, 200, 300, 400, 450, 500],
            [450, 350, 260, 230, 210, 190, 170, 150, 130], "MPa"),
        "tensile_mpa": _mc("K02501", "tensile_mpa",
            [-196, -100, 20, 100, 200, 300, 400, 450, 500],
            [650, 520, 485, 460, 440, 420, 380, 340, 300], "MPa"),
        "elastic_modulus_gpa": _mc("K02501", "elastic_modulus_gpa",
            [-196, 20, 100, 200, 300, 400, 500],
            [215, 200, 196, 190, 182, 172, 158], "GPa"),
        "conductivity_w_mk": _mc("K02501", "conductivity_w_mk",
            [20, 100, 200, 300, 400, 500], [51, 49, 47, 44, 40, 36], "W/m-K"),
        "expansion_1e6_per_c": _mc("K02501", "expansion_1e6_per_c",
            [20, 100, 200, 300, 400, 500],
            [11.7, 12.1, 12.6, 13.1, 13.5, 14.0], "um/m-K"),
    }),
    "K21590": MaterialTempData("K21590", "2.25Cr-1Mo (Grade 22)", {
        "yield_mpa": _mc("K21590", "yield_mpa",
            [20, 100, 200, 300, 400, 500, 550, 600],
            [310, 290, 270, 250, 230, 200, 185, 165], "MPa"),
        "tensile_mpa": _mc("K21590", "tensile_mpa",
            [20, 100, 200, 300, 400, 500, 550, 600],
            [515, 490, 465, 445, 420, 380, 340, 310], "MPa"),
        "elastic_modulus_gpa": _mc("K21590", "elastic_modulus_gpa",
            [20, 100, 200, 300, 400, 500, 600],
            [210, 206, 200, 193, 185, 174, 162], "GPa"),
    }),
    "K91560": MaterialTempData("K91560", "9Cr-1Mo-V (Grade 91)", {
        "yield_mpa": _mc("K91560", "yield_mpa",
            [20, 100, 200, 300, 400, 500, 550, 600, 650],
            [415, 395, 365, 340, 315, 285, 260, 230, 190], "MPa"),
        "tensile_mpa": _mc("K91560", "tensile_mpa",
            [20, 100, 200, 300, 400, 500, 550, 600, 650],
            [585, 560, 530, 510, 485, 445, 415, 370, 300], "MPa"),
        "elastic_modulus_gpa": _mc("K91560", "elastic_modulus_gpa",
            [20, 100, 200, 300, 400, 500, 600],
            [215, 210, 205, 198, 190, 180, 168], "GPa"),
    }),
    "N06625": MaterialTempData("N06625", "Inconel 625", {
        "yield_mpa": _mc("N06625", "yield_mpa",
            [-196, 20, 100, 200, 300, 400, 500, 600, 700, 800],
            [550, 414, 380, 358, 345, 338, 330, 315, 285, 230], "MPa"),
        "tensile_mpa": _mc("N06625", "tensile_mpa",
            [-196, 20, 100, 200, 300, 400, 500, 600, 700, 800],
            [1050, 827, 800, 772, 758, 744, 730, 703, 651, 570], "MPa"),
        "elastic_modulus_gpa": _mc("N06625", "elastic_modulus_gpa",
            [-196, 20, 100, 200, 300, 400, 500, 600],
            [220, 208, 204, 199, 193, 187, 180, 172], "GPa"),
    }),
    "N07718": MaterialTempData("N07718", "Inconel 718", {
        "yield_mpa": _mc("N07718", "yield_mpa",
            [-196, 20, 100, 200, 300, 400, 500, 600, 650],
            [1240, 1100, 1070, 1040, 1010, 980, 930, 830, 720], "MPa"),
        "tensile_mpa": _mc("N07718", "tensile_mpa",
            [-196, 20, 100, 200, 300, 400, 500, 600, 650],
            [1490, 1380, 1350, 1310, 1280, 1240, 1175, 1040, 900], "MPa"),
        "elastic_modulus_gpa": _mc("N07718", "elastic_modulus_gpa",
            [20, 100, 200, 300, 400, 500, 600],
            [200, 196, 190, 184, 178, 170, 162], "GPa"),
    }),
    "R56400": MaterialTempData("R56400", "Ti-6Al-4V", {
        "yield_mpa": _mc("R56400", "yield_mpa",
            [-196, 20, 100, 200, 300, 400, 500],
            [1350, 880, 820, 740, 640, 500, 280], "MPa"),
        "tensile_mpa": _mc("R56400", "tensile_mpa",
            [-196, 20, 100, 200, 300, 400, 500],
            [1520, 950, 890, 810, 700, 565, 320], "MPa"),
        "elastic_modulus_gpa": _mc("R56400", "elastic_modulus_gpa",
            [20, 100, 200, 300, 400, 500],
            [114, 110, 104, 96, 87, 74], "GPa"),
    }),
    "A96061": MaterialTempData("A96061", "AA6061-T6", {
        "yield_mpa": _mc("A96061", "yield_mpa",
            [-196, -100, 20, 100, 150, 200, 250, 300],
            [450, 340, 276, 255, 205, 130, 75, 45], "MPa"),
        "tensile_mpa": _mc("A96061", "tensile_mpa",
            [-196, -100, 20, 100, 150, 200, 250, 300],
            [540, 410, 310, 290, 240, 165, 100, 65], "MPa"),
        "elastic_modulus_gpa": _mc("A96061", "elastic_modulus_gpa",
            [-196, 20, 100, 200, 300],
            [78, 69, 67, 63, 54], "GPa"),
    }),
    "S32205": MaterialTempData("S32205", "2205 Duplex Stainless Steel", {
        "yield_mpa": _mc("S32205", "yield_mpa",
            [-100, 20, 100, 200, 300, 400],
            [680, 450, 410, 380, 350, 320], "MPa"),
        "tensile_mpa": _mc("S32205", "tensile_mpa",
            [-100, 20, 100, 200, 300, 400],
            [870, 620, 590, 560, 520, 490], "MPa"),
        "elastic_modulus_gpa": _mc("S32205", "elastic_modulus_gpa",
            [20, 100, 200, 300, 400],
            [200, 196, 190, 183, 175], "GPa"),
    }),
    "G41400": MaterialTempData("G41400", "AISI 4140 Alloy Steel", {
        "yield_mpa": _mc("G41400", "yield_mpa",
            [-196, 20, 100, 200, 300, 400, 500],
            [1500, 690, 650, 610, 560, 480, 360], "MPa"),
        "tensile_mpa": _mc("G41400", "tensile_mpa",
            [-196, 20, 100, 200, 300, 400, 500],
            [1800, 1020, 970, 920, 840, 720, 530], "MPa"),
        "elastic_modulus_gpa": _mc("G41400", "elastic_modulus_gpa",
            [20, 100, 200, 300, 400, 500],
            [205, 200, 193, 185, 175, 163], "GPa"),
    }),
    "N08810": MaterialTempData("N08810", "Alloy 800H", {
        "yield_mpa": _mc("N08810", "yield_mpa",
            [20, 100, 200, 300, 400, 500, 600, 700, 800, 900],
            [170, 155, 140, 130, 125, 120, 115, 108, 95, 70], "MPa"),
        "tensile_mpa": _mc("N08810", "tensile_mpa",
            [20, 100, 200, 300, 400, 500, 600, 700, 800, 900],
            [450, 430, 405, 385, 370, 355, 340, 320, 275, 185], "MPa"),
        "elastic_modulus_gpa": _mc("N08810", "elastic_modulus_gpa",
            [20, 100, 200, 300, 400, 500, 600, 700],
            [196, 192, 186, 180, 173, 165, 156, 146], "GPa"),
    }),
}
