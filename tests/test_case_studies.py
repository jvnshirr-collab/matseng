import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest

def test_flixborough_runs():
    from docs.case_study.flixborough import run_case_study
    result = run_case_study()
    assert "pipe_analysis" in result
    assert "fracture_analysis" in result
    assert "fad_assessment" in result
    assert "bleve_analysis" in result
    assert "lessons_learned" in result
    assert result["casualties"]["fatalities"] == 28

def test_flixborough_crack_size():
    from docs.case_study.flixborough import critical_crack_analysis
    r = critical_crack_analysis(50.0)  # 50 MPa applied stress
    assert r["critical_half_crack_mm"] > 0
    assert r["kic_mpa_sqrtm"] == 55.0

def test_flixborough_bleve():
    from docs.case_study.flixborough import bleve_analysis
    r = bleve_analysis()
    assert r["tnt_equivalent_kg"] > 0
    assert r["overpressure_at_200m_kpa"] > 0

def test_flixborough_fad():
    from docs.case_study.flixborough import fad_assessment_study
    r = fad_assessment_study(100.0, flaw_depth_mm=5.0)
    assert "Kr" in r
    assert "Lr" in r
    assert "safe" in r
    assert 0 <= r["Kr"] <= 2.0

def test_piper_alpha_runs():
    from docs.case_study.piper_alpha import run_case_study
    result = run_case_study()
    assert result["casualties"]["fatalities"] == 167
    assert "psv_analysis" in result
    assert "gas_dispersion" in result
    assert "firewall_analysis" in result
    assert "evacuation_analysis" in result
    assert "lessons_learned" in result

def test_piper_alpha_psv():
    from docs.case_study.piper_alpha import psv_sizing_analysis
    r = psv_sizing_analysis()
    assert r["required_orifice_area_cm2"] > 0
    assert r["required_api_orifice_designation"] != "Unknown"

def test_piper_alpha_lessons():
    from docs.case_study.piper_alpha import lessons_learned
    lessons = lessons_learned()
    assert len(lessons) >= 8
    categories = [l["category"] for l in lessons]
    assert "Permit to Work (PTW) System" in categories

def test_piper_alpha_firewall():
    from docs.case_study.piper_alpha import firewall_analysis
    r = firewall_analysis()
    assert r["time_to_failure_pool_fire_min"] > 0
    assert r["time_to_failure_jet_fire_min"] > 0
    # Jet fire (250 kW/m²) has higher external flux than pool fire (150 kW/m²),
    # so it drives steel to failure at least as fast. Both are insulation-limited
    # (rockwool 50mm), so jet fire time <= pool fire time.
    assert r["time_to_failure_jet_fire_min"] <= r["time_to_failure_pool_fire_min"]

def test_gas_dispersion():
    from docs.case_study.piper_alpha import gas_dispersion_estimate
    r = gas_dispersion_estimate()
    assert r["time_to_flammable_atmosphere_s"] > 0
    assert len(r["dispersion_table"]) > 0
    # First distance should be above LEL (near source)
    assert r["dispersion_table"][0]["above_lel"] == True
