"""Tests for the DuckDB warehouse (herd.warehouse): keys, row counts, SQL checks and the marts.

The SQL checks live in sql/checks.sql as queries that return the failing rows. The marts are the
CSVs in data/marts that the Power BI project reads. They must equal the CSVs in data/processed that
they replace, which shows the warehouse did not change the model's numbers.
All data is modelled for a representative enterprise.
"""
import numpy as np
import pandas as pd
import pytest

from herd import warehouse as wh

CHECKS = wh.split_sql((wh.SQL / "checks.sql").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("warehouse")
    # No MLA data here, so the result is the same with or without local MLA data (tests/test_market.py covers that path)
    con = wh.build(db=out / "herd.duckdb", marts=out / "marts", mla_raw=out / "no_mla")
    yield con, out / "marts"
    con.close()


def count(con, table):
    return con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def test_checks_file_has_checks():
    assert len(CHECKS) >= 10


@pytest.mark.parametrize("name", list(CHECKS))
def test_sql_check_returns_no_rows(built, name):
    con, _ = built
    failing = con.execute(CHECKS[name]).df()
    assert failing.empty, f"check '{name}' failed on {len(failing)} row(s):\n{failing.to_string()}"


FACT_SOURCES = {  # fact table: the CSVs it is built from
    "fact_scenario_result": ["fact_scenario"], "fact_herd_class": ["fact_herd_class"],
    "fact_emissions": ["fact_emissions_scope"], "fact_projection": ["fact_dynamic_path", "fact_intervention_years"],
    "fact_intervention": ["fact_interventions"], "fact_macc": ["fact_macc"],
    "fact_sensitivity": ["fact_sensitivity"], "fact_economics": ["fact_economics"],
    "fact_benchmark": ["fact_benchmark"], "fact_emissions_cap": ["fact_emissions_cap"],
    "fact_dynamic_appraisal": ["fact_dynamic_appraisal"],
    "fact_intervention_validation": ["fact_intervention_validation"],
    "fact_dynamic_reproduction": ["fact_dynamic_reproduction"], "fact_carbon": ["fact_carbon"],
    "fact_waterfall": ["fact_waterfall"],
}


@pytest.mark.parametrize("fact", list(FACT_SOURCES))
def test_fact_row_count_equals_source_csv(built, fact):
    con, _ = built
    expected = sum(len(pd.read_csv(wh.PROCESSED / f"{s}.csv")) for s in FACT_SOURCES[fact])
    assert count(con, fact) == expected


def test_every_processed_csv_is_loaded():
    used = {s for sources in FACT_SOURCES.values() for s in sources} | {"dim_class", "dim_scenario_parameters"}
    assert used == {p.stem for p in wh.PROCESSED.glob("*.csv")}


def test_dimension_row_counts(built):
    con, _ = built
    assert count(con, "dim_scenario") == len(pd.read_csv(wh.PROCESSED / "dim_scenario_parameters.csv"))
    assert count(con, "dim_intervention") == len(pd.read_csv(wh.PROCESSED / "fact_interventions.csv"))
    assert count(con, "dim_class") == len(pd.read_csv(wh.PROCESSED / "dim_class.csv"))
    assert count(con, "dim_year") == wh.YEARS
    assert count(con, "dim_register") == len(wh.parse_register())


def assert_same_table(mart, source, name):
    assert list(mart.columns) == list(source.columns), f"{name}: columns differ"
    assert len(mart) == len(source), f"{name}: {len(mart)} rows against {len(source)}"
    for col in source.columns:
        a, b = mart[col], source[col]
        assert (a.isna() == b.isna()).all(), f"{name}.{col}: nulls differ"
        if pd.api.types.is_numeric_dtype(b) and not pd.api.types.is_bool_dtype(b):
            assert np.allclose(a.dropna().astype(float), b.dropna().astype(float), rtol=0, atol=1e-9), f"{name}.{col}"
        else:
            assert (a.dropna().astype(str) == b.dropna().astype(str)).all(), f"{name}.{col}"


@pytest.mark.parametrize("view,source", [(v, s) for v, s in wh.REPORT_VIEWS.items() if s])
def test_mart_equals_the_csv_it_replaces(built, view, source):
    _, marts = built
    assert_same_table(pd.read_csv(marts / f"{view}.csv"), pd.read_csv(wh.PROCESSED / f"{source}.csv"), view)


def test_committed_marts_match_a_fresh_build(built):
    _, marts = built
    local = {f"{v}.csv" for v in wh.MLA_VIEWS}   # gitignored, present only with local MLA data
    committed = sorted(p.name for p in wh.MARTS.glob("*.csv") if p.name not in local)
    assert sorted(p.name for p in marts.glob("*.csv")) == committed
    for p in marts.glob("*.csv"):
        assert p.read_text() == (wh.MARTS / p.name).read_text(), f"{p.name}: run python -m herd.warehouse"


def test_every_view_has_a_mart():
    assert {p.stem for p in wh.MARTS.glob("*.csv")} - set(wh.MLA_VIEWS) == set(wh.REPORT_VIEWS)


def test_register_status(built):
    con, _ = built
    by = dict(con.execute("SELECT status_simple, count(*) FROM dim_register GROUP BY 1").fetchall())
    assert by["test_anchor"] == 1 and by["not_applicable"] == 16 and by["mixed"] == 11
    assert sum(by.values()) == 154   # 141 in the first warehouse build, plus P01 to P13
    assert (by["sourced"], by["derived"], by["assumption"]) == (53, 38, 35)
    mixed = {r for (r,) in con.execute("SELECT register_id FROM dim_register WHERE status_simple = 'mixed'").fetchall()}
    assert mixed == {"D04", "R03", "G02", "I03", "I14", "I15", "J05", "J07", "J10", "J11", "J13"}
    assert dict(con.execute("SELECT register_id, status_simple FROM dim_register WHERE register_id IN ('E08', 'V04', 'R07')").fetchall()) \
        == {"E08": "test_anchor", "V04": "not_applicable", "R07": "not_applicable"}
    assert con.execute("SELECT sum(register_rows) FROM v_register_status").fetchone()[0] == 154


def test_simple_status_rule():
    assert wh.simple_status("Sourced") == "sourced"
    assert wh.simple_status("Derived: mapping of Cash Cow lactation classes is a modelling choice") == "derived"
    assert wh.simple_status("Derived: from a Sourced value") == "derived"   # words after ':' are explanation
    assert wh.simple_status("Sourced (case); break-even Derived") == "mixed"
    assert wh.simple_status("Derived (S2, S3); Assumption (S1)") == "mixed"
    assert wh.simple_status("Test anchor") == "test_anchor"
    assert wh.simple_status(None) == "not_applicable"
    with pytest.raises(ValueError):
        wh.simple_status("Guess")


def test_intervention_quadrant(built):
    con, _ = built
    q = dict(con.execute("SELECT intervention, quadrant FROM v_intervention_quadrant").fetchall())
    assert q["Phosphorus supplement, no response"] == "no emissions change"
    assert q["Cull all empty cows (S1)"] == "costs, cuts emissions"
    assert q["Sell all steers at 3, same $/kg"] == "pays, raises emissions"
    assert q["Sell all steers at 3, 13 c/kg discount"] == "costs and raises emissions"
    assert sum(v == "pays and cuts emissions" for v in q.values()) == 5   # the five win-win cases in the report


def test_benchmark_key_includes_region(built):
    con, _ = built
    n = con.execute("SELECT count(*) FROM (SELECT register_key FROM fact_benchmark GROUP BY 1 HAVING count(*) > 1)").fetchone()[0]
    assert n == 1   # V06 has two regions, so the ID alone is not a key
