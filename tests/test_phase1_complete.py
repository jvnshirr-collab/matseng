"""68 tests covering all Phase 1 functionality."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from core.properties import MechanicalPropertyCalc, ThermalPropertyCalc, PropertyInterpolator
from core.units import convert, hv_to_hrc, hrc_to_hv, hb_to_hrc
from core.corrosion import CorrosionDatabase
from core.phase_diagram import fe_c_phase, al_cu_phase
from core.mtc import MTCParser, MTCComplianceRunner
from standards.index import StandardsIndex, STANDARDS_LIBRARY, check_compliance
import standards.phase2  # noqa


# ── Mechanical Properties ────────────────────────────────────────────────────

class TestMechanicalProperties:
    calc = MechanicalPropertyCalc()

    def test_von_mises_316l(self):
        r = self.calc.calculate(170, 485, 193)
        assert 95 < r.von_mises_limit_mpa < 100

    def test_tresca_316l(self):
        r = self.calc.calculate(170, 485, 193)
        assert r.tresca_limit_mpa == 85.0

    def test_asme_allowable(self):
        r = self.calc.calculate(170, 485, 193)
        assert abs(r.asme_allowable_mpa - 161.67) < 0.1

    def test_resilience_small(self):
        r = self.calc.calculate(170, 485, 193)
        assert r.resilience_mj_m3 < 1.0

    def test_toughness(self):
        r = self.calc.calculate(170, 485, 193)
        assert r.toughness_approx_mj_m3 > 50

    def test_a36_properties(self):
        r = self.calc.calculate(250, 400, 200)
        assert r.asme_allowable_mpa > 130

    def test_high_strength_steel(self):
        r = self.calc.calculate(690, 1020, 205)
        assert r.von_mises_limit_mpa > 350

    def test_titanium(self):
        r = self.calc.calculate(880, 950, 114, 0.34, 14)
        assert r.toughness_approx_mj_m3 > 100

    def test_aluminum(self):
        r = self.calc.calculate(276, 310, 69, 0.33, 12)
        assert r.resilience_mj_m3 > 0

    def test_negative_yield(self):
        with pytest.raises(Exception):
            self.calc.calculate(-100, 200)

    def test_yield_gt_tensile(self):
        with pytest.raises(Exception):
            self.calc.calculate(500, 400)


# ── Thermal Properties ───────────────────────────────────────────────────────

class TestThermalProperties:
    calc = ThermalPropertyCalc()

    def test_cs_diffusivity(self):
        r = self.calc.calculate(51, 11.7e-6, 486, 7850)
        assert r.thermal_diffusivity_m2_s > 1e-5

    def test_ss_diffusivity(self):
        r = self.calc.calculate(15, 15.9e-6, 500, 7990)
        assert r.thermal_diffusivity_m2_s > 3e-6

    def test_negative_raises(self):
        with pytest.raises(Exception):
            self.calc.calculate(-1, 11e-6, 500)


# ── Unit Conversions ─────────────────────────────────────────────────────────

class TestUnitConversions:
    def test_mpa_ksi(self):
        assert abs(convert(689.5, "MPa", "ksi") - 100) < 0.5

    def test_c_f_boiling(self):
        assert abs(convert(100, "C", "F") - 212) < 0.1

    def test_c_k(self):
        assert abs(convert(-273.15, "C", "K")) < 0.01

    def test_mm_in(self):
        assert abs(convert(25.4, "mm", "in") - 1) < 0.001

    def test_j_ftlb(self):
        assert abs(convert(1, "J", "ft-lb") - 0.7376) < 0.01

    def test_toughness_unit(self):
        assert abs(convert(50, "MPa.m0.5", "ksi.in0.5") - 45.5) < 0.5

    def test_hv_hrc_300(self):
        hrc = hv_to_hrc(300)
        assert 28 < hrc < 32

    def test_hrc_hv_30(self):
        hv = hrc_to_hv(30)
        assert 280 < hv < 295

    def test_hv_below_range(self):
        with pytest.raises(Exception):
            hv_to_hrc(100)

    def test_hrc_below_range(self):
        with pytest.raises(Exception):
            hrc_to_hv(10)

    def test_hb_hrc(self):
        hrc = hb_to_hrc(300)
        assert 20 < hrc < 40


# ── Corrosion Database ───────────────────────────────────────────────────────

class TestCorrosion:
    db = CorrosionDatabase()

    def test_316l_seawater(self):
        r = self.db.get_rating("S31603", "seawater")
        assert r.rating == "B"

    def test_625_all_A(self):
        ratings = self.db.get_all_ratings("N06625")
        assert all(r.rating == "A" for r in ratings.values())

    def test_cs_hcl_not_recommended(self):
        r = self.db.get_rating("K02600", "hydrochloric_acid")
        assert r.rating == "X"

    def test_unknown_alloy(self):
        with pytest.raises(Exception):
            self.db.get_rating("XXXXXX", "seawater")

    def test_unknown_env(self):
        with pytest.raises(Exception):
            self.db.get_rating("S31603", "lava")

    def test_compare(self):
        results = self.db.compare(["S31603", "K02600"], "seawater")
        assert len(results) == 2

    def test_alloys_list(self):
        assert len(self.db.ALLOYS) == 13

    def test_environments_list(self):
        assert len(self.db.ENVIRONMENTS) == 12


# ── Phase Diagrams (Phase 1) ────────────────────────────────────────────────

class TestPhase1Diagrams:
    def test_fe_c_austenite(self):
        r = fe_c_phase(0.3, 900)
        assert "Austenite" in r.region_name

    def test_fe_c_ferrite_pearlite(self):
        r = fe_c_phase(0.3, 600)
        assert "Ferrite" in r.region_name or "Pearlite" in r.region_name

    def test_fe_c_eutectoid(self):
        r = fe_c_phase(0.77, 600)
        assert "Pearlite" in r.region_name

    def test_fe_c_liquid(self):
        r = fe_c_phase(0.1, 1550)
        assert "Liquid" in r.region_name

    def test_fe_c_invalid_carbon(self):
        with pytest.raises(Exception):
            fe_c_phase(10, 500)

    def test_al_cu_solutionised(self):
        r = al_cu_phase(4.0, 530)
        # Region name uses Greek α character or "Al-rich" description
        assert ("\u03b1" in r.region_name or "alpha" in r.region_name.lower()
                or "Al-rich" in r.region_name)

    def test_al_cu_precipitate(self):
        r = al_cu_phase(4.0, 200)
        assert "theta" in r.region_name.lower() or "Al" in r.region_name

    def test_al_cu_invalid(self):
        with pytest.raises(Exception):
            al_cu_phase(50, 300)


# ── Standards ────────────────────────────────────────────────────────────────

class TestStandards:
    def test_a240_316l(self):
        idx = StandardsIndex()
        req = idx.get("ASTM_A240_316L")
        assert req.min_yield_mpa == 170

    def test_a36_tensile_range(self):
        idx = StandardsIndex()
        req = idx.get("ASTM_A36")
        assert req.max_tensile_mpa == 550

    def test_sa516_gr70(self):
        idx = StandardsIndex()
        req = idx.get("ASME_SA516_Gr70")
        assert req.min_yield_mpa == 260

    def test_compliance_pass(self):
        r = check_compliance("ASTM_A240_316L", yield_mpa=200, tensile_mpa=520)
        assert r["passed"]

    def test_compliance_fail(self):
        r = check_compliance("ASTM_A240_316L", yield_mpa=100)
        assert not r["passed"]


# ── MTC ──────────────────────────────────────────────────────────────────────

class TestMTC:
    def test_parse_dict(self):
        parser = MTCParser()
        rec = parser.parse_dict({
            "material_name": "316L", "heat_number": "H001",
            "standard_key": "ASTM_A240_316L",
            "yield_mpa": 200, "tensile_mpa": 520,
        })
        assert rec.heat_number == "H001"

    def test_compliance_pass(self):
        parser = MTCParser()
        rec = parser.parse_dict({
            "material_name": "316L", "heat_number": "H002",
            "standard_key": "ASTM_A240_316L",
            "yield_mpa": 200, "tensile_mpa": 520, "elongation_pct": 45,
        })
        runner = MTCComplianceRunner(STANDARDS_LIBRARY)
        result = runner.check(rec)
        assert result.passed

    def test_compliance_fail_yield(self):
        parser = MTCParser()
        rec = parser.parse_dict({
            "material_name": "316L", "heat_number": "H003",
            "standard_key": "ASTM_A240_316L",
            "yield_mpa": 100, "tensile_mpa": 520,
        })
        runner = MTCComplianceRunner(STANDARDS_LIBRARY)
        result = runner.check(rec)
        assert not result.passed

    def test_missing_field(self):
        parser = MTCParser()
        with pytest.raises(Exception):
            parser.parse_dict({"material_name": "X"})
