"""Enforce CLAUDE.md rule 1: model parameters and cited IDs are in the register."""
import ast
import io
import re
import tokenize
from collections import Counter
from dataclasses import fields
from pathlib import Path

from herd import dynamic, econ, emissions, interventions, market, model

# Upper-case names that are not parameters: labels, class groups and scenario sets.
NOT_PARAMETERS = {"SEASONS", "BASE", "ACHIEVABLE", "SCENARIOS", "STEER_CLASSES", "CALF_CLASSES",
                  "COW_CLASSES", "CODES", "NOT_EVALUATED",
                  "HELD", "SOLD", "PUBLISHED",   # stage 2 class labels and validation targets (V07, V08)
                  "DCCEEW_CLASSES", "EMISSION_CLASS"}   # stage 3 class labels

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "docs" / "assumptions_register.md"
PREFIXES = "HMFCETKXNDRGYIJP"
ID = rf"\b([{PREFIXES}])(\d{{2}})\b"


def comments_and_docstrings(path):
    source = path.read_text(encoding="utf-8")
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type == tokenize.COMMENT:
            yield token.string
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)):
            yield ast.get_docstring(node) or ""


def ids_in(text):
    """IDs in the text, with ranges such as H01-H08 expanded."""
    found = {a + b for a, b in re.findall(ID, text)}
    for prefix, first, last in re.findall(rf"\b([{PREFIXES}])(\d{{2}})-\1(\d{{2}})\b", text):
        found |= {f"{prefix}{n:02d}" for n in range(int(first), int(last) + 1)}
    return found


def test_every_id_in_code_has_exactly_one_register_row():
    code_ids = set()
    for path in (ROOT / "src" / "herd").rglob("*.py"):
        for text in comments_and_docstrings(path):
            code_ids |= ids_in(text)
    assert code_ids, "no parameter IDs found in src/herd/"

    rows = Counter(
        re.findall(rf"^\|\s*([{PREFIXES}]\d{{2}})\s*\|", REGISTER.read_text(encoding="utf-8"), re.M)
    )
    wrong = {i: rows[i] for i in sorted(code_ids) if rows[i] != 1}
    assert not wrong, f"register row count per code ID should be 1: {wrong}"


def code_field_names():
    """Names listed in the "Code field" column of any register table."""
    names, column = set(), None
    for line in REGISTER.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            column = None
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if "Code field" in cells:
            column = cells.index("Code field")
        elif column is not None:
            names |= {n.removesuffix("()") for n in re.findall(r"`([^`]+)`", cells[column])}
    return names


def test_every_model_parameter_is_in_a_code_field():
    # `name` is a scenario label, not a parameter.
    params = {f.name for f in fields(model.Scenario)} - {"name"}
    params |= {n for n in vars(model) if n.isupper()} - NOT_PARAMETERS
    missing = sorted(params - code_field_names())
    assert not missing, f"parameters with no register Code field: {missing}"


def defined_upper_names(module):
    """Upper-case names assigned at the top level of a module's own source (not imported)."""
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    names = set()
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        for t in targets:
            for n in ast.walk(t):
                if isinstance(n, ast.Name) and n.id.isupper():
                    names.add(n.id)
    return names


def test_every_stage_1_parameter_is_in_a_code_field():
    params = (defined_upper_names(emissions) | defined_upper_names(econ)) - NOT_PARAMETERS
    assert params, "no parameters found in emissions.py or econ.py"
    missing = sorted(params - code_field_names())
    assert not missing, f"stage 1 parameters with no register Code field: {missing}"


def test_every_stage_2_parameter_is_in_a_code_field():
    params = defined_upper_names(dynamic) - NOT_PARAMETERS
    assert params, "no parameters found in dynamic.py"
    missing = sorted(params - code_field_names())
    assert not missing, f"stage 2 parameters with no register Code field: {missing}"


def test_every_stage_3_parameter_is_in_a_code_field():
    params = defined_upper_names(interventions) - NOT_PARAMETERS
    assert params, "no parameters found in interventions.py"
    missing = sorted(params - code_field_names())
    assert not missing, f"stage 3 parameters with no register Code field: {missing}"


def test_every_market_parameter_is_in_a_code_field():
    params = defined_upper_names(market) - NOT_PARAMETERS
    assert params, "no parameters found in market.py"
    missing = sorted(params - code_field_names())
    assert not missing, f"market parameters with no register Code field: {missing}"
