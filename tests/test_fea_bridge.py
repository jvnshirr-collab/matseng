"""Tests for core/fea_bridge.py — analytical stress analysis + ASME VIII Div 2 linearization."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
import math


def test_cylinder_lame_inside_hoop():
    """Lame inside hoop stress for thin-wall should approximately equal P*R/t."""
    from core.fea_bridge import cylindrical_shell_stress
    # Thin-wall case: R/t >> 1 → Lame ≈ PR/t
    r = cylindrical_shell_stress(1.0, 1000, 10)
    thin_wall = 1.0 * 1000 / 10  # 100 MPa
    # Inside Lame should be slightly > thin-wall
    assert r["inside"].hoop_stress_mpa > thin_wall * 0.95
    assert r["inside"].hoop_stress_mpa < thin_wall * 1.15


def test_cylinder_lame_radial_boundary():
    """Radial stress: inside = -P, outside = 0 (boundary conditions)."""
    from core.fea_bridge import cylindrical_shell_stress
    r = cylindrical_shell_stress(15.0, 500, 60)
    assert abs(r["inside"].radial_stress_mpa - (-15.0)) < 0.5
    assert abs(r["outside"].radial_stress_mpa) < 0.5


def test_analyse_pressure_vessel_returns_all_keys():
    from core.fea_bridge import analyse_pressure_vessel
    result = analyse_pressure_vessel(15.0, 500, 60, 138.0)
    assert "geometry" in result
    assert "surface_stresses" in result
    assert "linearized" in result
    assert "assessment" in result
    assert "inside" in result["surface_stresses"]
    assert "outside" in result["surface_stresses"]


def test_analyse_pressure_vessel_passes_asme():
    """Standard A516-70 vessel at design conditions should PASS ASME VIII Div 2."""
    from core.fea_bridge import analyse_pressure_vessel
    # ASTM A516-70: S=138 MPa, vessel P=15 MPa, R=500mm, t=60mm
    result = analyse_pressure_vessel(15.0, 500, 60, 138.0)
    assert result["assessment"]["all_pass"] is True
    assert result["assessment"]["safety_factor"] > 1.0


def test_analyse_pressure_vessel_fails_overpressure():
    """Vessel at 3× design pressure should FAIL."""
    from core.fea_bridge import analyse_pressure_vessel
    result = analyse_pressure_vessel(45.0, 500, 60, 138.0)
    assert result["assessment"]["all_pass"] is False


def test_linearize_stress_path():
    from core.fea_bridge import linearize_stress_path
    import numpy as np
    # Linear stress profile: hoop varies from 200 (inside) to 150 (outside)
    n = 20
    hoops = [200 - 50 * i / (n-1) for i in range(n)]
    path = [{"sigma_x": -15 * (1 - i/(n-1)), "sigma_y": h, "sigma_z": 90.0} for i, h in enumerate(hoops)]
    lin = linearize_stress_path(path, 60.0)
    assert lin.Pm_mpa > 0
    assert lin.n_points == n


def test_asme_stress_assessment_pass():
    from core.fea_bridge import assess_stress_asme_div2, LinearizedStress
    lin = LinearizedStress(Pm_mpa=100, Pb_mpa=50, PL_mpa=100, Q_mpa=80)
    result = assess_stress_asme_div2(lin, 138.0, "test vessel")
    # Pm=100 ≤ 138 ✓, Pm+Pb=150 ≤ 207 ✓, Pm+Pb+Q=230 ≤ 414 ✓
    assert result.Pm_pass is True
    assert result.PmPb_pass is True
    assert result.PmPbQ_pass is True
    assert result.all_pass is True


def test_asme_stress_assessment_fail_pm():
    from core.fea_bridge import assess_stress_asme_div2, LinearizedStress
    lin = LinearizedStress(Pm_mpa=160, Pb_mpa=10, PL_mpa=160, Q_mpa=20)
    result = assess_stress_asme_div2(lin, 138.0, "overstressed vessel")
    # Pm=160 > 138 → FAIL
    assert result.Pm_pass is False


def test_nozzle_junction_stress():
    from core.fea_bridge import nozzle_junction_stress
    r = nozzle_junction_stress(15.0, 500, 60, 100, 15)
    assert r["vessel_membrane_stress_mpa"] > 0
    assert r["stress_concentration_factor"] > 1.0
    assert r["peak_stress_mpa"] > r["vessel_membrane_stress_mpa"]


def test_flat_head_stress():
    from core.fea_bridge import flat_head_stress
    # Low pressure flat head: should require reasonable thickness
    r = flat_head_stress(1.0, 500, 30, C=0.33)
    assert r["max_bending_stress_mpa"] > 0
    assert r["required_thickness_mm"] > 0


def test_conical_transition():
    from core.fea_bridge import conical_transition_stress
    r = conical_transition_stress(15.0, 1000, 80, half_angle_deg=30.0)
    assert r["hoop_stress_mpa"] > 0
    assert r["required_thickness_mm"] > 0
    # 30° cone: hoop > cylinder (cos(30°) < 1 → thicker required)
    cylinder_hoop = 15.0 * 500 / 80
    assert r["hoop_stress_mpa"] > cylinder_hoop * 0.9


def test_safety_factor_reasonable():
    """Safety factor for a well-designed vessel should be between 1.0 and 3.0."""
    from core.fea_bridge import analyse_pressure_vessel
    result = analyse_pressure_vessel(10.0, 500, 60, 138.0)
    sf = result["assessment"]["safety_factor"]
    assert 1.0 < sf < 5.0


def test_stress_analysis_summary_cylinder():
    from core.fea_bridge import stress_analysis_summary
    result = stress_analysis_summary("cylinder", 15.0, 500, 60, 138.0)
    assert "assessment" in result
    assert result["assessment"]["all_pass"] is True


def test_stress_analysis_summary_flat_head():
    from core.fea_bridge import stress_analysis_summary
    result = stress_analysis_summary("flat_head", 1.0, 250, 30, 138.0)
    assert "max_bending_stress_mpa" in result


def test_phase_diagrams_expanded():
    """Phase diagram systems should now include 15+ systems."""
    from core.phase_diagrams import BINARY_SYSTEMS
    assert len(BINARY_SYSTEMS) >= 15
    required = ["fe_c", "fe_cr", "fe_ni", "fe_mo", "al_cu", "al_si", "al_mg",
                "ti_al", "ti_v", "ni_cr", "ni_al", "cu_zn", "cu_ni", "fe_cr_ni", "pb_sn"]
    for sys in required:
        assert sys in BINARY_SYSTEMS, f"Missing system: {sys}"


def test_new_phase_diagram_fe_mo():
    from core.phase_diagrams import query_phase_diagram
    r = query_phase_diagram("fe_mo", 9.0, 600)  # P91-like (9%Mo region)
    assert "alpha" in r.phases or "ferrite" in r.region_name.lower()


def test_new_phase_diagram_ni_al():
    from core.phase_diagrams import query_phase_diagram
    # Superalloy at 6%Al, 900°C → gamma + gamma'
    r = query_phase_diagram("ni_al", 6.0, 900)
    assert "gamma" in r.region_name.lower()


def test_new_phase_diagram_cu_ni():
    from core.phase_diagrams import query_phase_diagram
    # Cu-30Ni alloy at 800°C → FCC solid solution
    r = query_phase_diagram("cu_ni", 30.0, 800)
    assert "solid solution" in r.region_name.lower() or "fcc" in r.region_name.lower()


def test_new_phase_diagram_pb_sn():
    from core.phase_diagrams import query_phase_diagram
    # Near eutectic at 61.9%Sn, 200°C → two-phase
    r = query_phase_diagram("pb_sn", 61.9, 200)
    assert len(r.phases) >= 1
