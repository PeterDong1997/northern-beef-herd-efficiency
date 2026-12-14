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

# Absolute tolerance on each proportion, about 2 to 3 sampling standard errors at
# this herd size (mortality: 3 x 0.015; the dry and wet M02 groups are smallest).
TOLERANCE = {"H01": 0.08, "H02": 0.08, "H03": 0.06, "H07": 0.045, "H08": 0.045, "M02": 0.17}


@pytest.fixture(scope="module")
def clean():
    return synth.make_records()


def row(**kw):
    """One valid pregnancy diagnosis record, with overrides."""
    base = dict(
        nlis_id="SYN1", mob_id="M1", muster_date="2025-09-15",
        muster_type="pregnancy_diagnosis", animal_class="mature_cow",
        birth_year=2020, weight_kg=450, bcs=3.0, lactation_status="wet",
        pd_result="pregnant", foetal_age_months=4.0, disposal="none",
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


def test_estimates_recover_the_s0_inputs(clean):
    est = estimate_parameters(clean)
    truth = {"H01": BASE.preg_heifer, "H02": BASE.preg_first, "H03": BASE.preg_mature,
             "H07": BASE.mort_young_cow, "H08": BASE.mort_mature, "M02": BASE.cull_empty}
    assert sorted(zip(est["parameter"], est["group"])) == [
        ("H01", "heifer"), ("H02", "first_lactation_cow"), ("H03", "mature_cow"),
        ("H07", "age 2 to 3"), ("H08", "age 4 and over"), ("M02", "dry"), ("M02", "wet")]
    for r in est.itertuples():
        assert r.n > 30
        assert abs(r.estimate - truth[r.parameter]) <= TOLERANCE[r.parameter], r.parameter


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
