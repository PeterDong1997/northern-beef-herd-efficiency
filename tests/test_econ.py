"""Tests for herd.econ (stage 1). Results are changes from S0, modelled data."""
import pytest

from herd import econ
from herd.model import BASE, SCENARIOS, run


def test_ramp():
    assert [econ.ramp(t, 2, 5) for t in range(1, 7)] == [0, 0.25, 0.5, 0.75, 1, 1]
    assert econ.ramp(1, 1, 1) == 1


def test_annuity_factor():
    assert econ.annuity_factor() == pytest.approx(15.3725, rel=1e-4)


def test_immediate_full_effect_npv_equals_annuity():
    r = econ.evaluate("S3", phase=(1, 1))
    assert r["npv"] == pytest.approx(r["delta_gm_full"] * econ.annuity_factor())
    assert r["share_of_full_value"] == pytest.approx(1)


def test_break_even_recovers_npv():
    r = econ.evaluate("S3")
    assert r["break_even_per_breeder_yr"] * r["breeders_s0"] * econ.annuity_factor() == pytest.approx(r["npv"])
    assert r["break_even_upfront"] == pytest.approx(r["npv"])
    gain = run(SCENARIOS[3])["gross_margin"] - run(BASE)["gross_margin"]
    assert r["delta_gm_full"] == pytest.approx(gain)


def test_slower_phase_in_is_worth_less():
    fast, base, slow = (econ.evaluate("S3", ph)["npv"] for ph in ((2, 5), None, (4, 12)))
    assert fast > base > slow > 0


def test_price_factor_moves_the_gain():
    low, high = econ.evaluate("S3", price_factor=0.8), econ.evaluate("S3", price_factor=1.2)
    assert low["npv"] < econ.evaluate("S3")["npv"] < high["npv"]


def test_emissions_cap_holds_total_at_s0():
    for code in ("S2", "S3"):
        r = econ.emissions_cap(code)
        assert r["emissions_capped_t"] == pytest.approx(r["emissions_s0_t"])
        assert r["ae_cap"] < BASE.total_ae
        assert 0 < r["gain_kept_share"] < 1


S3_EXPECTED = {"delta_gm_full": 3233675.8, "npv": 36112432, "break_even_per_breeder_yr": 86.89}


def test_s3_economics_regression():
    r = econ.evaluate("S3")
    for key, value in S3_EXPECTED.items():
        assert r[key] == pytest.approx(value, rel=0.005), key
