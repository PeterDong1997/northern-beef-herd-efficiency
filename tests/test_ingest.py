"""Ingest parsing, paging and de-duplication on recorded or synthetic responses. No network calls.

The MLA fixtures are synthetic (tests/fixtures/README.md): no real MLA row is committed.
"""
import json
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from herd import _http, ingest_abares as ab, ingest_abs as abs_, ingest_mla as mla

FX = Path(__file__).parent / "fixtures"


def fixture(name):
    return (FX / name).read_bytes()


def test_synthetic_mla_fixtures_are_marked():
    for p in FX.glob("mla_*.json"):
        assert json.loads(p.read_text())["SYNTHETIC"].startswith("SYNTHETIC TEST DATA")


def fake_fetch(pages):
    calls = []

    def fetch(url, *a, **k):
        calls.append(url)
        return pages(url)
    fetch.calls = calls
    return fetch


def report_pages(url):
    return fixture("mla_synthetic_report_page2.json" if "page=2" in url else "mla_synthetic_report_page1.json")


def test_mla_paging_follows_pages_until_total():
    f = fake_fetch(report_pages)
    rows = mla.fetch_window(2, date(2001, 3, 1), date(2001, 3, 5), f, sleep=lambda s: None)
    assert [r["calendar_date"] for r in rows] == [f"2001-03-0{d}" for d in range(1, 6)]
    assert len(f.calls) == 2 and "page=1" in f.calls[0] and "page=2" in f.calls[1]
    assert set(rows[0]) == set(mla.FIELDS)


def test_mla_short_total_is_an_error():
    def short(url):
        d = json.loads(fixture("mla_synthetic_report_page1.json"))
        d["total number rows"] = 10
        return json.dumps(d).encode() if "page=1" in url else json.dumps({**d, "data": []}).encode()
    with pytest.raises(mla.StructureError, match="3 rows against 10"):
        mla.fetch_window(2, date(2001, 3, 1), date(2001, 3, 5), fake_fetch(short), sleep=lambda s: None)


def test_mla_structure_change_is_reported():
    with pytest.raises(mla.StructureError, match="data"):
        mla.fetch_window(2, date(2001, 3, 1), date(2001, 3, 5), fake_fetch(lambda u: b'{"rows": []}'))
    bad = json.loads(fixture("mla_synthetic_report_page1.json"))
    del bad["data"][0]["head_count"]
    with pytest.raises(mla.StructureError, match="head_count"):
        mla.fetch_window(2, date(2001, 3, 1), date(2001, 3, 5), fake_fetch(lambda u: json.dumps(bad).encode()))


def test_mla_indicator_list_checked():
    assert set(mla.read_indicators(fake_fetch(lambda u: fixture("mla_synthetic_indicator.json")))) == set(mla.INDICATORS)
    d = json.loads(fixture("mla_synthetic_indicator.json"))
    d["data"][1]["indicator_desc"] = "Something else"
    with pytest.raises(mla.StructureError, match="indicator 2"):
        mla.read_indicators(fake_fetch(lambda u: json.dumps(d).encode()))


def test_mla_windows_end_on_the_latest_date():
    w = mla.windows(date(2026, 12, 21))
    assert w[0] == (2010, date(2010, 1, 1), date(2010, 12, 31))
    assert w[-1] == (2026, date(2026, 1, 1), date(2026, 12, 21)) and len(w) == 17


def test_mla_latest_date_probes_back_over_http_500():
    seen = []

    def fetch(url, *a, **k):
        seen.append(url)
        if "fromDate=2001-03-10" in url:
            raise _http.HttpError(500, url)
        if "fromDate=2001-03-09" in url:
            return json.dumps({"data": []}).encode()
        return fixture("mla_synthetic_report_page1.json")
    assert mla.latest_date(fetch, today=date(2001, 3, 11), sleep=lambda s: None) == date(2001, 3, 8)


def test_mla_rerun_does_not_duplicate(tmp_path):
    rows = json.loads(fixture("mla_synthetic_report_page1.json"))["data"]
    mla.save_window(2, 2001, date(2001, 1, 1), date(2001, 12, 31), rows, "2026-01-01T00:00:00+00:00", tmp_path)
    mla.save_window(2, 2001, date(2001, 1, 1), date(2001, 12, 31), rows, "2026-02-01T00:00:00+00:00", tmp_path)
    assert len(list(tmp_path.glob("*.json"))) == 1
    # two files covering the same dates (an overlapping window) still give one row per day
    mla.save_window(2, 2002, date(2001, 1, 1), date(2002, 12, 31), rows, "2026-03-01T00:00:00+00:00", tmp_path)
    df = mla.read_raw(tmp_path)
    assert len(df) == 3 and (df.retrieved_at == "2026-03-01T00:00:00+00:00").all()


def test_http_retries_5xx_then_gives_up(monkeypatch):
    import urllib.error
    n = []

    def boom(*a, **k):
        n.append(1)
        raise urllib.error.HTTPError("u", 503, "x", {}, None)
    monkeypatch.setattr(_http.urllib.request, "urlopen", boom)
    waits = []
    with pytest.raises(_http.HttpError):
        _http.get_bytes("http://x", retries=2, sleep=waits.append)
    assert len(n) == 3 and waits == [2.0, 4.0]


def test_http_does_not_retry_a_404(monkeypatch):
    import urllib.error
    n = []

    def nf(*a, **k):
        n.append(1)
        raise urllib.error.HTTPError("u", 404, "x", {}, None)
    monkeypatch.setattr(_http.urllib.request, "urlopen", nf)
    with pytest.raises(_http.HttpError) as e:
        _http.get_bytes("http://x", sleep=lambda s: None)
    assert e.value.status == 404 and len(n) == 1


def test_abares_subset_keeps_nt_and_qld_and_listed_variables():
    out = ab.subset(pd.read_csv(FX / "abares_sample.csv"), "2026-12-22")
    assert list(out.columns) == ab.OUT_COLUMNS
    assert set(out.region) == {"NT Barkly Tablelands", "QLD Cape York and the Gulf"}
    assert set(out.variable) <= set(ab.VARIABLES)
    assert not out.variable.str.contains("Wool").any()


def test_abares_structure_change_is_reported():
    raw = pd.read_csv(FX / "abares_sample.csv")
    with pytest.raises(ab.StructureError, match="columns"):
        ab.subset(raw.rename(columns={"RSE": "Rse"}), "x")
    with pytest.raises(ab.StructureError, match="lacks variables"):
        ab.subset(raw[raw.Variable != "Beef herd at 30 June (no.)"], "x")


def test_abs_parse_and_series_key_check():
    text = fixture("abs_cpi_sample.csv").decode()
    rows = abs_.parse(text, "2026-12-22", min_quarters=6)
    assert [r[0] for r in rows] == ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2"]
    with pytest.raises(abs_.StructureError, match="series key changed"):
        abs_.parse(text.replace(",10001,", ",10002,"), "x", min_quarters=6)
    with pytest.raises(abs_.StructureError, match="columns changed"):
        abs_.parse(text.replace("OBS_VALUE", "VALUE"), "x", min_quarters=6)
    with pytest.raises(abs_.StructureError, match="gap"):
        abs_.parse("\n".join(l for i, l in enumerate(text.splitlines()) if i != 3), "x", min_quarters=5)
    with pytest.raises(abs_.StructureError, match="only 6 quarters"):
        abs_.parse(text, "x")
