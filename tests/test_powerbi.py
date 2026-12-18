"""Tests for the Power BI project in powerbi/ (built by herd.powerbi).

Power BI Desktop is not available here, so these tests check the files rather than run them: the
committed project matches what the generator writes, every JSON file parses, every field the report
and the DAX measures use exists in the model, and the figures the report should show agree with the CSVs.
"""
import filecmp
import json
import re

import pandas as pd

from herd import powerbi as pb

DATA = pb.DATA


def test_committed_project_matches_generator(tmp_path):
    pb.build(tmp_path)
    for folder in (pb.SM, pb.RP):
        a, b = tmp_path / folder / "definition", pb.OUT / folder / "definition"
        new = sorted(p.relative_to(a) for p in a.rglob("*") if p.is_file())
        old = sorted(p.relative_to(b) for p in b.rglob("*") if p.is_file())
        assert new == old, f"{folder}: run python -m herd.powerbi"
        _, mismatch, errors = filecmp.cmpfiles(a, b, [str(p) for p in new], shallow=False)
        assert not mismatch and not errors, f"{folder}: run python -m herd.powerbi ({mismatch[:3]})"
    assert (pb.OUT / f"{pb.NAME}.pbip").read_text() == (tmp_path / f"{pb.NAME}.pbip").read_text()


def test_json_files_parse():
    files = list(pb.OUT.glob("**/*.json")) + list(pb.OUT.glob("**/*.pbir")) + list(pb.OUT.glob("**/*.pbism")) + \
        list(pb.OUT.glob("**/.platform")) + list(pb.OUT.glob("*.pbip"))
    assert len(files) > 60
    for f in files:
        json.loads(f.read_text(encoding="utf-8"))


def test_dax_and_model_references_exist():
    fields = pb.model_fields()
    measures = {m for t in fields.values() for m in t["measures"]}
    for _, name, dax, _ in pb.MEASURES:
        for table, col in re.findall(r"(\w+)\[([^\]]+)\]", dax):
            assert col in fields[table]["columns"], f"{name}: {table}[{col}]"
        for ref in re.findall(r"(?<![\w\]])\[([^\]]+)\]", dax):
            assert ref in measures, f"{name}: [{ref}]"
    for (table, col), by in pb.SORT_BY.items():
        assert {col, by} <= fields[table]["columns"]
    for table, col, _, _ in pb.RELATIONSHIPS:
        assert col in fields[table]["columns"]


def _refs(obj):
    if isinstance(obj, dict):
        for kind, group in (("Column", "columns"), ("Measure", "measures")):
            inner = obj.get(kind)
            if isinstance(inner, dict) and "Entity" in inner.get("Expression", {}).get("SourceRef", {}):
                yield inner["Expression"]["SourceRef"]["Entity"], group, inner["Property"]
        for v in obj.values():
            yield from _refs(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _refs(v)


def test_report_fields_exist_and_six_pages():
    fields = pb.model_fields()
    pages = json.loads((pb.OUT / pb.RP / "definition/pages/pages.json").read_text())
    assert len(pages["pageOrder"]) == 6
    n = 0
    for f in (pb.OUT / pb.RP / "definition/pages").glob("*/visuals/*/visual.json"):
        for table, group, prop in _refs(json.loads(f.read_text())):
            assert prop in fields[table][group], f"{f.parent.name}: {table}.{prop}"
            n += 1
    assert n > 80


def _filters(obj):
    if isinstance(obj, dict):
        if "From" in obj and "Where" in obj:
            table = obj["From"][0]["Entity"]
            for where in obj["Where"]:
                cond = where["Condition"]
                cond = cond.get("Not", {}).get("Expression", cond)
                col = cond["In"]["Expressions"][0]["Column"]["Property"]
                yield table, col, [v[0]["Literal"]["Value"][1:-1].replace("''", "'") for v in cond["In"]["Values"]]
        for v in obj.values():
            yield from _filters(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _filters(v)


def test_filter_values_exist_in_data():
    """Visual filters and slicer defaults name values that are in the CSVs, so no page opens empty."""
    dim = set(pd.read_csv(DATA / "fact_scenario.csv").scenario.str[:2])
    n = 0
    for f in (pb.OUT / pb.RP / "definition/pages").glob("*/visuals/*/visual.json"):
        for table, col, vals in _filters(json.loads(f.read_text())):
            have = dim if table == "dim_scenario" else set(pd.read_csv(DATA / f"{table}.csv")[col].astype(str))
            assert set(vals) <= have, f"{table}.{col}: {set(vals) - have}"
            n += 1
    assert n >= 15


def test_figures_the_report_should_show():
    sc = pd.read_csv(DATA / "fact_scenario.csv").set_index(pd.read_csv(DATA / "fact_scenario.csv").scenario.str[:2])
    intensity = sc.t_co2e / sc.lw_produced_t
    assert round(intensity["S3"], 1) == 14.1 and round(intensity["S0"], 2) == 16.18
    assert round(intensity["S3"] / intensity["S0"] - 1, 3) == -0.130
    iv = pd.read_csv(DATA / "fact_interventions.csv")
    assert ((iv.annualised_npv > 0) & (iv.annualised_avoided_t > 0)).sum() == 5
    macc = pd.read_csv(DATA / "fact_macc.csv")
    assert (macc.cost_per_t <= macc.reference_carbon_price).sum() == 6
    val = pd.read_csv(DATA / "fact_intervention_validation.csv")
    assert val.same_sign.sum() == len(val) == 12
    assert (val.model_rank == val.published_rank).sum() == 9
