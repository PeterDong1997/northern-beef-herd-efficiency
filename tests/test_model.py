from dataclasses import replace

import pytest

from herd.model import SCENARIOS, ae, dmi, run

BY_ID = {s.name.split()[0]: s for s in SCENARIOS}


def test_dmi_matches_register_e08():
    assert dmi(440, 0.1) == pytest.approx(7.348, abs=0.001)


@pytest.mark.parametrize("sc", SCENARIOS, ids=list(BY_ID))
def test_scaled_herd_ae_sums_to_total_ae(sc):
    heads = run(sc)["_heads"]
    assert sum(h * ae(c) for c, h in heads.items()) == pytest.approx(sc.total_ae)


def test_non_self_replacing_herd_raises():
    with pytest.raises(ValueError, match="surplus heifers < 0"):
        run(replace(BY_ID["NF"], cull_empty=0.5))


# Values from the 2026-12-14 prototype output (representative, modelled data).
EXPECTED = {
    "S0": {
        "breeders_joined": 27035, "total_head": 65113, "weaners": 18918,
        "weaning_rate": 0.699761, "lw_produced_t": 5512.537, "t_co2e": 84761.04,
        "intensity_kgco2e_per_kglw": 15.376047, "revenue": 19735719,
        "direct_costs": 4881201, "gross_margin": 14854519, "gm_per_ae": 297.0904,
    },
    "S3": {
        "breeders_joined": 24780, "total_head": 66428, "weaners": 20763,
        "weaning_rate": 0.837894, "lw_produced_t": 6375.890, "t_co2e": 85287.36,
        "intensity_kgco2e_per_kglw": 13.376543, "revenue": 23000713,
        "direct_costs": 4912518, "gross_margin": 18088195, "gm_per_ae": 361.7639,
    },
}


@pytest.mark.parametrize("key", EXPECTED)
def test_regression_key_outputs(key):
    result = run(BY_ID[key])
    actual = {k: result[k] for k in EXPECTED[key]}
    assert actual == pytest.approx(EXPECTED[key], rel=0.005)
