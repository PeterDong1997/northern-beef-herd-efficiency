"""Stage 3: intervention cases, abatement and the Katherine check (V09, V10)."""
import pytest

from herd import emissions as em
from herd import interventions as iv
from herd.dynamic import project, steady_state, step
from herd.model import BASE, run


@pytest.fixture(scope="module")
def cases():
    return {c["label"]: c for c in iv.barkly_cases()}


@pytest.fixture(scope="module")
def katherine():
    return iv.katherine_rows()


def test_engine_emissions_and_liveweight_match_stage_1_in_steady_state():
    f = iv._barkly_base()[2][0]
    assert iv.year_emissions(f) == pytest.approx(em.inventory(BASE)["total"], rel=1e-6)
    assert iv.year_liveweight(f, iv.sale_kg(BASE)) == pytest.approx(run(BASE)["_lw_produced_kg"], rel=1e-9)


def test_phosphorus_with_no_response_costs_the_supplement_and_abates_nothing(cases):
    c = cases["Phosphorus supplement, no response"]
    base = c["base_rows"]
    assert all(r["treatment_cost"] == pytest.approx(iv.P_COST * r["head_on_hand"]) for r in c["case_rows"])
    assert [r["gross_margin"] for r in c["case_rows"]] == pytest.approx([r["gross_margin"] for r in base])
    assert iv.abatement(c)["annualised_avoided_t"] == pytest.approx(0, abs=1e-6)


def test_no_case_goes_over_carrying_capacity(cases):
    for c in cases.values():
        assert max(r["ae"] for r in c["case_rows"]) <= BASE.total_ae * (1 + 1e-9), c["label"]


def test_older_steers_raise_intensity_and_cut_breeders(cases):
    c = cases["Sell all steers at 3, 13 c/kg discount"]
    a = iv.abatement(c)
    assert a["annualised_avoided_t"] < 0
    assert c["case_rows"][-1]["joined"] < c["base_rows"][-1]["joined"]
    same = cases["Sell all steers at 3, same $/kg"]
    assert same["appraisal"]["annualised_npv"] > c["appraisal"]["annualised_npv"]


def test_break_even_cost_gives_zero_npv(cases):
    for label in ("Halve female deaths", "Halve calf loss"):
        c = next(v for k, v in cases.items() if k.startswith(label))
        be = iv.break_even(c)
        key = "female_mortality" if label.startswith("Halve female") else "calf_loss"
        base = iv.barkly()
        change = iv.half_female_deaths if key == "female_mortality" else iv.half_calf_loss
        case_p = change(base)
        start = steady_state(base)
        rows, _ = project(lambda t: case_p if t > iv.HEALTH_LAG else base, start,
                          extra_cost=lambda t, f: be * f[iv.HEALTH_TREATED[key]])
        from herd.dynamic import appraise
        assert appraise(c["base_rows"], rows)["npv"] == pytest.approx(0, abs=1.0)


def test_cost_per_tonne_is_levelised():
    for row in iv.macc_rows():
        if row["annualised_avoided_t"] > 0:
            assert row["cost_per_t"] == pytest.approx(-row["annualised_npv"] / row["annualised_avoided_t"])


def test_katherine_base_herd_matches_tables_134_to_137():
    p = iv.katherine()
    s = steady_state(p)
    f = step(p, s)[0]
    assert f["joined"] == pytest.approx(4722, rel=0.001)                # Table 136
    assert f["weaners"] == pytest.approx(2582, rel=0.005)
    assert f["weaning_rate"] == pytest.approx(0.5467, abs=0.001)
    assert f["breeder_deaths"] == pytest.approx(247, rel=0.02)
    assert f["sold_steer2"] == pytest.approx(924, rel=0.01)
    assert f["sold_steer3"] == pytest.approx(204, rel=0.01)
    assert f["sold_heifer2"] + f["sold_heifer2_empty"] == pytest.approx(371, rel=0.01)
    assert f["sold_cow"] == pytest.approx(523, rel=0.01)
    assert f["gross_margin"] == pytest.approx(1_179_459, rel=0.01)       # Table 137
    assert s.value(p) == pytest.approx(iv.KATH_HERD_VALUE, rel=1e-9)


def test_katherine_cases_have_the_published_signs(katherine):
    wrong = [r["case"] for r in katherine if not r["same_sign"]]
    assert not wrong


def test_katherine_ranking_agrees(katherine):
    n = len(katherine)
    d2 = sum((r["model_rank"] - r["published_rank"]) ** 2 for r in katherine)
    rho = 1 - 6 * d2 / (n * (n * n - 1))
    assert rho >= 0.95


def test_katherine_phosphorus_peak_deficit_and_payback(katherine):
    r = next(x for x in katherine if x["case"] == "Fix phosphorus deficiency")
    assert r["model_peak_deficit"] == pytest.approx(-328_345, rel=0.05)    # Table 153
    # J13: with the two steer age groups, cumulative cash is about $5,000 short of
    # zero at the end of year 2, so payback lands in year 3 against the published 2
    assert r["model_payback_year"] in (2, 3)


def test_katherine_phosphorus_steers_sold_match_table_151():
    from herd.interventions import KATH_P_MINUS, KATH_P_PLUS, _kath_p_herd
    from herd.dynamic import step, steady_state
    for d, published in ((KATH_P_MINUS, 903), (KATH_P_PLUS, 1209)):
        p = _kath_p_herd(d)
        f = step(p, steady_state(p))[0]
        sold = f["sold_steer1"] + f["sold_steer2"] + f["sold_steer3"]
        assert sold == pytest.approx(published, rel=0.01)
