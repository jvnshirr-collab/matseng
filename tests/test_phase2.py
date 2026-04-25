"""86 tests for Phase 2: fatigue, fracture, corrosion_rate, welding, ASME VIII."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import math
from core.fatigue import (SN_CURVES, goodman_criterion, gerber_criterion,
                          soderberg_criterion, miners_rule, paris_crack_growth)
from core.fracture import (stress_intensity, critical_crack_size, ctod_from_K,
                           fad_assessment_lefm)
from core.corrosion_rate import (faraday_corrosion_rate, calculate_pren,
                                  galvanic_compatibility, corrosion_allowance)
from core.welding import (carbon_equivalent, preheat_temperature, heat_input,
                          haz_hardness, pwht_requirement)
from core.heat_treatment import (ms_temperature, JominyCurve, tempering_response,
                                  cct_microstructure)
from core.asme_viii import (cylindrical_shell, spherical_shell, ellipsoidal_head,
                            nozzle_reinforcement, hydro_test_pressure)


# ── Fatigue ──────────────────────────────────────────────────────────────────

class TestSNCurves:
    def test_steel_smooth_finite(self):
        r = SN_CURVES["steel_smooth"].cycles(350)
        assert r.cycles_to_failure > 1e6

    def test_steel_smooth_infinite(self):
        r = SN_CURVES["steel_smooth"].cycles(300)
        assert r.infinite_life

    def test_steel_notched(self):
        r = SN_CURVES["steel_notched"].cycles(180)
        assert r.cycles_to_failure > 1e6

    def test_aluminum_no_endurance(self):
        r = SN_CURVES["aluminum_smooth"].cycles(100)
        assert not r.infinite_life

    def test_weld_class_d(self):
        r = SN_CURVES["weld_class_d"].cycles(50)
        assert r.cycles_to_failure > 1e6

    def test_negative_stress_raises(self):
        with pytest.raises(Exception):
            SN_CURVES["steel_smooth"].cycles(-10)


class TestMeanStress:
    def test_goodman_pass(self):
        r = goodman_criterion(100, 150, 800, 500)
        assert r.passed

    def test_goodman_fail(self):
        r = goodman_criterion(400, 350, 800, 500)
        assert not r.passed

    def test_gerber(self):
        r = gerber_criterion(100, 150, 800)
        assert r.safety_factor > 1.0

    def test_soderberg(self):
        r = soderberg_criterion(100, 150, 500)
        assert r.criterion == "Soderberg"

    def test_soderberg_most_conservative(self):
        g = goodman_criterion(200, 200, 800, 500)
        s = soderberg_criterion(200, 200, 500)
        assert s.safety_factor <= g.safety_factor


class TestMiners:
    def test_single_block_safe(self):
        curve = SN_CURVES["steel_smooth"]
        r = miners_rule([{"stress_mpa": 450, "cycles_applied": 1000, "curve": curve}])
        assert r.passed

    def test_high_damage(self):
        curve = SN_CURVES["steel_notched"]
        # 230 MPa > endurance limit (200 MPa) so cycles_to_failure is finite
        r = miners_rule([
            {"stress_mpa": 230, "cycles_applied": 5e5, "curve": curve},
            {"stress_mpa": 230, "cycles_applied": 5e5, "curve": curve},
        ])
        # Should accumulate significant damage
        assert r.damage_sum > 0


class TestParis:
    def test_basic_growth(self):
        r = paris_crack_growth(
            initial_crack_mm=2.0, final_crack_mm=10.0,
            delta_k_range_func=lambda a: 10 * math.sqrt(math.pi * a / 1000),
            C=1e-11, m=3.0, da_step_mm=0.1)
        assert r.cycles > 0


# ── Fracture ─────────────────────────────────────────────────────────────────

class TestFracture:
    def test_through_crack_ki(self):
        r = stress_intensity(100, 10, "through_crack")
        assert r.K_I_mpa_m05 > 0

    def test_edge_crack_higher(self):
        r_through = stress_intensity(100, 10, "through_crack")
        r_edge = stress_intensity(100, 10, "edge_crack")
        assert r_edge.K_I_mpa_m05 > r_through.K_I_mpa_m05

    def test_surface_crack(self):
        r = stress_intensity(100, 10, "surface_crack")
        assert r.geometry_factor_Y == 0.663

    def test_critical_crack(self):
        r = critical_crack_size(50, 200)
        assert r.critical_crack_mm > 0

    def test_ctod(self):
        r = ctod_from_K(50, 300, 200)
        assert r.ctod_mm > 0
        assert r.plastic_zone_mm > 0

    def test_fad_pass(self):
        r = fad_assessment_lefm(20, 50, 100, 300, 500)
        assert r.passed

    def test_fad_fail(self):
        r = fad_assessment_lefm(90, 50, 100, 300, 500)
        assert not r.passed

    def test_invalid_geometry(self):
        with pytest.raises(Exception):
            stress_intensity(100, 10, "unknown")


# ── Corrosion Rate ───────────────────────────────────────────────────────────

class TestCorrosionRate:
    def test_faraday(self):
        r = faraday_corrosion_rate(1.0, 27.9, 7.87)
        assert r.rate_mm_yr > 0

    def test_pren_316l(self):
        r = calculate_pren("S31603")
        assert 24 < r.pren < 26

    def test_pren_duplex(self):
        r = calculate_pren("S32205")
        assert r.pren > 30
        assert r.suitable_for_seawater

    def test_pren_cs(self):
        r = calculate_pren("K02600")
        assert r.pren == 0
        assert not r.suitable_for_seawater

    def test_galvanic_compatible(self):
        r = galvanic_compatibility("S31603", "S30400")
        assert r.risk in ("Negligible", "Low")

    def test_galvanic_high_risk(self):
        r = galvanic_compatibility("K02600", "N10276")
        assert r.risk in ("High", "Moderate")

    def test_corrosion_allowance(self):
        ca = corrosion_allowance(0.3, 25, 1.0)
        assert ca == 7.5

    def test_unknown_pren(self):
        with pytest.raises(Exception):
            calculate_pren("XXXXXX")


# ── Welding ──────────────────────────────────────────────────────────────────

class TestWelding:
    def test_ce_cs(self):
        r = carbon_equivalent(0.20, Mn=1.0)
        assert 0.3 < r.CE_IIW < 0.5

    def test_ce_crmo(self):
        r = carbon_equivalent(0.12, Mn=0.5, Cr=2.25, Mo=1.0)
        assert r.CE_IIW > 0.5

    def test_preheat_low_ce(self):
        r = preheat_temperature(0.30, 25)
        assert r.preheat_c >= 0

    def test_preheat_high_ce(self):
        r = preheat_temperature(0.55, 50, "high")
        assert r.preheat_c > 100

    def test_heat_input(self):
        r = heat_input(25, 150, 5.0, 0.8)
        assert r.heat_input_kj_mm > 0

    def test_haz_hardness(self):
        r = haz_hardness(0.45, 0.20)
        assert r.max_hardness_hv > 200

    def test_haz_sour_fail(self):
        r = haz_hardness(0.60, 0.30)
        assert not r.acceptable_for_sour

    def test_pwht_thickness(self):
        r = pwht_requirement(50, 0.35)
        assert r.required

    def test_pwht_sour(self):
        r = pwht_requirement(20, 0.35, "sour")
        assert r.required

    def test_pwht_not_required(self):
        r = pwht_requirement(20, 0.30)
        assert not r.required


# ── Heat Treatment ───────────────────────────────────────────────────────────

class TestHeatTreatment:
    def test_ms_andrews(self):
        r = ms_temperature(0.40, Mn=0.8)
        assert 200 < r.ms_temp_c < 400

    def test_ms_high_carbon(self):
        r = ms_temperature(0.80)
        assert r.ms_temp_c < 250

    def test_ms_low_carbon(self):
        r = ms_temperature(0.05)
        assert r.ms_temp_c > 450

    def test_jominy_decay(self):
        jc = JominyCurve(60, 0.45)
        p1 = jc.hardness_at(1.5)
        p50 = jc.hardness_at(50)
        assert p1.hardness_hrc > p50.hardness_hrc

    def test_tempering(self):
        r = tempering_response(60, 500, 0.40)
        assert r.tempered_hardness_hrc < 60

    def test_cct_martensite(self):
        r = cct_microstructure(100, 0.45)
        assert "Martensite" in r.primary_microstructure

    def test_cct_fp(self):
        r = cct_microstructure(0.05, 0.45)
        assert "Ferrite" in r.primary_microstructure


# ── ASME VIII ────────────────────────────────────────────────────────────────

class TestASMEVIII:
    def test_cylindrical_shell(self):
        r = cylindrical_shell(1.5, 500, 138)
        assert 4 < r.required_thickness_mm < 8

    def test_spherical_shell(self):
        r = spherical_shell(1.5, 500, 138)
        assert r.required_thickness_mm < cylindrical_shell(1.5, 500, 138).required_thickness_mm

    def test_ellipsoidal_head(self):
        r = ellipsoidal_head(1.5, 1000, 138)
        assert r.required_thickness_mm > 0

    def test_nozzle_reinforcement(self):
        r = nozzle_reinforcement(20, 100, 8, 1.5, 138)
        assert isinstance(r.adequate, bool)

    def test_hydro_test(self):
        r = hydro_test_pressure(1.5)
        assert r.test_pressure_mpa == pytest.approx(1.95, abs=0.01)

    def test_pneumatic_test(self):
        r = hydro_test_pressure(1.5, test_type="pneumatic")
        assert r.factor == 1.1

    def test_shell_with_ca(self):
        r_no_ca = cylindrical_shell(1.5, 500, 138)
        r_ca = cylindrical_shell(1.5, 500, 138, corrosion_allowance_mm=3.0)
        assert r_ca.required_thickness_mm > r_no_ca.required_thickness_mm

    def test_invalid_pressure(self):
        with pytest.raises(Exception):
            cylindrical_shell(-1, 500, 138)

    def test_shell_mawp(self):
        r = cylindrical_shell(1.5, 500, 138, nominal_thickness_mm=10)
        assert r.mawp_mpa >= 1.5
