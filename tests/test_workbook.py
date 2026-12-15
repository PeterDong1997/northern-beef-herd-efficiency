"""Tests for model/herd_efficiency_model.xlsx (built by herd.workbook).

Two groups. Structural tests read the file and run anywhere. Recalculation tests
recalculate it with LibreOffice headless; without LibreOffice they are skipped
with a message, never passed.
"""
import re
import shutil
import subprocess
import zipfile
from dataclasses import replace

import pytest
from openpyxl import load_workbook

from herd import workbook
from herd.model import SCENARIOS
from herd.practice import make_practice_records
from herd.workbook import RESULTS, TOLERANCE
from herd import stress
from herd.model import run

ROOT = workbook.OUT.parents[1]
REGISTER = ROOT / "docs" / "assumptions_register.md"
SHEETS = ["Summary", "Inputs", "Model", "Scenarios", "Costs", "Stress test", "Checks", "Practice data"]
# Functions that exist in both Excel 365 and LibreOffice without a prefix.
ALLOWED_FUNCTIONS = {"ABS", "AND", "AVERAGE", "COUNTIF", "IF", "INDEX", "ISNUMBER", "MATCH", "MAX", "MIN",
                     "OR", "SUM", "SUMPRODUCT", "TEXT"}
SOFFICE = shutil.which("soffice") or shutil.which("libreoffice")
NEEDS_LIBREOFFICE = pytest.mark.skipif(
    SOFFICE is None,
    reason="LibreOffice not found, so the workbook was NOT recalculated. Install it with "
           "`brew install --cask libreoffice` (macOS) or `sudo apt install libreoffice-calc` (Linux).")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    return workbook.build(tmp_path_factory.mktemp("xlsx") / "model.xlsx")


def recalculate(path, out_dir):
    """Recalculate with LibreOffice headless and return the converted copy's path."""
    out_dir.mkdir(exist_ok=True)
    profile = out_dir / "profile"
    subprocess.run([SOFFICE, f"-env:UserInstallation=file://{profile}", "--headless", "--convert-to", "xlsx",
                    "--outdir", str(out_dir), str(path)], check=True, capture_output=True, timeout=300)
    return out_dir / path.name


@pytest.fixture(scope="module")
def recalculated(built, tmp_path_factory):
    if SOFFICE is None:
        pytest.skip("LibreOffice not found; install with `brew install --cask libreoffice`")
    return load_workbook(recalculate(built, tmp_path_factory.mktemp("lo")), data_only=True)


def result_rows(ws):
    """Row of each result in the Model sheet's results block, keyed by Python run() key."""
    by_label = {}
    for row in ws.iter_rows(min_col=1, max_col=1):
        by_label[row[0].value] = row[0].row   # the last occurrence is the results block
    return {key: by_label[label] for key, label, *_ in RESULTS}


# ---------------------------------------------------------------- structural
def test_sheets_present_and_visible(built):
    wb = load_workbook(built)
    assert wb.sheetnames == SHEETS
    assert all(ws.sheet_state == "visible" for ws in wb)


def test_no_macros_links_or_pivot_tables(built):
    with zipfile.ZipFile(built) as z:
        names = z.namelist()
    assert built.suffix == ".xlsx"
    assert not any("vbaProject" in n or "externalLinks" in n or "pivot" in n.lower() for n in names)
    assert not load_workbook(built)._external_links


def test_only_portable_functions_and_no_other_files(built):
    used = set()
    for ws in load_workbook(built):
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    assert "[" not in cell.value.split('"')[0], f"link to another file? {ws.title}!{cell.coordinate}"
                    used |= set(re.findall(r"([A-Z][A-Z0-9.]*)\(", re.sub(r'"[^"]*"', "", cell.value)))
    assert used, "no formulas found"
    assert used <= ALLOWED_FUNCTIONS, f"functions outside the allowed set: {sorted(used - ALLOWED_FUNCTIONS)}"


def test_results_are_formulas_not_pasted_values(built):
    wb = load_workbook(built)
    for title, first_col in (("Summary", 1), ("Scenarios", 1), ("Stress test", 1), ("Model", 3)):
        for row in wb[title].iter_rows(min_col=first_col):
            for cell in row:
                assert not isinstance(cell.value, (int, float)), f"{title}!{cell.coordinate} holds a pasted number"


def test_every_input_cell_has_validation(built):
    wb = load_workbook(built)
    for title in ("Inputs", "Costs", "Summary"):
        ws = wb[title]
        covered = set()
        for dv in ws.data_validations.dataValidation:
            assert dv.showErrorMessage and dv.errorStyle == "stop"
            for rng in str(dv.sqref).split():
                for row in ws[rng] if ":" in rng else [[ws[rng]]]:
                    covered |= {c.coordinate for c in row}
        inputs = {c.coordinate for row in ws.iter_rows() for c in row
                  if c.fill and c.fill.fgColor.rgb == "00FFF2CC" and c.font.color and c.font.color.rgb == "000000FF"}
        assert inputs, f"no input cells found on {title}"
        assert inputs <= covered, f"{title}: input cells with no validation: {sorted(inputs - covered)}"


def test_inputs_ids_are_in_register(built):
    register = REGISTER.read_text(encoding="utf-8")
    rows = set(re.findall(r"^\|\s*([HMFCETKX]\d{2})\s*\|", register, re.M))
    ws = load_workbook(built)["Inputs"]
    ids = {str(r[0].value) for r in ws.iter_rows(min_row=7, max_col=1) if re.fullmatch(r"[A-Z]\d{2}", str(r[0].value))}
    assert ids and ids <= rows, f"Inputs IDs missing from the register: {sorted(ids - rows)}"
    costs = load_workbook(built)["Costs"]
    cost_ids = {costs[f"A{r}"].value for r in range(9, 15)}
    assert cost_ids <= rows


def test_unit_costs_are_blank_and_marked(built):
    ws = load_workbook(built)["Costs"]
    for r in range(9, 15):
        assert [ws[f"{c}{r}"].value for c in "DEF"] == [None, None, None]
    assert "enter your own" in ws["D8"].value


def test_python_reference_on_checks_matches_current_model(built):
    ws = load_workbook(built)["Checks"]
    table = {}
    for row in ws.iter_rows(min_row=7, min_col=12, max_col=12 + len(RESULTS)):
        if row[0].value:
            table[row[0].value] = [c.value for c in row[1:]]
    for sc in SCENARIOS:
        code = sc.name.split()[0]
        for cond in stress.CONDITIONS:
            try:
                res = run(stress.apply_condition(sc, cond))
            except ValueError:
                assert table[f"{code}|{cond}"][0] == "not self-replacing"
                continue
            assert table[f"{code}|{cond}"] == pytest.approx([res[k] for k, *_ in RESULTS])


def test_practice_data_is_labelled_synthetic_and_matches_generator(built):
    ws = load_workbook(built)["Practice data"]
    assert "SYNTHETIC" in ws["A1"].value
    rows = make_practice_records()
    assert ws.max_row == 5 + len(rows)
    assert {ws.cell(row=r, column=1).value for r in range(6, ws.max_row + 1)} == {"SYNTHETIC"}
    assert len({ws.cell(row=r, column=4).value for r in range(6, ws.max_row + 1)}) >= 4      # paddocks
    assert len({ws.cell(row=r, column=3).value for r in range(6, ws.max_row + 1)}) >= 3      # years


# ---------------------------------------------------------------- recalculated with LibreOffice
@NEEDS_LIBREOFFICE
def test_no_formula_errors_after_recalculation(recalculated):
    bad = [f"{ws.title}!{c.coordinate}={c.value}" for ws in recalculated for row in ws.iter_rows() for c in row
           if isinstance(c.value, str) and re.match(r"#(REF|VALUE|NAME|DIV/0|N/A|NUM|NULL)", c.value)]
    assert not bad, bad[:10]


@NEEDS_LIBREOFFICE
def test_every_scenario_matches_python_within_tolerance(recalculated):
    ws = recalculated["Model"]
    rows = result_rows(ws)
    for sc, col in zip(SCENARIOS, "CDEFG"):
        py = run(sc)
        for key, label, _fmt, is_count in RESULTS:
            excel = ws[f"{col}{rows[key]}"].value
            allowed = max(TOLERANCE * abs(py[key]), 0.5 if is_count else 0)
            assert abs(excel - py[key]) <= allowed, f"{sc.name} {label}: Excel {excel} vs Python {py[key]}"


@NEEDS_LIBREOFFICE
def test_stress_cases_match_python(recalculated):
    ws = recalculated["Model"]
    rows = result_rows(ws)
    s0, s3 = SCENARIOS[0], SCENARIOS[3]       # the chosen scenario defaults to S3
    for col, sc, cond in (("H", s0, "Low price"), ("I", s3, "Low price"), ("J", s0, "Poor season"), ("K", s3, "Poor season")):
        py = run(stress.apply_condition(sc, cond))
        for key in ("gm_per_ae", "kg_lw_per_ae", "intensity_kgco2e_per_kglw", "t_co2e"):
            assert ws[f"{col}{rows[key]}"].value == pytest.approx(py[key], rel=TOLERANCE), (col, key)


@NEEDS_LIBREOFFICE
def test_checks_sheet_reports_all_pass(recalculated):
    ws = recalculated["Checks"]
    assert ws["B4"].value == "ALL PASS", ws["C4"].value


@NEEDS_LIBREOFFICE
def test_blank_costs_give_net_benefit_equal_to_gain(recalculated):
    ws = recalculated["Costs"]
    assert ws["G16"].value == 0
    assert ws["G21"].value == pytest.approx(ws["G19"].value)
    assert ws["G19"].value == pytest.approx(
        run(SCENARIOS[3])["gm_per_ae"] - run(SCENARIOS[0])["gm_per_ae"], rel=TOLERANCE)


@NEEDS_LIBREOFFICE
def test_cost_equal_to_break_even_gives_zero_net_benefit(built, recalculated, tmp_path):
    break_even_total = recalculated["Costs"]["G25"].value
    wb = load_workbook(built)
    ws = wb["Costs"]
    ws["D9"], ws["E9"], ws["F9"] = break_even_total, 2, 2     # total x 2 units / 2 years
    ws["D10"], ws["E10"] = 0, 0
    edited = tmp_path / "break_even.xlsx"
    wb.save(edited)
    result = load_workbook(recalculate(edited, tmp_path / "lo"), data_only=True)["Costs"]
    assert result["G16"].value == pytest.approx(break_even_total)
    assert result["G21"].value == pytest.approx(0, abs=1e-6)
    assert result["G22"].value == pytest.approx(0, abs=1e-3)


@NEEDS_LIBREOFFICE
def test_chosen_scenario_that_cannot_self_replace_gives_na_not_an_error(built, tmp_path):
    wb = load_workbook(built)
    wb["Costs"]["D4"] = "S1"       # S1 is not self-replacing in a poor season
    edited = tmp_path / "s1.xlsx"
    wb.save(edited)
    out = load_workbook(recalculate(edited, tmp_path / "lo"), data_only=True)
    stress_ws = out["Stress test"]
    values = [stress_ws[f"E{r}"].value for r in range(1, 40)]
    assert "n/a" in values
    assert out["Checks"]["B4"].value == "ALL PASS"
