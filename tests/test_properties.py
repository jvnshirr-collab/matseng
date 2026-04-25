"""Tests for core/properties.py — mechanical and thermal calculations."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from core.properties import MechanicalPropertyCalc, ThermalPropertyCalc, PropertyInterpolator


class TestMechanicalCalc:
    def setup_method(self):
        self.calc = MechanicalPropertyCalc()

    def test_316l_properties(self):
        r = self.calc.calculate(yield_mpa=170, tensile_mpa=485, elastic_modulus_gpa=193)
        assert 90 < r.von_mises_limit_mpa < 110
        assert 80 < r.tresca_limit_mpa < 90
        assert 150 < r.asme_allowable_mpa < 170
        assert r.resilience_mj_m3 < 1.0  # No *1e3 bug

    def test_resilience_no_1e3(self):
        """Resilience for 316L must be ~0.075 MJ/m3, NOT 74.87."""
        r = self.calc.calculate(yield_mpa=170, tensile_mpa=485, elastic_modulus_gpa=193)
        assert 0.01 < r.resilience_mj_m3 < 1.0

    def test_high_strength(self):
        r = self.calc.calculate(yield_mpa=1100, tensile_mpa=1380, elastic_modulus_gpa=200)
        assert r.asme_allowable_mpa > 400
        assert r.toughness_approx_mj_m3 > 100

    def test_negative_yield_raises(self):
        with pytest.raises(Exception):
            self.calc.calculate(yield_mpa=-100, tensile_mpa=200)

    def test_yield_exceeds_tensile_raises(self):
        with pytest.raises(Exception):
            self.calc.calculate(yield_mpa=500, tensile_mpa=400)


class TestThermalCalc:
    def setup_method(self):
        self.calc = ThermalPropertyCalc()

    def test_steel_thermal(self):
        r = self.calc.calculate(
            conductivity_w_mk=51.0, expansion_per_c=11.7e-6,
            specific_heat_j_kgk=486, density_kg_m3=7850)
        assert r.thermal_diffusivity_m2_s > 0

    def test_negative_conductivity_raises(self):
        with pytest.raises(Exception):
            self.calc.calculate(conductivity_w_mk=-1, expansion_per_c=1e-5,
                                specific_heat_j_kgk=500)


class TestInterpolator:
    def setup_method(self):
        self.interp = PropertyInterpolator()

    def test_exact_match(self):
        r = self.interp.interpolate([20, 100, 200], [200, 190, 175], 100, "modulus")
        assert r.value == 190
        assert not r.interpolated

    def test_interpolation(self):
        r = self.interp.interpolate([20, 100, 200], [200, 190, 175], 60, "modulus")
        assert r.interpolated
        assert 193 < r.value < 197

    def test_extrapolation(self):
        r = self.interp.interpolate([20, 100, 200], [200, 190, 175], 300, "modulus")
        assert r.interpolated
        assert r.value < 175

    def test_too_few_points_raises(self):
        with pytest.raises(Exception):
            self.interp.interpolate([20], [200], 50, "x")
