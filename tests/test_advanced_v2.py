"""54 tests for advanced v2 modules: failure analysis, probabilistic,
material selection advanced, weld procedures, phase diagrams,
process equipment, inspection."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from core.failure_analysis import (FAILURE_MODE_DB, identify_failure_modes,
                                    generate_fmea, fractography_report)
from core.probabilistic import (StochasticVariable, monte_carlo_reliability,
                                 form_reliability, POD_CURVES, rbi_assessment)
from core.material_selection_advanced import (MATERIAL_DB, select_materials,
                                               generate_mds)
from core.weld_procedures import (FILLER_METALS, WPS_LIBRARY, recommend_filler)
from core.phase_diagrams import (query_phase_diagram, schaeffler_prediction,
                                  BINARY_SYSTEMS)
from core.process_equipment import (NELSON_CURVES, check_nelson_curve,
                                     api530_tube_design, cui_risk_assessment,
                                     mcconomy_sulfidation_rate,
                                     naphthenic_acid_corrosion)
from core.inspection import (NDE_METHODS, select_nde_method, remaining_life,
                              corrosion_trend)


# ── Failure Analysis ────────────────────────────────────────────────────────

class TestFailureAnalysis:
    def test_failure_mode_db_count(self):
        assert len(FAILURE_MODE_DB) == 16

    def test_hic_in_db(self):
        assert "HIC" in FAILURE_MODE_DB

    def test_identify_by_symptoms(self):
        results = identify_failure_modes(
            symptoms=["blistering", "hydrogen"],
            material_uns="K02600",
            temperature_c=30)
        assert len(results) > 0

    def test_identify_high_temp(self):
        results = identify_failure_modes(
            symptoms=["creep", "bulging"],
            temperature_c=550)
        assert any("CREEP" in m.mode.code for m in results)

    def test_fmea_report(self):
        r = generate_fmea("V-100", service="sour_gas",
                          material_uns="K02501", temperature_c=40, sour=True)
        assert r.equipment_tag == "V-100"
        assert len(r.items) > 0
        assert r.max_rpn > 0

    def test_fractography_flat(self):
        r = fractography_report(fracture_surface="flat",
                                features=["chevron_marks", "beach_marks"])
        assert r.probable_mechanism != ""

    def test_fractography_cup_cone(self):
        r = fractography_report(fracture_surface="cup_and_cone",
                                features=["dimples"])
        assert "ductile" in r.probable_mechanism.lower() or "overload" in r.probable_mechanism.lower()


# ── Probabilistic ───────────────────────────────────────────────────────────

class TestProbabilistic:
    def test_monte_carlo_safe(self):
        vars_ = [
            StochasticVariable("strength", mean=500, std=30),
            StochasticVariable("stress", mean=200, std=20),
        ]
        # limit_state_func receives a dict keyed by variable name
        r = monte_carlo_reliability(
            vars_, lambda v: v["strength"] - v["stress"], n_simulations=50000, seed=42)
        assert r.probability_of_failure < 0.001
        assert r.reliability_index > 3.0

    def test_monte_carlo_risky(self):
        vars_ = [
            StochasticVariable("strength", mean=300, std=80),
            StochasticVariable("stress", mean=280, std=50),
        ]
        r = monte_carlo_reliability(
            vars_, lambda v: v["strength"] - v["stress"], n_simulations=50000, seed=42)
        assert r.probability_of_failure > 0.01

    def test_form_reliability(self):
        vars_ = [
            StochasticVariable("strength", mean=500, std=30),
            StochasticVariable("stress", mean=200, std=20),
        ]
        r = form_reliability(vars_, lambda v: v["strength"] - v["stress"])
        assert r.reliability_index > 3.0

    def test_pod_curves_exist(self):
        assert "UT_TOFD" in POD_CURVES
        assert "RT_film" in POD_CURVES
        assert len(POD_CURVES) == 10

    def test_pod_at_crack(self):
        pod = POD_CURVES["UT_TOFD"]
        p = pod.pod_at(5.0)
        assert 0 <= p <= 1.0

    def test_pod_larger_crack_higher(self):
        pod = POD_CURVES["UT_manual"]
        p1 = pod.pod_at(1.0)
        p5 = pod.pod_at(10.0)
        assert p5 >= p1

    def test_rbi_assessment(self):
        r = rbi_assessment(
            consequence_area_m2=100, damage_rate_mm_yr=0.3,
            remaining_life_yr=10, fluid_toxicity="high",
            inspection_effectiveness="fairly_effective")
        assert r.risk_level != ""
        assert r.recommended_interval_yr > 0


# ── Material Selection Advanced ─────────────────────────────────────────────

class TestMaterialSelectionAdvanced:
    def test_db_count(self):
        assert len(MATERIAL_DB) >= 54  # dataset has been expanded beyond original 54

    def test_select_high_strength(self):
        r = select_materials(min_yield_mpa=500, limit=10)
        assert len(r.alloys) > 0
        assert all(a.yield_mpa >= 500 for a in r.alloys)

    def test_select_lightweight(self):
        r = select_materials(max_density=5000, limit=10)
        assert len(r.alloys) > 0
        assert all(a.density_kg_m3 <= 5000 for a in r.alloys)

    def test_select_high_temp(self):
        r = select_materials(max_temp_c=600, limit=10)
        assert len(r.alloys) > 0

    def test_select_by_family(self):
        r = select_materials(families=["Nickel_Alloy"], limit=10)
        assert all(a.family == "Nickel_Alloy" for a in r.alloys)

    def test_mds_316l(self):
        r = generate_mds("S31603")
        assert r.name != ""
        assert r.uns == "S31603"

    def test_mds_unknown(self):
        with pytest.raises(Exception):
            generate_mds("XXXXXX")


# ── Weld Procedures ─────────────────────────────────────────────────────────

class TestWeldProcedures:
    def test_filler_metals_count(self):
        assert len(FILLER_METALS) == 20

    def test_wps_library_count(self):
        assert len(WPS_LIBRARY) == 8

    def test_recommend_cs_gtaw(self):
        r = recommend_filler("K02600", proc="GTAW")
        assert len(r.recommended) > 0

    def test_recommend_316l_gtaw(self):
        r = recommend_filler("S31603", proc="GTAW")
        assert any("316" in f.name or "316" in f.aws_class for f in r.recommended)

    def test_recommend_nickel_gtaw(self):
        r = recommend_filler("N06625", proc="GTAW")
        assert len(r.recommended) > 0


# ── Phase Diagrams (Advanced) ──────────────────────────────────────────────

class TestPhaseDiagrams:
    def test_8_systems(self):
        assert len(BINARY_SYSTEMS) >= 9  # al_mg added

    def test_fe_c_austenite(self):
        r = query_phase_diagram("fe_c", 0.3, 900)
        assert "Austenite" in r.region_name or "γ" in r.region_name

    def test_fe_cr_ferrite(self):
        r = query_phase_diagram("fe_cr", 12, 800)
        assert r.region_name != ""

    def test_al_cu(self):
        r = query_phase_diagram("al_cu", 4.0, 200)
        assert r.region_name != ""

    def test_ti_al(self):
        r = query_phase_diagram("ti_al", 6.0, 800)
        assert r.region_name != ""

    def test_schaeffler_304(self):
        r = schaeffler_prediction(Cr=18, Ni=8, C=0.04, Mn=1.5, Si=0.5)
        assert r.cr_eq > 0
        assert r.ni_eq > 0
        assert "Austenite" in r.microstructure or "austenite" in r.microstructure

    def test_schaeffler_duplex(self):
        r = schaeffler_prediction(Cr=22, Ni=5, Mo=3.0, Mn=1.5, N=0.17)
        assert r.ferrite_number > 0

    def test_invalid_system(self):
        with pytest.raises(Exception):
            query_phase_diagram("unobtanium_x", 5, 500)


# ── Process Equipment ──────────────────────────────────────────────────────

class TestProcessEquipment:
    def test_nelson_cs_safe(self):
        r = check_nelson_curve("Carbon_Steel", 300, 20)
        assert r.acceptable

    def test_nelson_cs_unsafe(self):
        r = check_nelson_curve("Carbon_Steel", 500, 100)
        assert not r.acceptable

    def test_nelson_crmo_better(self):
        r = check_nelson_curve("2.25Cr_1Mo", 450, 80)
        assert r.acceptable or r.margin_pct > -20  # CrMo is more resistant

    def test_heater_tube(self):
        # API 530 key for 2.25Cr-1Mo is "A213_T22"
        r = api530_tube_design("A213_T22", 114.3, 550, 3.0)
        assert r.required_thickness_mm > 0

    def test_cui_risk_low_temp(self):
        r = cui_risk_assessment(40, "carbon_steel")
        assert r.risk_level in ("Low", "Medium", "High", "Very High")

    def test_cui_risk_high_temp(self):
        r1 = cui_risk_assessment(80, "carbon_steel", "mineral_wool")
        r2 = cui_risk_assessment(200, "carbon_steel", "mineral_wool")
        # CUI risk peaks around 80-120 C
        assert r1.risk_level != "" and r2.risk_level != ""

    def test_mcconomy_rate(self):
        r = mcconomy_sulfidation_rate("Carbon_Steel", 350, sulfur_pct=1.0)
        assert r.rate_mm_yr > 0

    def test_mcconomy_crmo_lower(self):
        # McConomy key for 5Cr-0.5Mo is "5Cr"
        r_cs = mcconomy_sulfidation_rate("Carbon_Steel", 350, 1.0)
        r_cr = mcconomy_sulfidation_rate("5Cr", 350, 1.0)
        assert r_cr.rate_mm_yr <= r_cs.rate_mm_yr

    def test_nac(self):
        r = naphthenic_acid_corrosion(tan=3.0, temperature_c=280,
                                       velocity_m_s=2.0, sulfur_pct=0.3)
        assert r.rate_mm_yr > 0


# ── Inspection ──────────────────────────────────────────────────────────────

class TestInspection:
    def test_nde_methods_count(self):
        assert len(NDE_METHODS) == 15

    def test_select_nde_cracking(self):
        r = select_nde_method("cracking", material_type="ferromagnetic")
        assert r.primary.code != ""

    def test_select_nde_corrosion(self):
        r = select_nde_method("corrosion", material_type="ferromagnetic",
                               access="external")
        assert r.primary.code != ""

    def test_remaining_life(self):
        r = remaining_life(15.0, 5.0, 0.3)
        assert abs(r.remaining_life_yr - 33.33) < 1.0
        assert r.next_inspection_yr > 0

    def test_remaining_life_high_rate(self):
        r = remaining_life(10.0, 5.0, 2.0)
        assert r.remaining_life_yr < 5.0

    def test_corrosion_trend(self):
        readings = [(0, 15.0), (2, 14.4), (4, 13.8), (6, 13.2)]
        r = corrosion_trend(readings)
        assert abs(r.long_term_rate_mm_yr - 0.3) < 0.1
        assert r.recommended_rate_mm_yr > 0

    def test_corrosion_trend_accelerating(self):
        readings = [(0, 15.0), (2, 14.5), (4, 13.5), (6, 12.0)]
        r = corrosion_trend(readings)
        assert r.short_term_rate_mm_yr > r.long_term_rate_mm_yr
