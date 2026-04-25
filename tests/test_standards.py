"""Tests for standards library."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from standards.index import StandardsIndex, check_compliance, STANDARDS_LIBRARY
import standards.phase2  # noqa


class TestStandardsIndex:
    def test_phase1_a240_exists(self):
        idx = StandardsIndex()
        req = idx.get("ASTM_A240_316L")
        assert req.min_yield_mpa == 170

    def test_phase1_a36_exists(self):
        idx = StandardsIndex()
        req = idx.get("ASTM_A36")
        assert req.min_yield_mpa == 250

    def test_phase2_sa516_gr70(self):
        idx = StandardsIndex()
        req = idx.get("ASME_SA516_Gr70")
        assert req.min_yield_mpa == 260
        assert req.min_tensile_mpa == 485

    def test_phase2_api5l_x65(self):
        idx = StandardsIndex()
        req = idx.get("API_5L_X65")
        assert req.min_yield_mpa == 450

    def test_list_all(self):
        idx = StandardsIndex()
        all_stds = idx.list_all()
        assert len(all_stds) >= 19  # 5 Phase1 + 16 Phase2

    def test_not_found_raises(self):
        idx = StandardsIndex()
        with pytest.raises(Exception):
            idx.get("NONEXISTENT")


class TestCompliance:
    def test_316l_pass(self):
        r = check_compliance("ASTM_A240_316L", yield_mpa=200, tensile_mpa=520)
        assert r["passed"]

    def test_316l_fail_yield(self):
        r = check_compliance("ASTM_A240_316L", yield_mpa=150, tensile_mpa=520)
        assert not r["passed"]

    def test_a36_pass(self):
        r = check_compliance("ASTM_A36", yield_mpa=300, tensile_mpa=450)
        assert r["passed"]

    def test_a36_fail_tensile_high(self):
        r = check_compliance("ASTM_A36", yield_mpa=300, tensile_mpa=600)
        assert not r["passed"]

    def test_sa516_gr70_pass(self):
        r = check_compliance("ASME_SA516_Gr70", yield_mpa=280, tensile_mpa=500)
        assert r["passed"]
