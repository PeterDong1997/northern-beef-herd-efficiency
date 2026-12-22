"""Tests for the market and survey checks (herd.market, the ABARES and CPI tables, the local MLA tables).

No network calls. MLA values here are SYNTHETIC (invented, built in the test): no real MLA row is committed.
The survey tests use the committed ABARES subset, which is real CC BY 4.0 data.
"""
import json
from datetime import date, timedelta

import pandas as pd
import pytest

from herd import dynamic, ingest_mla as mla, market, warehouse as wh

pytestmark = pytest.mark.filterwarnings("ignore::FutureWarning")


# ------------------------------------------------------------------ small rules
def test_rse_flag_bands_are_inclusive_at_the_top():
    assert [market.rse_flag(x) for x in (0, 25, 25.01, 50, 50.01, 9588)] == \
        ["reliable", "reliable", "use with caution", "use with caution", "unreliable", "unreliable"]
    assert market.rse_flag(-60) == "unreliable" and market.rse_flag(-10) == "reliable"
    assert market.rse_flag(None) == market.rse_flag(float("nan")) == "no estimate"


def test_worst_rse_is_the_largest_component():
    assert market.worst_rse(13, 40, 21) == 40
    assert market.worst_rse(13, None, 21) is None


def test_sql_literals_match_the_constants():
    views = (wh.SQL / "views.sql").read_text()
    assert f"f.year >= {market.COMPARISON_START}" in views
    assert f"abs(r) <= {market.RSE_RELIABLE}" in views and f"abs(r) <= {market.RSE_CAUTION}" in views
    assert f"'{market.BARKLY_REGION}'" in views
    assert f"head_count, 0) < {market.LOW_VOLUME_HEAD}" in (wh.SQL / "views_mla.sql").read_text()
    assert f"> {market.DQ_MAX_GAP_DAYS};" in (wh.SQL / "checks_mla.sql").read_text()
    lo, hi = market.DQ_PRICE_RANGE
    assert f"NOT BETWEEN {lo} AND {hi}" in (wh.SQL / "checks_mla.sql").read_text()


# ------------------------------------------------------------------ stress engine
def test_stress_at_factor_one_equals_the_dynamic_appraisal():
    r = market.stress_case("S3", 1.0)
    base = dynamic.barkly_case("S3")[2]
    assert r["annualised_npv"] == pytest.approx(base["annualised_npv"], abs=1e-6)
    assert r["npv"] == pytest.approx(base["npv"], abs=1e-6)


def test_stress_scales_f01_and_f04_together_and_keeps_ratios():
    r = market.stress_case("S3", 0.8)
    assert r["p_steer"] == pytest.approx(3.2) and r["bull_price"] == pytest.approx(3200)


def test_stress_gain_rises_with_price():
    v = [market.stress_case("S3", f)["annualised_npv"] for f in (0.5, 0.8, 1.0, 1.2)]
    assert v == sorted(v) and v[0] > 0


# ------------------------------------------------------------------ survey comparison (committed, real data)
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("market")
    con = wh.build(db=out / "herd.duckdb", marts=out / "marts", mla_raw=out / "no_mla")
    yield con
    con.close()


def survey(variable, year):
    d = pd.read_csv(wh.EXTERNAL / "abares_regional_nt_qld.csv")
    r = d[(d.region == market.BARKLY_REGION) & (d.variable == variable) & (d.year == year)].iloc[0]
    return r.value, r.rse


def test_barkly_benchmark_matches_a_direct_calculation(built):
    got = built.execute("SELECT * FROM v_barkly_benchmark WHERE year = 2025").df().set_index("measure_order")
    sold, sold_rse = survey("Beef cattle sold (no.)", 2025)
    moved, moved_rse = survey("Beef cattle transferred off farm (no.)", 2025)
    herd, herd_rse = survey("Beef herd at 30 June (no.)", 2025)
    receipts, receipts_rse = survey("Beef cattle receipts ($)", 2025)
    costs, costs_rse = survey("Total cash costs ($)", 2025)
    assert got.survey_value[1] == pytest.approx((sold + moved) / herd)
    assert got.survey_value[2] == pytest.approx(sold / herd)
    assert got.survey_value[3] == pytest.approx(receipts / sold)
    assert got.survey_value[4] == pytest.approx(costs / herd)
    assert got.rse_pct[1] == max(sold_rse, moved_rse, herd_rse)
    assert got.rse_pct[3] == max(receipts_rse, sold_rse) and got.rse_pct[4] == max(costs_rse, herd_rse)
    assert list(got.rse_flag) == [market.rse_flag(x) for x in got.rse_pct]
    # the real-dollar column equals the nominal one in the reference year (latest full CPI year is 2025)
    assert got.survey_value_real[3] == pytest.approx(got.survey_value[3])


def test_barkly_benchmark_model_side_is_s0_and_s3(built):
    sc = pd.read_csv(wh.PROCESSED / "fact_scenario.csv")
    sc.index = sc.scenario.str[:2]
    sold = sc.steers_sold + sc.surplus_heifers_sold + sc.cull_cows_sold
    got = built.execute("SELECT * FROM v_barkly_benchmark WHERE year = 2020").df().set_index("measure_order")
    assert got.model_s0[1] == pytest.approx(sold["S0"] / sc.total_head["S0"])
    assert got.model_s3[1] == pytest.approx(sold["S3"] / sc.total_head["S3"])
    assert got.model_s0[3] == pytest.approx(sc.revenue["S0"] / sold["S0"])
    assert got.model_s0[4] == pytest.approx(sc.direct_costs["S0"] / sc.total_head["S0"])
    assert got.model_s3_minus_s0[1] == pytest.approx(got.model_s3[1] - got.model_s0[1])


def test_barkly_benchmark_covers_2016_to_latest_with_four_measures(built):
    years = built.execute("SELECT DISTINCT year FROM v_barkly_benchmark ORDER BY 1").df().year.tolist()
    assert years == list(range(2016, 2026))
    assert built.execute("SELECT count(*) FROM v_barkly_benchmark").fetchone()[0] == 40


def test_survey_tables_carry_blanks_as_nulls_and_sample_size(built):
    n_csv = (pd.read_csv(wh.EXTERNAL / "abares_regional_nt_qld.csv").variable != "Sample Contributing").sum()
    assert built.execute("SELECT count(*) FROM fact_abares_region_year").fetchone()[0] == n_csv
    assert built.execute("SELECT count(*) FROM fact_abares_region_year WHERE sample_size IS NULL").fetchone()[0] \
        < n_csv * 0.2
    assert built.execute("SELECT count(*) FROM fact_cpi_annual WHERE year = 2025").fetchone()[0] == 1


# ------------------------------------------------------------------ local MLA tables (SYNTHETIC data)
def write_synthetic_raw(raw, last=date(2013, 6, 30)):
    """Invented daily series: steer 200, 240, 300 c/kg in 2010 to 2012 and 300 in 2013 (weighted mean), heifer at
    0.90 and cow at 0.50 of steer, 1,000 head a day, plus five low-volume days a year at half the steer price."""
    price = {2010: 200.0, 2011: 240.0, 2012: 300.0, 2013: 300.0}
    for ind, ratio in ((2, 1.0), (12, 0.9), (13, 0.5), (3, 1.1), (14, 1.0), (0, 2.0)):
        for year in range(2010, last.year + 1):
            rows, d = [], date(year, 1, 1)
            while d <= min(date(year, 12, 31), last):
                odd = ind == 2 and d.month == 3 and d.day <= 5
                rows.append({"calendar_date": str(d), "species_id": "Cattle", "indicator_id": ind,
                             "indicator_desc": mla.INDICATORS[ind], "indicator_units": "c/kg lwt",
                             "head_count": 1.0 if odd else 1000.0,
                             "indicator_value": price[year] * ratio * (0.5 if odd else 1.0)})
                d += timedelta(days=1)
            mla.save_window(ind, year, date(year, 1, 1), min(date(year, 12, 31), last), rows, "2026-01-01T00:00:00+00:00", raw)
    return price


@pytest.fixture(scope="module")
def local(tmp_path_factory):
    out = tmp_path_factory.mktemp("local")
    price = write_synthetic_raw(out / "raw")
    con = wh.build(db=out / "herd.duckdb", marts=out / "marts", mla_raw=out / "raw")
    yield con, out / "marts", price
    con.close()


def test_mla_tables_are_skipped_without_raw_data(tmp_path, capsys):
    con = wh.build(db=tmp_path / "h.duckdb", marts=tmp_path / "m", mla_raw=tmp_path / "none")
    assert "MLA tables skipped" in capsys.readouterr().out
    tables = {t for (t,) in con.execute("SELECT table_name FROM information_schema.tables").fetchall()}
    assert not tables & {"dim_date", "fact_price_daily", "fact_price_stress", "v_price_annual"}
    assert not any((tmp_path / "m" / f"{v}.csv").exists() for v in wh.MLA_VIEWS)
    con.close()


def test_annual_means_plain_and_weighted(local):
    con, _, price = local
    a = con.execute("SELECT * FROM v_price_annual WHERE year = 2011").df().iloc[0]
    days = 365
    assert a.steer_days == days and a.low_volume_days == 5       # the five thin steer days
    odd_plain = (days - 5) * price[2011] + 5 * price[2011] * 0.5
    assert a.steer_plain == pytest.approx(odd_plain / days)
    weighted = ((days - 5) * 1000 * price[2011] + 5 * 1 * price[2011] * 0.5) / ((days - 5) * 1000 + 5)
    assert a.steer_weighted == pytest.approx(weighted)
    assert a.steer_weighted > a.steer_plain                       # thin days pull the plain mean down
    assert a.heifer_over_steer_weighted == pytest.approx(0.9 * price[2011] / weighted)
    assert a.cow_over_steer_plain == pytest.approx(0.5 * price[2011] / a.steer_plain)
    assert (a.f02, a.f03) == (0.95, 0.60)


def test_full_year_rule(local):
    con, _, _ = local
    full = dict(con.execute("SELECT year, full_year FROM v_price_annual").fetchall())
    assert full == {2010: True, 2011: True, 2012: True, 2013: False}


def test_ratio_summary_on_full_years_from_the_start_year(local):
    con, _, _ = local
    annual = con.execute("SELECT * FROM v_price_annual").df()
    s = market.ratio_summary(annual, start=2011)
    w = s[(s.ratio == "heifer / steer") & (s.basis == "weighted")].iloc[0]
    assert (w.years, w.first_year, w.last_year) == (2, 2011, 2012) and w.model == 0.95
    assert w["min"] <= w["median"] <= w["max"] and w["median"] == pytest.approx(0.9, abs=1e-3)


def test_price_stress_factors_and_reference_year(local):
    con, _, price = local
    stress = con.execute("SELECT * FROM v_price_stress").df().set_index("price_year")
    assert list(stress.index) == [2010, 2011, 2012]               # full years only
    cpi = dict(con.execute("SELECT year, cpi_mean FROM fact_cpi_annual").fetchall())
    annual = con.execute("SELECT year, steer_weighted FROM v_price_annual").df().set_index("year").steer_weighted
    ref = annual[2012] / cpi[2012]
    for y in (2010, 2011, 2012):
        assert stress.price_factor[y] == pytest.approx(annual[y] / cpi[y] / ref)
    assert stress.price_factor[2012] == pytest.approx(1.0)
    assert stress.s3_annualised_npv[2012] == pytest.approx(dynamic.barkly_case("S3")[2]["annualised_npv"], abs=1e-6)
    assert stress.s3_annualised_npv_vs_reference[2012] == pytest.approx(0, abs=1e-6)
    assert stress.p_steer_model[2010] == pytest.approx(4.0 * stress.price_factor[2010])
    assert stress.gain_positive.all()


def test_local_mla_sql_checks_pass_on_synthetic_data(local):
    con, _, _ = local
    for name, query in wh.split_sql((wh.SQL / "checks_mla.sql").read_text()).items():
        failing = con.execute(query).df()
        assert failing.empty, f"{name}:\n{failing.to_string()}"


def test_mla_gap_check_catches_a_missing_fortnight(tmp_path):
    raw = tmp_path / "raw"
    write_synthetic_raw(raw)
    path = raw / "indicator_12_2011.json"
    doc = json.loads(path.read_text())
    doc["data"] = [r for r in doc["data"] if not "2011-05-01" <= r["calendar_date"] <= "2011-05-25"]
    path.write_text(json.dumps(doc))
    con = wh.build(db=tmp_path / "h.duckdb", marts=tmp_path / "m", mla_raw=raw)
    checks = wh.split_sql((wh.SQL / "checks_mla.sql").read_text())
    q = next(v for k, v in checks.items() if k.startswith("no gap of more than 14 days"))
    assert len(con.execute(q).df()) == 1
    con.close()


def test_mla_marts_are_written_and_gitignored(local):
    _, marts, _ = local
    for v in wh.MLA_VIEWS:
        assert (marts / f"{v}.csv").exists()
    ignored = (wh.ROOT / ".gitignore").read_text()
    assert "data/raw/" in ignored and "data/marts/v_price_*.csv" in ignored and "data/local/" in ignored


def test_power_bi_fixed_mla_columns_match_the_views(local):
    """The Power BI project fixes the MLA columns so it can be generated without local MLA data."""
    from herd import powerbi as pb
    _, marts, _ = local
    for view, cols in pb.MLA_COLUMNS.items():
        df = pd.read_csv(marts / f"{view}.csv")
        assert [c for c, _ in cols] == list(df.columns), view
        assert [t for _, t in cols] == [str(d) for d in df.dtypes], view
