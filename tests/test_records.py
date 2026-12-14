"""Record validation and parameter estimation, run on SYNTHETIC records only."""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from herd.model import BASE
from herd.records import estimate_parameters, reconcile_counts, validate

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "make_synthetic_records", ROOT / "scripts" / "make_synthetic_records.py")
synth = importlib.util.module_from_spec(spec)
spec.loader.exec_module(synth)

TRUTH = {
    ("H01", "heifer"): BASE.preg_heifer,
    ("H02", "first_lactation_cow"): BASE.preg_first,
    ("H03", "mature_cow"): BASE.preg_mature,
    ("H04", "heifer"): BASE.loss_first,
    ("H05", "first_lactation_cow"): BASE.loss_second,
    ("H06", "mature_cow"): BASE.loss_mature,
    ("H07", "age 2 to 3"): BASE.mort_young_cow,
    ("H08", "age 4 and over"): BASE.mort_mature,
    ("M02", "wet"): BASE.cull_empty,
    ("M02", "dry"): BASE.cull_empty,
}
SEEDS = range(200)


@pytest.fixture(scope="module")
def clean():
    return synth.make_records()


@pytest.fixture(scope="module")
def many_seeds():
    """Estimates from SEEDS independent synthetic datasets, stacked."""
    return pd.concat([estimate_parameters(synth.make_records(seed)) for seed in SEEDS])


def row(**kw):
    """One valid pregnancy diagnosis record, with overrides."""
    base = dict(
        nlis_id="SYN1", mob_id="M1", muster_date="2025-09-15",
        muster_type="pregnancy_diagnosis", animal_class="mature_cow",
        birth_year=2020, weight_kg=450, bcs=3.0, lactation_status="wet",
        pd_result="pregnant", foetal_age_months=4.0, calf_branded=None, disposal="none",
        disposal_reason=None,
    )
    return {**base, **kw}


def rules(df, **kw):
    return list(validate(df, **kw)["rule"])


def test_clean_synthetic_records_have_no_violations(clean):
    assert rules(clean) == []


def test_synthetic_records_are_labelled_and_seeded(clean):
    assert set(clean["data_label"]) == {"SYNTHETIC"}
    assert set(clean["muster_type"]) == {"branding_weaning", "pregnancy_diagnosis"}
    assert 280 <= clean["nlis_id"].nunique() <= 340
    pd.testing.assert_frame_equal(clean, synth.make_records())


@pytest.mark.parametrize("change, rule", [
    (dict(bcs=6.0), "DQ1"),
    (dict(bcs=2.7), "DQ1"),
    (dict(pd_result="empty"), "DQ2"),
    (dict(lactation_status=None), "DQ3"),
    (dict(weight_kg=950), "DQ5"),
    (dict(animal_class="heifer"), "DQ6"),
])
def test_each_row_rule_catches_its_error(change, rule):
    assert rules(pd.DataFrame([row(**change)])) == [rule]


def test_duplicate_id_within_a_muster_is_flagged_once():
    result = validate(pd.DataFrame([row(), row()]))
    assert list(result["rule"]) == ["DQ4"]
    assert list(result["row"]) == [1]
    assert "SYN1" in result["message"].iloc[0]


def mob_history():
    """Five cows, then: one culled, one died, one not seen again, one bought."""
    first = [row(nlis_id=f"SYN{i}", muster_date="2025-04-15",
                 muster_type="branding_weaning", pd_result=None,
                 foetal_age_months=None) for i in range(1, 6)]
    first[0]["disposal"] = "culled"
    second = [row(nlis_id="SYN2", disposal="died"), row(nlis_id="SYN3"),
              row(nlis_id="SYN4"), row(nlis_id="SYN6")]  # SYN5 is unaccounted for
    return pd.DataFrame(first + second)


def test_count_reconciliation_arithmetic():
    second = reconcile_counts(mob_history()).iloc[1]
    counts = second[["opening", "added", "sold", "culled", "died", "closing", "missing"]]
    # opening 4 (5 less 1 culled) + added 1 - died 1 - closing 3 = 1 missing
    assert counts.tolist() == [4, 1, 0, 0, 1, 3, 1]


def test_unexplained_gap_is_flagged_above_the_threshold_only():
    assert "DQ7" in rules(mob_history(), missing_threshold=0)
    assert "DQ7" not in rules(mob_history(), missing_threshold=1)


def test_every_planted_error_is_caught(clean):
    dirty, planted = synth.plant_errors(clean)
    found = validate(dirty)
    assert sorted(zip(found["rule"], found["row"])) == sorted(planted)
    assert {rule for rule, _ in planted} == {"DQ1", "DQ2", "DQ3", "DQ4"}


def test_committed_csv_matches_the_generator(clean):
    committed = pd.read_csv(ROOT / "data" / "synthetic" / "muster_records.csv")
    dirty, planted = synth.plant_errors(clean)
    assert len(committed) == len(dirty)
    assert len(validate(committed)) == len(planted)


def test_every_parameter_is_estimated_with_an_interval(clean):
    est = estimate_parameters(clean).set_index(["parameter", "group"])
    assert sorted(est.index) == sorted(TRUTH)
    assert (est["n"] > 20).all()
    assert ((0 <= est["lower"]) & (est["lower"] <= est["estimate"])
            & (est["estimate"] <= est["upper"]) & (est["upper"] <= 1)).all()


def test_interval_is_the_95_percent_wilson_interval():
    est = estimate_parameters(pd.DataFrame(
        [row(nlis_id=f"SYN{i}") for i in range(8)]
        + [row(nlis_id=f"SYN{i}", pd_result="empty", foetal_age_months=None)
           for i in range(8, 10)])).set_index(["parameter", "group"])
    # Published value for 8 successes in 10 trials: 0.4902 to 0.9433
    assert est.loc[("H03", "mature_cow"), ["lower", "upper"]].tolist() == pytest.approx(
        [0.4902, 0.9433], abs=1e-4)


def test_intervals_cover_the_s0_inputs_about_95_percent_of_the_time(many_seeds):
    for key, truth in TRUTH.items():
        rows = many_seeds[(many_seeds["parameter"] == key[0]) & (many_seeds["group"] == key[1])]
        covered = ((rows["lower"] <= truth) & (truth <= rows["upper"])).mean()
        assert 0.90 <= covered <= 0.99, (key, covered)


def test_mean_estimate_over_many_seeds_shows_no_bias(many_seeds):
    mean = many_seeds.groupby(["parameter", "group"])["estimate"].mean()
    for key, truth in TRUTH.items():
        assert mean[key] == pytest.approx(truth, abs=0.01), key


def calf_history():
    """Six cows pregnant in 2024 and what the 2025 branding muster shows."""
    tested = [row(nlis_id=i, muster_date="2024-09-15") for i in "ABCDEF"]

    def branding(nlis_id, **kw):
        return row(nlis_id=nlis_id, muster_date="2025-04-15", muster_type="branding_weaning",
                   pd_result=None, foetal_age_months=None, **kw)

    return pd.DataFrame(tested + [
        branding("A", lactation_status="dry", calf_branded="no"),   # lost
        branding("B", lactation_status="wet", calf_branded="yes"),  # reared
        branding("C", lactation_status="dry", calf_branded="yes"),  # weaned early
        branding("D", lactation_status="wet", calf_branded="no"),   # still milking
        branding("E", disposal="died", lactation_status=None),      # cow not seen
    ])                                                              # F: no record


def test_calf_loss_is_dry_and_no_calf_among_pregnant_cows_seen_again():
    est = estimate_parameters(calf_history()).set_index(["parameter", "group"])
    assert est.loc[("H06", "mature_cow"), ["estimate", "n"]].tolist() == [0.25, 4]
    assert est.loc[("H04", "heifer"), "n"] == 0


def test_calf_loss_follows_the_class_at_pregnancy_test():
    df = calf_history()
    df.loc[df["muster_type"] == "pregnancy_diagnosis", "animal_class"] = "heifer"
    est = estimate_parameters(df).set_index(["parameter", "group"])
    assert est.loc[("H04", "heifer"), "n"] == 4
    assert est.loc[("H06", "mature_cow"), "n"] == 0


def test_synthetic_calves_link_to_the_previous_pregnancy_test(clean):
    tested = clean[(clean["muster_date"] == "2024-09-15") & (clean["pd_result"] == "pregnant")]
    branding = clean[(clean["muster_date"] == "2025-04-15") & (clean["disposal"] == "none")]
    calved = branding[branding["calf_branded"] == "yes"]
    assert set(calved["nlis_id"]) <= set(tested["nlis_id"])
    assert set(calved["lactation_status"]) == {"wet"}
    assert set(branding.loc[branding["calf_branded"] == "no", "lactation_status"]) == {"dry"}


def test_completeness_is_reported_as_information_not_violations():
    df = pd.DataFrame([row(), row(nlis_id="SYN2", bcs=None, weight_kg=None),
                       row(nlis_id="SYN3", bcs=None), row(nlis_id="SYN4", disposal=None)])
    result = validate(df)
    assert len(result) == 0
    blanks = result.attrs["completeness"]
    assert list(blanks.index) == list(df.columns)
    assert blanks[["bcs", "weight_kg", "disposal", "nlis_id"]].tolist() == [0.5, 0.25, 0.25, 0.0]


def test_estimate_arithmetic_and_counts():
    df = pd.DataFrame([
        row(nlis_id="A", pd_result="empty", foetal_age_months=None, disposal="culled",
            disposal_reason="empty"),
        row(nlis_id="B", pd_result="empty", foetal_age_months=None),
        row(nlis_id="C"),
        row(nlis_id="D", disposal="died", pd_result=None, foetal_age_months=None),
        row(nlis_id="E", pd_result="empty", foetal_age_months=None, disposal="culled",
            disposal_reason="age"),  # age cull: not part of the empty cow split
    ])
    est = estimate_parameters(df).set_index(["parameter", "group"])
    assert est.loc[("H03", "mature_cow"), ["estimate", "n"]].tolist() == [0.25, 4]
    assert est.loc[("H08", "age 4 and over"), ["estimate", "n"]].tolist() == [0.2, 5]
    assert est.loc[("M02", "wet"), ["estimate", "n"]].tolist() == [0.5, 2]
    assert est.loc[("M02", "dry"), "n"] == 0


def test_a_sale_between_musters_is_not_counted_as_missing():
    df = mob_history()
    sale = row(nlis_id="SYN5", muster_date="2025-07-01", muster_type="sale",
               pd_result=None, foetal_age_months=None, disposal="sold")
    df = pd.concat([df, pd.DataFrame([sale])], ignore_index=True)
    counts = reconcile_counts(df)
    assert counts.iloc[1][["sold", "missing"]].tolist() == [1, 0]


def test_calf_loss_reports_pregnant_cows_lost_to_follow_up():
    est = estimate_parameters(calf_history()).set_index(["parameter", "group"])
    # E died and F has no record; A to D were seen again
    assert est.loc[("H06", "mature_cow"), "excluded"] == 2
    assert est.loc[("H04", "heifer"), "excluded"] == 0
    assert pd.isna(est.loc[("H03", "mature_cow"), "excluded"])


def test_test_with_no_later_branding_muster_is_not_lost_to_follow_up():
    later = row(nlis_id="A", muster_date="2025-09-15")
    df = pd.concat([calf_history(), pd.DataFrame([later])], ignore_index=True)
    est = estimate_parameters(df).set_index(["parameter", "group"])
    assert est.loc[("H06", "mature_cow"), ["n", "excluded"]].tolist() == [4, 2]
