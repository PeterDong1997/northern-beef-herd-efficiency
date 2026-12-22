"""DuckDB star schema built from data/processed and the assumptions register.

Run ``python -m herd.export`` first, then ``python -m herd.warehouse``. It rebuilds
``data/warehouse/herd.duckdb`` (not committed), runs the SQL in ``sql/`` and writes every reporting view
to ``data/marts/<view>.csv``, which the Power BI project reads.

All data is modelled for a representative enterprise, not observed from any real business.
"""
import re
from pathlib import Path

import duckdb
import pandas as pd

from herd import ingest_mla, market
from herd.econ import YEARS   # R02: dim_year runs from 1 to the evaluation period

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
MARTS = ROOT / "data" / "marts"
DB = ROOT / "data" / "warehouse" / "herd.duckdb"
SQL = ROOT / "sql"
EXTERNAL = ROOT / "data" / "external"
REGISTER = ROOT / "docs" / "assumptions_register.md"

# One reporting view per table the Power BI project reads, plus two new ones.
REPORT_VIEWS = {  # view: the CSV in data/processed it replaces (None for a new view)
    "v_fact_scenario": "fact_scenario", "v_fact_herd_class": "fact_herd_class",
    "v_fact_waterfall": "fact_waterfall", "v_fact_interventions": "fact_interventions",
    "v_fact_macc": "fact_macc", "v_fact_dynamic_path": "fact_dynamic_path",
    "v_fact_dynamic_appraisal": "fact_dynamic_appraisal", "v_fact_intervention_years": "fact_intervention_years",
    "v_fact_emissions_scope": "fact_emissions_scope", "v_fact_emissions_cap": "fact_emissions_cap",
    "v_fact_benchmark": "fact_benchmark", "v_fact_intervention_validation": "fact_intervention_validation",
    "v_fact_dynamic_reproduction": "fact_dynamic_reproduction", "v_fact_sensitivity": "fact_sensitivity",
    "v_fact_carbon": "fact_carbon", "v_register_status": None, "v_intervention_quadrant": None,
    "v_barkly_benchmark": None,   # ABARES survey (CC BY 4.0) beside the model's S0 and S3
}
# Local MLA views: built only when raw MLA data is present, written to data/marts but gitignored (MLA terms:
# personal use), and left out of the committed marts, the drift check and the REPORT_VIEWS tests.
MLA_VIEWS = ("v_price_annual", "v_price_stress")
CSV_TABLES = ["dim_class", "dim_scenario_parameters", "fact_benchmark", "fact_carbon", "fact_dynamic_appraisal",
              "fact_dynamic_path", "fact_dynamic_reproduction", "fact_economics", "fact_emissions_cap",
              "fact_emissions_scope", "fact_herd_class", "fact_intervention_validation",
              "fact_intervention_years", "fact_interventions", "fact_macc", "fact_scenario",
              "fact_sensitivity", "fact_waterfall"]

# Words that make up the register's own status text, in the order they are tested.
STATUS_WORDS = ("sourced", "derived", "assumption")
# Register column headings that hold the description, value and source, by table layout.
NAME_COLUMNS = ("Description", "Reference", "Benchmark", "Cost item")
VALUE_COLUMNS = ("Value", "2026 value (2019 value)")
SOURCE_COLUMNS = ("Source", "Source or rationale")


def simple_status(text):
    """sourced, derived or assumption; mixed when the text before any ':' names more than one."""
    if text is None:
        return "not_applicable"
    if text.strip().lower() == "test anchor":
        return "test_anchor"
    head = text.split(":", 1)[0].lower()
    found = [w for w in STATUS_WORDS if re.search(rf"\b{w}\b", head)]
    if not found:
        raise ValueError(f"unrecognised register status: {text!r}")
    return found[0] if len(found) == 1 else "mixed"


def parse_register(path=REGISTER):
    """One row per register ID, read from the markdown tables whose first column heading is ID."""
    rows, section, header = [], None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        heading = re.match(r"^#{2,3} (.*)", line)
        if heading:
            section, header = heading.group(1), None
            continue
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "ID":
            header = cells
        elif header and re.fullmatch(r"[A-Z]\d{2}", cells[0]) and len(cells) == len(header):
            row = dict(zip(header, cells))
            pick = lambda names: next((row[n] for n in names if n in row), None)
            value = pick(VALUE_COLUMNS)
            if "Baseline" in row:
                value = f"baseline {row['Baseline']}; achievable {row['Achievable']}"
            status = row.get("Status")
            rows.append({"register_id": cells[0], "section": section,
                         "code_field": (row.get("Code field") or "").replace("`", "") or None,
                         "parameter_name": pick(NAME_COLUMNS), "value_text": value,
                         "source_text": pick(SOURCE_COLUMNS), "status_text": status,
                         "status_simple": simple_status(status)})
    df = pd.DataFrame(rows)
    if df.register_id.duplicated().any():
        raise ValueError(f"duplicate register IDs: {sorted(df.register_id[df.register_id.duplicated()])}")
    return df


def staged(df):
    return df.reset_index(drop=True).rename_axis("_row").reset_index()


def split_sql(text):
    """Queries in checks.sql: {name: query}, one per '-- check: name' line."""
    parts = re.split(r"^-- check: (.*)$", text, flags=re.M)
    return {name.strip(): query.strip().rstrip(";") for name, query in zip(parts[1::2], parts[2::2])}


def build_mla(con, marts, raw=ingest_mla.RAW):
    """Local MLA tables, views and marts, if raw MLA data is present. Returns True when they were built."""
    df = ingest_mla.read_raw(raw) if raw.exists() else pd.DataFrame()
    if df.empty:
        print(f"MLA tables skipped: no raw MLA data in {raw}. Run python -m herd.ingest_mla (MLA terms: personal use).")
        return False
    con.register("src_mla_daily", staged(df))
    for script in ("schema_mla", "load_mla", "views_mla"):
        con.execute((SQL / f"{script}.sql").read_text(encoding="utf-8"))
    stress = market.price_stress(con.execute("SELECT * FROM v_price_annual").df())
    con.register("src_price_stress", stress)
    con.execute("INSERT INTO fact_price_stress BY NAME SELECT * FROM src_price_stress")
    for view in MLA_VIEWS:
        con.execute(f"SELECT * FROM {view}").df().to_csv(marts / f"{view}.csv", index=False)
    return True


def build(db=DB, marts=MARTS, mla_raw=ingest_mla.RAW):
    """Rebuild the warehouse and the marts. Returns the open connection."""
    db.parent.mkdir(parents=True, exist_ok=True)
    marts.mkdir(parents=True, exist_ok=True)
    db.unlink(missing_ok=True)
    con = duckdb.connect(str(db))
    for name in CSV_TABLES:
        con.register(f"src_{name}", staged(pd.read_csv(PROCESSED / f"{name}.csv")))
    con.register("src_register", staged(parse_register()))
    con.register("src_year", pd.DataFrame({"year": range(1, YEARS + 1)}))
    con.register("src_abares", staged(pd.read_csv(EXTERNAL / "abares_regional_nt_qld.csv")))
    con.register("src_cpi", staged(pd.read_csv(EXTERNAL / "abs_cpi_all_groups_quarterly.csv")))
    for script in ("schema", "load", "views"):
        con.execute((SQL / f"{script}.sql").read_text(encoding="utf-8"))
    for view in REPORT_VIEWS:
        con.execute(f"SELECT * FROM {view}").df().to_csv(marts / f"{view}.csv", index=False)
    build_mla(con, marts, mla_raw)
    return con


def main():
    con = build()
    for (table,) in con.execute("SELECT table_name FROM information_schema.tables "
                          "WHERE table_catalog = current_database() ORDER BY 1").fetchall():
        print(f"{table:34s}{con.execute(f'SELECT count(*) FROM {table}').fetchone()[0]:>6}")
    con.close()


if __name__ == "__main__":
    main()
