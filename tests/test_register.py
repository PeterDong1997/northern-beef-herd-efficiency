"""Enforce CLAUDE.md rule 1: parameter IDs cited in the code are in the register."""
import ast
import io
import re
import tokenize
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "docs" / "assumptions_register.md"
ID = r"\b([HMFCE])(\d{2})\b"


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
    for prefix, first, last in re.findall(r"\b([HMFCE])(\d{2})-\1(\d{2})\b", text):
        found |= {f"{prefix}{n:02d}" for n in range(int(first), int(last) + 1)}
    return found


def test_every_id_in_code_has_exactly_one_register_row():
    code_ids = set()
    for path in (ROOT / "src" / "herd").rglob("*.py"):
        for text in comments_and_docstrings(path):
            code_ids |= ids_in(text)
    assert code_ids, "no parameter IDs found in src/herd/"

    rows = Counter(
        re.findall(r"^\|\s*([HMFCE]\d{2})\s*\|", REGISTER.read_text(encoding="utf-8"), re.M)
    )
    wrong = {i: rows[i] for i in sorted(code_ids) if rows[i] != 1}
    assert not wrong, f"register row count per code ID should be 1: {wrong}"
