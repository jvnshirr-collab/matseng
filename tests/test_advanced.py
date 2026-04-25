"""73 tests for advanced modules: creep, FFS, sour service, advanced fatigue,
B31.3 piping, temp-dependent properties."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import math
from core.creep import LM_CURVES, monkman_grant, robinson_life_fraction
from core.fitness_for_service import (fad_level1_kr, fad_level2_kr,
                                       fad_assessment, leak_before_break,
                                       weld_residual_stress)
from core.sour_service import (SourEnvironment, check_sour_service_carbon_steel,
                                check_sour_service_cra)
from core.advanced_fatigue import (sines_criterion, crossland_criterion,
                                    coffin_manson, swt_parameter,
                                    fit_charpy_dbtt, weibull_fit)
from core.piping import (pipe_wall_thickness, NPS_SCHEDULES,
                          stress_intensification_factor, thermal_expansion)
from core.temp_dependent import TEMP_MATERIAL_DB


# ── Creep (Larson-Miller) ───────────────────────────────────────────────────

class TestCreep:
    def test_316l_rupture(self):
        r = LM_CURVES["316L"].rupture_life(100, 600)
        assert r.rupture_hours > 0

    def test_316l_higher_temp_shorter(self):
        r1 = LM_CURVES["316L"].rupture_life(100, 550)
        r2 = LM_CURVES["316L"].rupture_life(100, 650)
        assert r1.rupture_hours > r2.rupture_hours

    def test_316l_higher_stress_shorter(self):
        r1 = LM_CURVES["316L"].rupture_life(80, 600)
        r2 = LM_CURVES["316L"].rupture_life(150, 600)
        assert r1.rupture_hours > r2.rupture_hours

    def test_gr22_exists(self):
        r = LM_CURVES["Gr22_2.25Cr1Mo"].rupture_life(100, 500)
        assert r.rupture_hours > 0

    def test_in625_high_temp(self):
        r = LM_CURVES["IN625"].rupture_life(100, 700)
        assert r.rupture_hours > 0

    def test_in718(self):
        r = LM_CURVES["IN718"].rupture_life(200, 600)
        assert r.rupture_hours > 0

    def test_grade91(self):
        r = LM_CURVES["Grade91_9Cr1Mo"].rupture_life(100, 550)
        assert r.rupture_hours > 0

    def test_alloy800h(self):
        r = LM_CURVES["Alloy800H"].rupture_life(80, 700)
        assert r.rupture_hours > 0

    def test_lmp_kelvin_range(self):
        """LMP must be in Kelvin range (17,000-28,000), NOT Rankine."""
        r = LM_CURVES["316L"].rupture_life(100, 600)
        assert 15000 < r.lmp < 30000

    def test_monkman_grant(self):
        r = monkman_grant(1e-7)
        assert r.rupture_hours > 1e5

    def test_robinson_pass(self):
        # Pre-compute rupture life for each block then apply Robinson rule
        rh1 = LM_CURVES["316L"].rupture_life(100, 550).rupture_hours
        rh2 = LM_CURVES["316L"].rupture_life(80, 600).rupture_hours
        r = robinson_life_fraction([
            {"hours": 1000, "rupture_hours": rh1},
            {"hours": 500, "rupture_hours": rh2},
        ])
        assert r.damage_sum > 0
        assert r.damage_sum < 1.0
        assert r.passed


# ── Fitness for Service (FAD) ───────────────────────────────────────────────

class TestFAD:
    def test_level1_kr_at_zero(self):
        """Kr must equal 1.0 at Lr=0."""
        assert abs(fad_level1_kr(0.0) - 1.0) < 1e-6

    def test_level1_kr_decreases(self):
        kr0 = fad_level1_kr(0.0)
        kr05 = fad_level1_kr(0.5)
        kr10 = fad_level1_kr(1.0)
        assert kr0 > kr05 > kr10

    def test_level1_kr_cutoff(self):
        """Beyond Lr_max the curve should return 0."""
        kr = fad_level1_kr(1.5)
        assert kr == 0.0

    def test_level2_kr_at_zero(self):
        kr = fad_level2_kr(0.0, 300, 500, 5.0)
        assert abs(kr - 1.0) < 1e-6

    def test_fad_assessment_pass(self):
        r = fad_assessment(5, 50, 60, 350, 500, "edge_crack", level=1)
        assert r.passed

    def test_fad_assessment_fail(self):
        r = fad_assessment(25, 300, 60, 350, 500, "edge_crack", level=1)
        assert not r.passed

    def test_fad_level2(self):
        r = fad_assessment(5, 50, 60, 350, 500, "edge_crack", level=2)
        assert isinstance(r.passed, bool)

    def test_leak_before_break(self):
        r = leak_before_break(20, 300, 60, 350, 5.0)
        assert isinstance(r.leak_before_break, bool)

    def test_weld_residual_butt(self):
        r = weld_residual_stress(350, "butt")
        assert r.weld_residual_mpa > 0

    def test_weld_residual_pwht(self):
        r_no = weld_residual_stress(350, "butt", post_weld_heat_treated=False)
        r_yes = weld_residual_stress(350, "butt", post_weld_heat_treated=True)
        assert r_yes.weld_residual_mpa < r_no.weld_residual_mpa


# ── Sour Service (NACE MR0175) ─────────────────────────────────────────────

class TestSourService:
    def test_cs_acceptable(self):
        env = SourEnvironment(h2s_partial_pressure_kpa=1.0, total_pressure_bar=10,
                              temperature_c=25)
        r = check_sour_service_carbon_steel("K02600", 220, env)
        assert r.acceptable

    def test_cs_too_hard(self):
        env = SourEnvironment(h2s_partial_pressure_kpa=1.0, total_pressure_bar=10,
                              temperature_c=25)
        r = check_sour_service_carbon_steel("K02600", 280, env)
        assert not r.acceptable

    def test_cs_below_h2s_threshold(self):
        env = SourEnvironment(h2s_partial_pressure_kpa=0.1, total_pressure_bar=10,
                              temperature_c=25)
        r = check_sour_service_carbon_steel("K02600", 240, env)
        assert r.acceptable

    def test_cra_316l_ok(self):
        env = SourEnvironment(h2s_partial_pressure_kpa=5.0, total_pressure_bar=50,
                              temperature_c=40)
        r = check_sour_service_cra("S31603", 200, env)
        assert r.acceptable

    def test_cra_316l_too_hot(self):
        env = SourEnvironment(h2s_partial_pressure_kpa=5.0, total_pressure_bar=50,
                              temperature_c=80)
        r = check_sour_service_cra("S31603", 200, env)
        assert not r.acceptable

    def test_cra_625(self):
        env = SourEnvironment(h2s_partial_pressure_kpa=100, total_pressure_bar=200,
                              temperature_c=150)
        r = check_sour_service_cra("N06625", 200, env)
        assert r.acceptable


# ── Advanced Fatigue ────────────────────────────────────────────────────────

class TestAdvancedFatigue:
    def test_sines_pass(self):
        r = sines_criterion(100, 80, 60, 50, 350, 500)
        assert r.passed

    def test_sines_fail(self):
        # Uniaxial-dominated loading with high hydrostatic mean → SF < 1
        r = sines_criterion(400, 100, 0, 200, 350, 500)
        assert not r.passed

    def test_crossland_pass(self):
        r = crossland_criterion(100, 80, 60, 80, 350, 500)
        assert r.passed

    def test_crossland_criterion_name(self):
        r = crossland_criterion(100, 80, 60, 80, 350, 500)
        assert r.criterion == "Crossland"

    def test_coffin_manson(self):
        r = coffin_manson(
            strain_amplitude=0.005,
            elastic_modulus_gpa=200,
            yield_mpa=350,
            fatigue_strength_coeff=900,
            fatigue_strength_exp=-0.1,
            fatigue_ductility_coeff=0.5,
            fatigue_ductility_exp=-0.6)
        assert r.cycles_to_failure > 100

    def test_coffin_manson_regime(self):
        r = coffin_manson(
            strain_amplitude=0.001,
            elastic_modulus_gpa=200,
            yield_mpa=350,
            fatigue_strength_coeff=900,
            fatigue_strength_exp=-0.1,
            fatigue_ductility_coeff=0.5,
            fatigue_ductility_exp=-0.6)
        # Low strain → high-cycle → elastic-dominated
        assert r.elastic_component > 0

    def test_swt_parameter(self):
        r = swt_parameter(
            max_stress_mpa=400, strain_amplitude=0.003,
            elastic_modulus_gpa=200,
            fatigue_strength_coeff=900,
            fatigue_strength_exp=-0.1,
            fatigue_ductility_coeff=0.5,
            fatigue_ductility_exp=-0.6)
        assert r.swt_parameter > 0
        assert r.cycles_to_failure > 0

    def test_charpy_dbtt(self):
        temps = [-80, -60, -40, -20, 0, 20, 40, 60]
        energies = [5, 8, 20, 80, 150, 200, 210, 215]
        r = fit_charpy_dbtt(temps, energies)
        assert -50 < r.dbtt_c < 10
        assert r.upper_shelf_j > 100

    def test_weibull_fit(self):
        data = [1000, 2000, 2500, 3000, 4000, 5000, 6000, 7000, 8000, 10000]
        r = weibull_fit(data)
        assert r.shape_beta > 0
        assert r.scale_eta > 0
        assert r.b10_life < r.b50_life


# ── Piping (ASME B31.3) ────────────────────────────────────────────────────

class TestPiping:
    def test_basic_wall_thickness(self):
        r = pipe_wall_thickness(1.5, 168.3, 138)
        assert r.required_thickness_mm > 0

    def test_wall_with_corrosion(self):
        r_no = pipe_wall_thickness(1.5, 168.3, 138)
        r_ca = pipe_wall_thickness(1.5, 168.3, 138, corrosion_allowance_mm=3.0)
        assert r_ca.required_thickness_mm > r_no.required_thickness_mm

    def test_wall_with_mill_tolerance(self):
        r = pipe_wall_thickness(1.5, 168.3, 138, mill_tolerance_pct=12.5)
        assert r.required_thickness_mm > 0

    def test_mawp_with_nominal(self):
        r = pipe_wall_thickness(1.5, 168.3, 138, nominal_thickness_mm=11.0)
        assert r.mawp_mpa > 0

    def test_nps_schedules_exist(self):
        assert "NPS_6" in NPS_SCHEDULES
        assert "Sch40" in NPS_SCHEDULES["NPS_6"]

    def test_nps_schedule_values(self):
        od, wall = NPS_SCHEDULES["NPS_6"]["Sch40"]
        assert abs(od - 168.3) < 1

    def test_sif_butt_weld(self):
        r = stress_intensification_factor(168.3, 7.11,
                                           fitting_type="butt_weld_elbow",
                                           bend_radius_mm=228.6)
        assert r.in_plane_sif >= 1.0

    def test_thermal_expansion_fixed(self):
        r = thermal_expansion(10000, 200, alpha_per_c=12e-6,
                               elastic_modulus_gpa=200, cross_section_mm2=500,
                               fixed_ends=True)
        assert r.delta_length_mm > 0
        assert r.thermal_stress_mpa > 0

    def test_thermal_expansion_free(self):
        r = thermal_expansion(10000, 200, alpha_per_c=12e-6,
                               fixed_ends=False)
        assert r.delta_length_mm > 0
        assert r.thermal_force_n == 0.0 or r.thermal_stress_mpa == 0.0

    def test_invalid_pressure(self):
        with pytest.raises(Exception):
            pipe_wall_thickness(-1, 168.3, 138)


# ── Temperature-Dependent Properties ───────────────────────────────────────

class TestTempDependent:
    def test_316l_in_db(self):
        assert "S31603" in TEMP_MATERIAL_DB

    def test_316l_yield_at_temp(self):
        mat = TEMP_MATERIAL_DB["S31603"]
        val = mat.get_property("yield_mpa", 200)
        assert val > 0
        assert val < 170  # Yield drops with temperature

    def test_316l_yield_at_room(self):
        mat = TEMP_MATERIAL_DB["S31603"]
        val = mat.get_property("yield_mpa", 20)
        assert 165 < val < 175

    def test_a516_in_db(self):
        assert "K02501" in TEMP_MATERIAL_DB

    def test_in625_high_temp(self):
        mat = TEMP_MATERIAL_DB["N06625"]
        val = mat.get_property("yield_mpa", 500)
        assert val > 0

    def test_ti64_in_db(self):
        assert "R56400" in TEMP_MATERIAL_DB

    def test_all_11_alloys(self):
        expected = ["S31603", "K02501", "K21590", "K91560", "N06625",
                    "N07718", "R56400", "A96061", "S32205", "G41400", "N08810"]
        for uns in expected:
            assert uns in TEMP_MATERIAL_DB

    def test_property_decreases_with_temp(self):
        mat = TEMP_MATERIAL_DB["S31603"]
        y20 = mat.get_property("yield_mpa", 20)
        y400 = mat.get_property("yield_mpa", 400)
        assert y20 > y400
