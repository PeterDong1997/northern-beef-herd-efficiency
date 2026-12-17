"""Tests for herd.emissions and herd.benchmarks (stage 1). All values are modelled data."""
from dataclasses import replace

import pytest

from herd import benchmarks, emissions as em
from herd.model import BASE, SCENARIOS, W, dmi, run


def test_manure_methane_hand_calculation():
    # W 440, LWG 0.1, no lactation, spring DMD 0.55: intake 7.348 kg DM/day (E08)
    i = dmi(440, 0.1)
    vs = (i * (1 - 0.55) + 0.04 * i) * (1 - 0.08)
    per_day = vs * 0.19 * 0.99994 * 0.0047 * 0.6784
    assert per_day == pytest.approx(0.002007, rel=1e-3)          # kg CH4/head/day, N01 to N04
    assert per_day * 1000 / (i * 20.7) == pytest.approx(0.0132, rel=0.01)   # about 1.3% of enteric


def test_nitrous_oxide_per_kg_n():
    assert em.n2o_per_kg_n() == pytest.approx((0.002 + 0.21 * 0.0018) * 1.57)
    assert em.n2o_per_kg_n(frac_wet=1) == pytest.approx((0.002 + 0.21 * 0.0018 + 0.24 * 0.011) * 1.57)


def test_nitrogen_excretion_is_plausible_and_positive():
    for cls in W:
        n = em.n_excreted_kg(cls, 0.7)
        assert 10 < n < 50, (cls, n)          # kg N per head per year
    # lactating cows lose nitrogen in milk; calves drinking milk excrete more
    assert em.n_excreted_kg("cow_gt3", 0.7) < em.n_excreted_kg("cow_gt3", 0.0) + 1


def test_diesel_factor():
    t = em.diesel_t_co2e(50_000)
    assert t == pytest.approx(50_000 * 14 / 1000 * 38.6 * 70.7 / 1000)
    assert t * 1000 / (50_000 * 14) == pytest.approx(2.73, abs=0.01)      # kg CO2e per litre


def test_gwp_switch_rescales_each_gas():
    ar5, ar4 = em.inventory(BASE, "AR5"), em.inventory(BASE, "AR4")
    assert ar4["enteric"] == pytest.approx(ar5["enteric"] * 25 / 28)
    assert ar4["manure_ch4"] == pytest.approx(ar5["manure_ch4"] * 25 / 28)
    assert ar4["n2o"] == pytest.approx(ar5["n2o"] * 298 / 265)
    assert ar5["enteric"] == pytest.approx(run(BASE)["t_co2e"])          # matches the original model


S0_EXPECTED = {"enteric": 84761.04, "manure_ch4": 1078.06, "n2o": 1454.38, "diesel": 1910.31, "total": 89203.79}


def test_s0_inventory_regression():
    inv = em.inventory(BASE)
    for key, value in S0_EXPECTED.items():
        assert inv[key] == pytest.approx(value, rel=0.005), key
    assert em.intensity(inv) == pytest.approx(16.18, rel=0.005)
    assert em.intensity(inv, "enteric") == pytest.approx(run(BASE)["intensity_kgco2e_per_kglw"])


def test_live_export_toggle():
    inv = em.inventory(BASE)
    assert em.intensity(inv, exclude_live_export=True, share=0) == pytest.approx(em.intensity(inv))
    excluded = em.intensity(inv, exclude_live_export=True)
    assert excluded < em.intensity(inv)
    # liveweight removed equals the steers sold
    res = inv["_res"]
    assert res["_lw_sold_steers_kg"] == pytest.approx(res["steers_sold"] * BASE.w_steer, rel=1e-3)


def test_inventory_scales_with_carrying_capacity():
    a, b = em.inventory(BASE), em.inventory(replace(BASE, total_ae=25_000))
    assert b["total"] == pytest.approx(a["total"] / 2)
    assert em.intensity(b) == pytest.approx(em.intensity(a))


def test_benchmark_rows_on_their_own_basis():
    rows = benchmarks.comparison_rows()
    assert {r["id"] for r in rows} == {"V04", "V05", "V06"}
    kimberley = next(r for r in rows if r["id"] == "V04")
    assert kimberley["gwp_set"] == "AR5" and not kimberley["live_export_excluded"]
    for r in rows:
        assert r["model_s3"] < r["model_s0"]
    shares = benchmarks.share_rows()
    assert sum(r["share"] for r in shares) == pytest.approx(1)


def test_s3_has_lower_intensity_in_every_scope():
    s0, s3 = em.inventory(SCENARIOS[0]), em.inventory(SCENARIOS[3])
    for scope in ("enteric", "total"):
        assert em.intensity(s3, scope) < em.intensity(s0, scope)
