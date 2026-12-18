import pytest

from herd.decompose import METRICS, decompose, levels
from herd.model import SCENARIOS, run

BY_ID = {s.name.split()[0]: s for s in SCENARIOS}


@pytest.mark.parametrize("metric", METRICS)
def test_s0_to_s3_equals_sum_of_the_two_effects(metric):
    rows = {r["step"]: r["change"] for r in decompose() if r["metric_key"] == metric}
    assert list(rows) == ["Breeding performance effect", "Culling effect"]
    total = levels(BY_ID["S3"])[metric] - levels(BY_ID["S0"])[metric]
    assert sum(rows.values()) == pytest.approx(total)


@pytest.mark.parametrize("key", ["S0", "S1", "S2", "S3"])
def test_empty_cows_culled_follow_the_culling_policy(key):
    result = run(BY_ID[key])
    assert result["empty_cows_tested"] > 0
    assert result["empty_cows_culled"] / result["empty_cows_tested"] == pytest.approx(
        BY_ID[key].cull_empty, abs=0.001
    )


def test_intensity_split_uses_all_on_farm_sources():
    from herd import emissions as em
    rows = {r["step"]: r["change"] for r in decompose() if r["metric_key"] == "intensity_kgco2e_per_kglw"}
    s0, s3 = BY_ID["S0"], BY_ID["S3"]
    total = em.intensity(em.inventory(s3)) - em.intensity(em.inventory(s0))
    assert sum(rows.values()) == pytest.approx(total)
    assert sum(rows.values()) != pytest.approx(run(s3)["intensity_kgco2e_per_kglw"] - run(s0)["intensity_kgco2e_per_kglw"])
