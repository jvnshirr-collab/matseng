"""Tests for core/units.py — unit conversions and hardness conversions."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from core.units import convert, hv_to_hrc, hrc_to_hv, hb_to_hrc, UnitConverter


class TestPressureConversions:
    def test_mpa_to_ksi(self):
        assert abs(convert(100, "MPa", "ksi") - 14.504) < 0.01

    def test_ksi_to_mpa(self):
        assert abs(convert(14.504, "ksi", "MPa") - 100) < 0.5

    def test_mpa_to_psi(self):
        assert abs(convert(1, "MPa", "psi") - 145.038) < 0.1

    def test_mpa_to_bar(self):
        assert abs(convert(10, "MPa", "bar") - 100) < 0.1

    def test_bar_to_psi(self):
        assert abs(convert(1, "bar", "psi") - 14.504) < 0.1

    def test_identity(self):
        assert convert(42, "MPa", "MPa") == 42


class TestTemperatureConversions:
    def test_c_to_f(self):
        assert abs(convert(100, "C", "F") - 212) < 0.1

    def test_f_to_c(self):
        assert abs(convert(212, "F", "C") - 100) < 0.1

    def test_c_to_k(self):
        assert abs(convert(0, "C", "K") - 273.15) < 0.01

    def test_k_to_c(self):
        assert abs(convert(273.15, "K", "C") - 0) < 0.01

    def test_freezing_point(self):
        assert abs(convert(32, "F", "C") - 0) < 0.1


class TestLengthConversions:
    def test_mm_to_in(self):
        assert abs(convert(25.4, "mm", "in") - 1.0) < 0.001

    def test_in_to_mm(self):
        assert abs(convert(1, "in", "mm") - 25.4) < 0.001

    def test_m_to_ft(self):
        assert abs(convert(1, "m", "ft") - 3.281) < 0.01


class TestHardnessConversions:
    def test_hv_to_hrc_low(self):
        hrc = hv_to_hrc(300)
        assert 25 < hrc < 35

    def test_hv_to_hrc_high(self):
        hrc = hv_to_hrc(600)
        assert 50 < hrc < 60

    def test_hv_to_hrc_below_range(self):
        with pytest.raises(Exception):
            hv_to_hrc(100)

    def test_hrc_to_hv_30(self):
        hv = hrc_to_hv(30)
        assert 280 < hv < 295

    def test_hrc_to_hv_50(self):
        hv = hrc_to_hv(50)
        assert 470 < hv < 500

    def test_hrc_to_hv_below_range(self):
        with pytest.raises(Exception):
            hrc_to_hv(10)

    def test_hb_to_hrc(self):
        hrc = hb_to_hrc(300)
        assert 25 < hrc < 40


class TestUnitConverter:
    def test_si_system(self):
        uc = UnitConverter("SI")
        val, unit = uc.to_display(100, "MPa", "ksi")
        assert val == 100
        assert unit == "MPa"

    def test_us_system(self):
        uc = UnitConverter("US")
        val, unit = uc.to_display(100, "MPa", "ksi")
        assert abs(val - 14.504) < 0.1
        assert unit == "ksi"
