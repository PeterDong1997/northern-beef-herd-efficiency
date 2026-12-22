"""Power BI project (PBIP) for the dashboard, generated from the CSVs in data/marts.

Run ``python -m herd.powerbi`` after ``herd.export`` and ``herd.warehouse`` to rewrite ``powerbi/northern_beef_herd_efficiency.pbip``
and its two folders: the semantic model in TMDL (tables, Power Query, relationships, DAX measures) and the
report pages in PBIR. Open the .pbip in Power BI Desktop, set the DataFolder parameter, refresh, and save.

Every table reads its CSV through one function, ``fnCsv``, which joins the file name to the ``DataFolder``
parameter, so a moved folder needs one change. Column types come from the CSV contents, so a new column
does not break the load the way a fixed column count does.
"""
import json
import shutil
import uuid
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "marts"   # reporting views exported by herd.warehouse
OUT = ROOT / "powerbi"
NAME = "northern_beef_herd_efficiency"
SM = f"{NAME}.SemanticModel"
RP = f"{NAME}.Report"
NS = uuid.UUID("6f1d3c1e-9f6a-4a4e-8d7e-3b9f6b1e2a10")

# ---------------------------------------------------------------- semantic model
TABLES = ["fact_scenario", "fact_waterfall", "fact_interventions", "fact_macc", "fact_dynamic_path",
          "fact_dynamic_appraisal", "fact_intervention_years", "fact_emissions_scope", "fact_emissions_cap",
          "fact_benchmark", "fact_herd_class", "fact_intervention_validation", "fact_dynamic_reproduction",
          "fact_sensitivity", "fact_carbon", "v_register_status", "v_intervention_quadrant", "v_barkly_benchmark",
          "v_price_annual", "v_price_stress"]

# The two MLA tables are built only from local MLA data (MLA terms: personal use), so their CSVs are absent on a
# fresh clone. Their columns are fixed here, and their queries fall back to an empty table of the same shape.
MLA_COLUMNS = {
    "v_price_annual": [("year", "int64"), ("full_year", "bool"), ("steer_days", "int64"), ("heifer_days", "int64"),
                       ("cow_days", "int64"), ("low_volume_days", "int64"), ("steer_plain", "float64"),
                       ("heifer_plain", "float64"), ("cow_plain", "float64"), ("steer_weighted", "float64"),
                       ("heifer_weighted", "float64"), ("cow_weighted", "float64"),
                       ("heifer_over_steer_plain", "float64"), ("heifer_over_steer_weighted", "float64"),
                       ("cow_over_steer_plain", "float64"), ("cow_over_steer_weighted", "float64"),
                       ("f02", "float64"), ("f03", "float64"), ("heifer_weighted_minus_f02", "float64"),
                       ("cow_weighted_minus_f03", "float64"), ("cpi_mean", "float64")],
    "v_price_stress": [("price_year", "int64"), ("steer_weighted_c_per_kg", "float64"), ("cpi_mean", "float64"),
                       ("real_price_index", "float64"), ("price_factor", "float64"), ("p_steer_model", "float64"),
                       ("bull_price_model", "float64"), ("s3_annualised_npv", "float64"), ("s3_npv", "float64"),
                       ("s3_break_even_per_breeder_yr", "float64"), ("s3_annualised_npv_vs_reference", "float64"),
                       ("gain_positive", "bool")],
}
M_FIELD = {"str": "text", "object": "text", "float64": "number", "int64": "Int64.Type", "bool": "logical"}


def csv_name(table):
    """File in data/marts for a table: the old fact_* tables read the view of the same name with a v_ prefix."""
    return f"v_{table}.csv" if table.startswith("fact_") else f"{table}.csv"

CLASS_LABELS = {  # label, display order (youngest first, bulls last)
    "cow_lt1": ("Female weaners (under 1)", 1), "steer_lt1": ("Male weaners (under 1)", 2),
    "cow_1_2": ("Females 1 to 2 years", 3), "steer_1_2": ("Steers 1 to 2 years", 4),
    "cow_2_3": ("Cows 2 to 3 years", 5), "steer_2_3": ("Steers 2 to 3 years", 6),
    "cow_gt3": ("Cows over 3 years", 7), "bull_gt1": ("Bulls over 1 year", 8),
}
SOURCE_LABELS = {"enteric": "Enteric methane", "manure_ch4": "Manure methane",
                 "n2o": "Nitrous oxide", "diesel": "Diesel"}


def m_record(d):
    return "[" + ", ".join(f'{k} = "{v}"' for k, v in d.items()) + "]"


CODE_FROM_NAME = ("scenario_code", "string", 'Table.AddColumn({prev}, "scenario_code", each Text.Start([scenario], 2), type text)')
CODE_AS_IS = ("scenario_code", "string", 'Table.AddColumn({prev}, "scenario_code", each [scenario], type text)')
CLASS_NAMES = {k: v[0] for k, v in CLASS_LABELS.items()}
CLASS_ORDER = {k: str(v[1]) for k, v in CLASS_LABELS.items()}

# Columns each query adds after typing: (column, TMDL data type, M step with {prev} for the previous step).
ADDED = {
    "fact_scenario": [CODE_FROM_NAME],
    "fact_herd_class": [CODE_FROM_NAME,
                        ("class_label", "string", f'Table.AddColumn({{prev}}, "class_label", each Record.FieldOrDefault({m_record(CLASS_NAMES)}, [class], [class]), type text)'),
                        ("class_order", "int64", f'Table.AddColumn({{prev}}, "class_order", each Number.From(Record.FieldOrDefault({m_record(CLASS_ORDER)}, [class], "9")), Int64.Type)')],
    "fact_emissions_scope": [CODE_FROM_NAME,
                             ("source_label", "string", f'Table.AddColumn({{prev}}, "source_label", each Record.FieldOrDefault({m_record(SOURCE_LABELS)}, [source], [source]), type text)')],
    "fact_emissions_cap": [CODE_AS_IS],
    "fact_dynamic_path": [CODE_AS_IS],
    "fact_dynamic_appraisal": [CODE_AS_IS],
    "fact_macc": [("macc_order", "int64", 'Table.AddIndexColumn({prev}, "macc_order", 1, 1, Int64.Type)')],
    "fact_benchmark": [("benchmark_label", "string", 'Table.AddColumn({prev}, "benchmark_label", each [region] & ", " & [gwp_set] & " " & [scope], type text)')],
}
SORT_BY = {("fact_herd_class", "class_label"): "class_order", ("fact_macc", "intervention"): "macc_order",
           ("fact_waterfall", "step"): "step_order", ("dim_scenario", "scenario_code"): "sort_order",
           ("dim_scenario", "scenario_name"): "sort_order"}
# Lookup-style tables: show values as they are in table visuals rather than summing them.
NO_SUMMARY_TABLES = {"fact_interventions", "fact_intervention_validation", "fact_dynamic_reproduction",
                     "fact_benchmark", "fact_macc", "fact_dynamic_appraisal", "fact_emissions_cap",
                     "v_intervention_quadrant", "v_barkly_benchmark", "v_price_annual", "v_price_stress"}
MONEY = "\\$#,0"
COLUMN_FORMATS = {
    **{("fact_interventions", c): MONEY for c in ("annualised_npv", "npv", "peak_deficit", "break_even_per_female_yr", "cost_per_t")},
    ("fact_interventions", "annualised_avoided_t"): "#,0",
    ("fact_interventions", "payback_year"): "0",
    **{("fact_intervention_validation", c): MONEY for c in ("model_annualised_npv", "gap", "model_peak_deficit")},
    ("fact_intervention_validation", "published_annualised_npv"): MONEY,
    **{("fact_dynamic_reproduction", c): MONEY for c in ("model_annualised_npv", "published_annualised_npv", "annualised_gap", "model_npv", "published_npv")},
    ("fact_carbon", "accu_price"): "\\$#,0.00",
    **{("v_barkly_benchmark", c): "#,0.00" for c in ("survey_value", "survey_value_real", "model_s0", "model_s3",
                                                     "model_s3_minus_s0")},
    **{("v_barkly_benchmark", "rse_pct"): "0"},
    **{("v_price_annual", c): "0.000" for c in ("heifer_over_steer_plain", "heifer_over_steer_weighted", "cow_over_steer_plain",
                                                 "cow_over_steer_weighted", "f02", "f03", "heifer_weighted_minus_f02",
                                                 "cow_weighted_minus_f03")},
    **{("v_price_stress", c): MONEY for c in ("s3_annualised_npv", "s3_npv", "s3_annualised_npv_vs_reference")},
    ("v_price_stress", "s3_break_even_per_breeder_yr"): "\\$#,0.00",
    ("fact_benchmark", "published"): "0.0", ("fact_benchmark", "model_s0"): "0.0", ("fact_benchmark", "model_s3"): "0.0",
}
M_TYPE = {"str": "type text", "object": "type text", "float64": "type number", "int64": "Int64.Type"}
TMDL_TYPE = {"str": "string", "object": "string", "float64": "double", "int64": "int64", "bool": "boolean"}

DEFAULT_FOLDER = "C:\\northern-beef-herd-efficiency\\data\\marts\\"

FN_CSV = """(fileName as text) as table =>
let
    Folder = if Text.EndsWith(DataFolder, "\\") then DataFolder else DataFolder & "\\",
    Source = Csv.Document(File.Contents(Folder & fileName), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Blanks = Table.ReplaceValue(Promoted, "", null, Replacer.ReplaceValue, Table.ColumnNames(Promoted))
in
    Blanks"""

DIM_SCENARIO_M = """let
    Source = Table.SelectColumns(fact_scenario, {"scenario_code", "scenario"}),
    Renamed = Table.RenameColumns(Source, {{"scenario", "scenario_name"}}),
    Indexed = Table.AddIndexColumn(Renamed, "sort_order", 1, 1, Int64.Type)
in
    Indexed"""

RELATIONSHIPS = [(t, "scenario_code", "dim_scenario", "scenario_code")
                 for t in ("fact_scenario", "fact_herd_class", "fact_emissions_scope", "fact_emissions_cap",
                           "fact_dynamic_path", "fact_dynamic_appraisal")]

# (home table, name, DAX, format string)
MEASURES = [
    # Overview
    ("fact_scenario", "LW per AE", "AVERAGE ( fact_scenario[kg_lw_per_ae] )", "#,0.0"),
    ("fact_scenario", "GM per AE", "AVERAGE ( fact_scenario[gm_per_ae] )", "\\$#,0.00"),
    ("fact_scenario", "Emission t CO2e", "SUM ( fact_scenario[t_co2e] )", "#,0"),
    ("fact_scenario", "Intensity", "DIVIDE ( SUM ( fact_scenario[t_co2e] ), SUM ( fact_scenario[lw_produced_t] ) )", "0.00"),
    ("fact_scenario", "Intensity enteric only",
     "DIVIDE ( SUM ( fact_scenario[t_co2e_enteric] ), SUM ( fact_scenario[lw_produced_t] ) )", "0.00"),
    ("fact_scenario", "Intensity S0",
     'CALCULATE ( [Intensity], REMOVEFILTERS ( fact_scenario ), REMOVEFILTERS ( dim_scenario ), fact_scenario[scenario_code] = "S0" )', "0.00"),
    ("fact_scenario", "GM per AE S0",
     'CALCULATE ( [GM per AE], REMOVEFILTERS ( fact_scenario ), REMOVEFILTERS ( dim_scenario ), fact_scenario[scenario_code] = "S0" )', "\\$#,0.00"),
    ("fact_scenario", "Emission t CO2e S0",
     'CALCULATE ( [Emission t CO2e], REMOVEFILTERS ( fact_scenario ), REMOVEFILTERS ( dim_scenario ), fact_scenario[scenario_code] = "S0" )', "#,0"),
    ("fact_scenario", "Intensity vs Baseline %",
     "VAR Current = [Intensity]\nVAR Base = [Intensity S0]\nRETURN\n    IF ( NOT ISBLANK ( Current ), DIVIDE ( Current, Base ) - 1 )", "+0.0%;-0.0%;0.0%"),
    ("fact_scenario", "GM per AE vs Baseline",
     "VAR Current = [GM per AE]\nRETURN\n    IF ( NOT ISBLANK ( Current ), Current - [GM per AE S0] )", "+\\$#,0;-\\$#,0;\\$0"),
    ("fact_scenario", "Emissions vs Baseline %",
     "VAR Current = [Emission t CO2e]\nVAR Base = [Emission t CO2e S0]\nRETURN\n    IF ( NOT ISBLANK ( Current ), DIVIDE ( Current, Base ) - 1 )", "+0.0%;-0.0%;0.0%"),
    ("fact_waterfall", "Waterfall change", "SUM ( fact_waterfall[change] )", "+0.00;-0.00;0.00"),
    # Interventions and MACC
    ("fact_interventions", "Annualised NPV", "SUM ( fact_interventions[annualised_npv] )", MONEY),
    ("fact_interventions", "Avoided t CO2e a year", "SUM ( fact_interventions[annualised_avoided_t] )", "#,0"),
    ("fact_interventions", "Win-win cases",
     "COUNTROWS (\n    FILTER (\n        fact_interventions,\n        fact_interventions[annualised_npv] > 0\n            && fact_interventions[annualised_avoided_t] > 0\n    )\n)", "0"),
    ("fact_interventions", "Intervention cases", "COUNTROWS ( fact_interventions )", "0"),
    ("fact_macc", "Cost per t CO2e", "AVERAGE ( fact_macc[cost_per_t] )", MONEY),
    ("fact_macc", "MACC avoided t a year", "SUM ( fact_macc[annualised_avoided_t] )", "#,0"),
    ("fact_macc", "Carbon price", "MAX ( fact_macc[reference_carbon_price] )", "\\$#,0.00"),
    ("fact_macc", "Cases below carbon price",
     "COUNTROWS ( FILTER ( fact_macc, fact_macc[cost_per_t] <= fact_macc[reference_carbon_price] ) )", "0"),
    # 30-year projection
    ("fact_dynamic_path", "Cumulative net cash", "SUM ( fact_dynamic_path[cumulative_with_interest] )", MONEY),
    ("fact_dynamic_appraisal", "Dynamic NPV", "SUM ( fact_dynamic_appraisal[dynamic_npv] )", MONEY),
    ("fact_dynamic_appraisal", "Dynamic annualised NPV", "SUM ( fact_dynamic_appraisal[dynamic_annualised_npv] )", MONEY),
    ("fact_dynamic_appraisal", "Share of steady-state value kept",
     "AVERAGE ( fact_dynamic_appraisal[dynamic_share_of_stage1] )", "0.0%"),
    ("fact_dynamic_appraisal", "Peak cash deficit", "MIN ( fact_dynamic_appraisal[peak_deficit] )", MONEY),
    ("fact_dynamic_appraisal", "Payback",
     'VAR Deficit = MIN ( fact_dynamic_appraisal[peak_deficit] )\nVAR PaybackYear = MIN ( fact_dynamic_appraisal[payback_year] )\nRETURN\n'
     '    SWITCH (\n        TRUE (),\n        NOT HASONEVALUE ( fact_dynamic_appraisal[scenario] ), "Pick one scenario",\n'
     '        Deficit >= 0, "No cash deficit",\n        ISBLANK ( PaybackYear ), "No payback in 30 years",\n'
     '        "Year " & FORMAT ( PaybackYear, "0" )\n    )', None),
    ("fact_intervention_years", "Intervention cumulative net cash",
     "SUM ( fact_intervention_years[cumulative_with_interest] )", MONEY),
    ("fact_intervention_years", "Intervention net cash change", "SUM ( fact_intervention_years[delta_net_cash] )", MONEY),
    # Market and survey check (local MLA data)
    ("v_price_stress", "S3 annualised NPV by price year", "SUM ( v_price_stress[s3_annualised_npv] )", MONEY),
    # Emissions
    ("fact_emissions_scope", "Emissions by source t CO2e", "SUM ( fact_emissions_scope[t_co2e] )", "#,0"),
    ("fact_emissions_scope", "Enteric share",
     'DIVIDE (\n    CALCULATE ( SUM ( fact_emissions_scope[t_co2e] ), fact_emissions_scope[source] = "enteric" ),\n'
     '    SUM ( fact_emissions_scope[t_co2e] )\n)', "0.0%"),
    ("fact_emissions_cap", "Gain kept under cap", "AVERAGE ( fact_emissions_cap[gain_kept_share] )", "0.0%"),
    ("fact_emissions_cap", "AE given up under cap", "SUM ( fact_emissions_cap[ae_change] )", "#,0"),
    ("fact_benchmark", "Published intensity", "SUM ( fact_benchmark[published] )", "0.0"),
    ("fact_benchmark", "Model S0 intensity", "SUM ( fact_benchmark[model_s0] )", "0.0"),
    ("fact_herd_class", "Enteric t CO2e by class", "SUM ( fact_herd_class[t_co2e] )", "#,0"),
    # Checks
    ("fact_intervention_validation", "Model annualised NPV",
     "SUM ( fact_intervention_validation[model_annualised_npv] )", MONEY),
    ("fact_intervention_validation", "Published annualised NPV",
     "SUM ( fact_intervention_validation[published_annualised_npv] )", MONEY),
    ("fact_intervention_validation", "Same sign cases",
     'VAR Cases = COUNTROWS ( fact_intervention_validation )\n'
     'VAR SameSign = COUNTROWS ( FILTER ( fact_intervention_validation, fact_intervention_validation[same_sign] = TRUE () ) )\n'
     'RETURN\n    FORMAT ( SameSign + 0, "0" ) & " of " & FORMAT ( Cases, "0" )', None),
    ("fact_intervention_validation", "Same rank cases",
     'VAR Cases = COUNTROWS ( fact_intervention_validation )\n'
     'VAR SameRank = COUNTROWS ( FILTER ( fact_intervention_validation, fact_intervention_validation[model_rank] = fact_intervention_validation[published_rank] ) )\n'
     'RETURN\n    FORMAT ( SameRank + 0, "0" ) & " of " & FORMAT ( Cases, "0" )', None),
    ("fact_sensitivity", "Change from base GM gain per AE",
     'VAR Current = SUM ( fact_sensitivity[delta_gm_per_ae] )\n'
     'VAR Base = CALCULATE ( SUM ( fact_sensitivity[delta_gm_per_ae] ), fact_sensitivity[level] = "base" )\n'
     'RETURN\n    IF ( NOT ISBLANK ( Current ), Current - Base )', "+\\$#,0.00;-\\$#,0.00;\\$0.00"),
    ("fact_carbon", "Carbon value intensity basis", "SUM ( fact_carbon[illustrative_value_intensity_basis] )", MONEY),
    ("fact_carbon", "Carbon value absolute basis", "SUM ( fact_carbon[value_absolute_basis] )", MONEY),
]


def tag(*parts):
    return str(uuid.uuid5(NS, "|".join(parts)))


def q(name):
    """Quote a TMDL object name when it is not a plain identifier."""
    return name if name.replace("_", "").isalnum() and not name[0].isdigit() else "'" + name.replace("'", "''") + "'"


def load(name):
    """The mart a table reads; for the local MLA tables an empty frame with the fixed columns."""
    if name in MLA_COLUMNS:
        return pd.DataFrame({c: pd.Series(dtype=t if t != "bool" else "bool") for c, t in MLA_COLUMNS[name]})
    return pd.read_csv(DATA / csv_name(name))


def table_columns(name):
    df = load(name)
    cols = [(c, TMDL_TYPE[str(df[c].dtype)]) for c in df.columns]
    cols += [(c, t) for c, t, _ in ADDED.get(name, [])]
    return df, cols


def m_query(name, df):
    bools = [c for c in df.columns if str(df[c].dtype) == "bool"]
    pairs = ",\n        ".join(f'{{"{c}", {M_TYPE[str(df[c].dtype)]}}}' for c in df.columns if c not in bools)
    source = f'fnCsv("{csv_name(name)}")'
    if name in MLA_COLUMNS:   # a missing local file gives an empty table, so the page shows its note instead of an error
        shape = ", ".join(f"{c} = {M_FIELD[str(df[c].dtype)]}" for c in df.columns)
        source = f"try {source} otherwise #table(type table [{shape}], {{}})"
    steps = [("Source", source)]
    if bools:
        conv = ", ".join(f'{{"{c}", each _ = "True", type logical}}' for c in bools)
        steps.append(("Logical", f"Table.TransformColumns(Source, {{{conv}}})"))
    steps.append(("Typed", f'Table.TransformColumnTypes({steps[-1][0]}, {{\n        {pairs}\n    }}, "en-US")'))
    for _col, _t, expr in ADDED.get(name, []):
        steps.append((f"Add_{_col}", expr.format(prev=steps[-1][0])))
    body = ",\n".join(f"    {s} = {e}" for s, e in steps)
    return f"let\n{body}\nin\n    {steps[-1][0]}"


def indent(text, tabs):
    return "\n".join("\t" * tabs + line if line else "" for line in text.split("\n"))


def column_tmdl(table, col, dtype):
    summarize = dtype in ("string", "boolean") or table in NO_SUMMARY_TABLES or table == "dim_scenario" or \
        any(k in col for k in ("year", "order", "rank", "price"))
    lines = [f"\tcolumn {q(col)}", f"\t\tdataType: {dtype}"]
    fmt = COLUMN_FORMATS.get((table, col)) or ("0" if dtype == "int64" else None)
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines.append(f"\t\tlineageTag: {tag(table, col)}")
    lines.append(f"\t\tsummarizeBy: {'none' if summarize else 'sum'}")
    lines.append(f"\t\tsourceColumn: {col}")
    if (table, col) in SORT_BY:
        lines.append(f"\t\tsortByColumn: {SORT_BY[(table, col)]}")
    lines += ["", "\t\tannotation SummarizationSetBy = Automatic", ""]
    return "\n".join(lines)


def measure_tmdl(table, name, dax, fmt):
    if "\n" in dax:
        lines = [f"\tmeasure {q(name)} =", indent(dax, 3)]
    else:
        lines = [f"\tmeasure {q(name)} = {dax}"]
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    lines += [f"\t\tlineageTag: {tag(table, 'measure', name)}", ""]
    return "\n".join(lines)


def table_tmdl(name, cols, m):
    parts = [f"table {name}", f"\tlineageTag: {tag(name)}", ""]
    for t, mname, dax, fmt in MEASURES:
        if t == name:
            parts.append(measure_tmdl(t, mname, dax, fmt))
    for c, dt in cols:
        parts.append(column_tmdl(name, c, dt))
    parts += [f"\tpartition {name} = m", "\t\tmode: import", "\t\tsource =", indent(m, 4), "",
              "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(parts)


def semantic_model():
    files = {}
    files["definition.pbism"] = json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}}, indent=2)
    files[".platform"] = platform("SemanticModel")
    files["definition/database.tmdl"] = "database\n\tcompatibilityLevel: 1567\n"
    order = ["DataFolder", "fnCsv"] + TABLES + ["dim_scenario"]
    files["definition/model.tmdl"] = "\n".join([
        "model Model", "\tculture: en-US", "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-AU", "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
        f"annotation PBI_QueryOrder = {json.dumps(order)}", "", "annotation __PBI_TimeIntelligenceEnabled = 0", "",
        'annotation PBI_ProTooling = ["DevMode"]', ""] + [f"ref table {t}" for t in TABLES + ["dim_scenario"]] + [""])
    files["definition/expressions.tmdl"] = "\n".join([
        f'expression DataFolder = "{DEFAULT_FOLDER}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]',
        f"\tlineageTag: {tag('DataFolder')}", "", "\tannotation PBI_ResultType = Text", "",
        "expression fnCsv =", indent(FN_CSV, 2), f"\tlineageTag: {tag('fnCsv')}", "",
        "\tannotation PBI_ResultType = Function", ""])
    for name in TABLES:
        df, cols = table_columns(name)
        files[f"definition/tables/{name}.tmdl"] = table_tmdl(name, cols, m_query(name, df))
    files["definition/tables/dim_scenario.tmdl"] = table_tmdl(
        "dim_scenario", [("scenario_code", "string"), ("scenario_name", "string"), ("sort_order", "int64")], DIM_SCENARIO_M)
    files["definition/relationships.tmdl"] = "\n".join(
        f"relationship {tag('rel', a, b)}\n\tfromColumn: {a}.{ac}\n\ttoColumn: {b}.{bc}\n" for a, ac, b, bc in RELATIONSHIPS)
    return files


def platform(kind):
    return json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": kind, "displayName": NAME},
        "config": {"version": "2.0", "logicalId": tag("platform", kind)}}, indent=2)


def model_fields():
    """Every table with its columns and measures, for checking the report's field references."""
    fields = {}
    for name in TABLES:
        _, cols = table_columns(name)
        fields[name] = {"columns": {c for c, _ in cols}, "measures": set()}
    fields["dim_scenario"] = {"columns": {"scenario_code", "scenario_name", "sort_order"}, "measures": set()}
    for t, mname, _, _ in MEASURES:
        fields[t]["measures"].add(mname)
    return fields


# ---------------------------------------------------------------- report
# Report settings and theme references as saved by Power BI Desktop; the theme files sit in
# the report folder's StaticResources, which this module does not rewrite.
REPORT_JSON = r'''{"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json","themeCollection":{"baseTheme":{"name":"Fluent2-CY26SU11","reportVersionAtImport":{"visual":"2.15.0","report":"3.4.0","page":"2.3.1"},"type":"SharedResources"},"customTheme":{"name":"Herd_Efficiency_Text_v300029865802676820596.json","reportVersionAtImport":{"visual":"2.15.0","report":"3.4.0","page":"2.3.1"},"type":"RegisteredResources"}},"objects":{"section":[{"properties":{"verticalAlignment":{"expr":{"Literal":{"Value":"'Top'"}}}}}],"outspacePane":[{"properties":{"expanded":{"expr":{"Literal":{"Value":"false"}}}}}]},"resourcePackages":[{"name":"SharedResources","type":"SharedResources","items":[{"name":"Fluent2-CY26SU11","path":"BaseThemes/Fluent2-CY26SU11.json","type":"BaseTheme"}]},{"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":"Herd_Efficiency_Text_v300029865802676820596.json","path":"Herd_Efficiency_Text_v300029865802676820596.json","type":"CustomTheme"}]}],"settings":{"useStylableVisualContainerHeader":true,"exportDataMode":"AllowSummarized","defaultDrillFilterOtherVisuals":true,"allowChangeFilterTypes":true,"useEnhancedTooltips":true,"filterPaneHiddenInEditMode":true,"useDefaultAggregateDisplayName":true,"queryLimitOption":"None","customMemoryLimit":"1048576","customTimeoutLimit":"225"},"linguisticSchemaSyncVersion":2}'''
VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json"
NOTE = "Representative enterprise, modelled data. Compare differences between scenarios, not absolute profit."


def lit(v):
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": "'" + v.replace("'", "''") + "'"}}}


def C(table, col):
    return ("col", table, col)


def M(table, measure):
    return ("measure", table, measure)


def S(table, col):
    return ("sum", table, col)


def field(f):
    kind, t, p = f
    src = {"Expression": {"SourceRef": {"Entity": t}}, "Property": p}
    if kind == "col":
        return {"Column": src}, f"{t}.{p}", p
    if kind == "measure":
        return {"Measure": src}, f"{t}.{p}", p
    return {"Aggregation": {"Expression": {"Column": src}, "Function": 0}}, f"Sum({t}.{p})", f"Sum of {p}"


def proj(f, display=None, active=False):
    fd, qref, nref = field(f)
    out = {"field": fd, "queryRef": qref, "nativeQueryRef": nref}
    if display:
        out["displayName"] = display
    if active:
        out["active"] = True
    return out


def in_filter(table, col, values, negate=False):
    cond = {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": col}}],
                   "Values": [[{"Literal": {"Value": "'" + v.replace("'", "''") + "'"}}] for v in values]}}
    if negate:
        cond = {"Not": {"Expression": cond}}
    return {"Version": 2, "From": [{"Name": "f", "Entity": table, "Type": 0}], "Where": [{"Condition": cond}]}


def cat_filter(name, table, col, values, negate=False):
    return {"name": name, "field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}},
            "type": "Categorical", "filter": in_filter(table, col, values, negate), "howCreated": "User"}


class Page:
    def __init__(self, key, display):
        self.name = tag("page", key).replace("-", "")[:20]
        self.display = display
        self.visuals = []
        self.interactions = []
        self.key = key

    def add(self, key, vtype, pos, roles=None, title=None, filters=None, objects=None, sort=None, vco=None):
        name = tag("visual", self.key, key).replace("-", "")[:20]
        x, y, w, h = pos
        visual = {"visualType": vtype}
        if roles:
            qs = {}
            for role, items in roles.items():
                qs[role] = {"projections": [proj(*i) if isinstance(i, tuple) and isinstance(i[0], tuple) else proj(i)
                                            for i in items]}
                if role == "Category" or (vtype in ("slicer", "advancedSlicerVisual") and role == "Values"):
                    qs[role]["projections"][0]["active"] = True if role == "Category" else qs[role]["projections"][0].get("active", None)
                    if qs[role]["projections"][0]["active"] is None:
                        del qs[role]["projections"][0]["active"]
            visual["query"] = {"queryState": qs}
            if sort:
                f, direction = sort
                visual["query"]["sortDefinition"] = {"sort": [{"field": field(f)[0], "direction": direction}],
                                                     "isDefaultSort": False}
        if objects:
            visual["objects"] = objects
        vco = dict(vco or {})
        if title:
            vco["title"] = [{"properties": {"show": lit(True), "text": lit(title)}}]
        if vco:
            visual["visualContainerObjects"] = vco
        visual["drillFilterOtherVisuals"] = True
        container = {"$schema": VC, "name": name,
                     "position": {"x": x, "y": y, "z": len(self.visuals), "height": h, "width": w,
                                  "tabOrder": len(self.visuals)},
                     "visual": visual}
        if filters:
            container["filterConfig"] = {"filters": filters}
        self.visuals.append(container)
        return name

    def text(self, key, pos, paragraphs, size=16):
        paras = []
        for i, p in enumerate(paragraphs):
            style = {"fontSize": f"{size}pt"}
            if isinstance(p, tuple):
                p, extra = p
                style.update(extra)
            paras.append({"textRuns": [{"value": p, "textStyle": style}]})
        return self.add(key, "textbox", pos, objects={"general": [{"properties": {"paragraphs": paras}}]})

    def title(self, text):
        return self.text("title", (20, 15, 1880, 70), [(text, {"fontWeight": "bold"})], size=28)

    def card(self, key, pos, f, display):
        return self.add(key, "cardVisual", pos, roles={"Data": [(f, display)]})

    def slicer(self, key, pos, f, default, dropdown=True, filters=None):
        objects = {"general": [{"properties": {"filter": {"filter": in_filter(f[1], f[2], [default])}}}],
                   "selection": [{"properties": {"singleSelect": lit(True)}}]}
        if dropdown:
            objects["data"] = [{"properties": {"mode": lit("Dropdown")}}]
        return self.add(key, "slicer", pos, roles={"Values": [f]}, objects=objects, filters=filters)

    def no_filter(self, source, target):
        self.interactions.append({"source": source, "target": target, "type": "NoFilter"})

    def files(self):
        page = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
                "name": self.name, "displayName": self.display, "displayOption": "FitToPage",
                "height": 1080, "width": 1920}
        if self.interactions:
            page["visualInteractions"] = self.interactions
        out = {f"pages/{self.name}/page.json": page}
        for v in self.visuals:
            out[f"pages/{self.name}/visuals/{v['name']}/visual.json"] = v
        return out


def pages():
    S3 = "S3 Achievable + cull all empties"
    out = []

    # 1. Overview
    p = Page("overview", "Overview")
    p.title("Northern beef herd efficiency: what changes when unproductive breeders are reduced")
    sl = p.add("slicer", "advancedSlicerVisual", (20, 95, 1880, 160), roles={"Values": [C("fact_scenario", "scenario")]},
               objects={"general": [{"properties": {"filter": {"filter": in_filter("fact_scenario", "scenario", [S3])}}}]})
    cards = [("lw", M("fact_scenario", "LW per AE"), "Liveweight produced (kg per AE)"),
             ("gm", M("fact_scenario", "GM per AE vs Baseline"), "Gross margin change per AE vs S0"),
             ("int", M("fact_scenario", "Intensity"), "Emissions intensity, all on-farm sources (kg CO2e per kg LW)"),
             ("intpct", M("fact_scenario", "Intensity vs Baseline %"), "Intensity change vs S0"),
             ("tot", M("fact_scenario", "Emission t CO2e"), "Total emissions, all on-farm sources (t CO2e a year)"),
             ("totpct", M("fact_scenario", "Emissions vs Baseline %"), "Total emissions change vs S0")]
    for i, (k, f, d) in enumerate(cards):
        p.card(k, (20 + i * 315, 270, 300, 180), f, d)
    bar = p.add("bar", "clusteredBarChart", (20, 470, 920, 480),
                roles={"Category": [C("dim_scenario", "scenario_name")],
                       "Y": [(M("fact_scenario", "Intensity"), "Emissions intensity (kg CO2e per kg LW)")]},
                title="Emissions intensity by scenario, all on-farm sources (kg CO2e per kg liveweight)",
                sort=(C("dim_scenario", "scenario_name"), "Ascending"))
    p.no_filter(sl, bar)
    p.add("waterfall", "waterfallChart", (960, 470, 940, 480),
          roles={"Category": [C("fact_waterfall", "step")],
                 "Y": [(M("fact_waterfall", "Waterfall change"), "Change in intensity (kg CO2e per kg LW)")]},
          title="Where the fall in intensity from S0 to S3 comes from (kg CO2e per kg liveweight)",
          filters=[cat_filter("waterfallmetric", "fact_waterfall", "metric_key", ["intensity_kgco2e_per_kglw"])],
          sort=(C("fact_waterfall", "step"), "Ascending"))
    p.text("note", (20, 965, 1880, 100), [
        "Select a scenario above: the cards compare it with S0, the Northern Downs median baseline. The two charts show fixed "
        "comparisons and do not change with the selection. Carrying capacity is 50,000 AE in every scenario.",
        (NOTE, {"fontStyle": "italic"})])
    out.append(p)

    # 2. Interventions
    p = Page("interventions", "Interventions")
    p.title("Ten interventions: which ones pay and cut emissions")
    p.add("scatter", "scatterChart", (20, 100, 1100, 600),
          roles={"Category": [C("fact_interventions", "intervention")],
                 "Series": [C("fact_interventions", "case_type")],
                 "X": [(M("fact_interventions", "Avoided t CO2e a year"), "Avoided t CO2e a year (annualised)")],
                 "Y": [(M("fact_interventions", "Annualised NPV"), "Annualised NPV ($ a year)")]},
          title="Annualised NPV against emissions avoided, 30 years at 5%")
    p.card("winwin", (1140, 100, 370, 180), M("fact_interventions", "Win-win cases"), "Cases that pay and cut emissions")
    p.card("cases", (1530, 100, 370, 180), M("fact_interventions", "Intervention cases"), "Cases tested")
    p.text("read", (1140, 300, 760, 400), [
        ("How to read the chart", {"fontWeight": "bold"}),
        "Top right: the change pays and avoids emissions. Bottom left: it costs money and does not cut emissions.",
        "Avoided emissions follow the herd management method: S0 intensity times the case's liveweight, less its emissions.",
        "Base cases use published costs; sensitivity and reference-cost cases test a different response or cost."], size=14)
    p.add("table", "tableEx", (20, 720, 1880, 240),
          roles={"Values": [(C("fact_interventions", "intervention"), "Intervention"),
                            (C("fact_interventions", "case_type"), "Case"),
                            (C("fact_interventions", "annualised_npv"), "Annualised NPV ($)"),
                            (C("fact_interventions", "payback_year"), "Payback year"),
                            (C("fact_interventions", "peak_deficit"), "Peak deficit ($)"),
                            (C("fact_interventions", "peak_deficit_year"), "Peak deficit year"),
                            (C("fact_interventions", "break_even_per_female_yr"), "Break-even ($ per female a year)"),
                            (C("fact_interventions", "annualised_avoided_t"), "Avoided t CO2e a year"),
                            (C("fact_interventions", "cost_per_t"), "Cost per t CO2e ($)")]},
          title="Payback, cash deficit and break-even by intervention",
          sort=(C("fact_interventions", "annualised_npv"), "Descending"))
    p.text("note", (20, 970, 1880, 90), [
        "Blank payback: cumulative cash never returns above zero within 30 years. Blank break-even: the case already has a cost.",
        (NOTE, {"fontStyle": "italic"})], size=14)
    out.append(p)

    # 3. MACC
    p = Page("macc", "Abatement cost")
    p.title("Abatement cost per tonne of CO2e against the carbon price")
    heifers = "Feed first-calf heifers before calving"
    p.add("macc", "lineClusteredColumnComboChart", (20, 100, 1240, 560),
          roles={"Category": [C("fact_macc", "intervention")],
                 "Y": [(M("fact_macc", "Cost per t CO2e"), "Cost per t CO2e ($)")],
                 "Y2": [(M("fact_macc", "Carbon price"), "ACCU reference price ($ per t)")]},
          title="Cost per t CO2e avoided, cheapest first; line is the $37.75 ACCU reference price",
          filters=[cat_filter("maccheifers", "fact_macc", "intervention", [heifers], negate=True)],
          sort=(C("fact_macc", "intervention"), "Ascending"))
    p.card("below", (1280, 100, 300, 180), M("fact_macc", "Cases below carbon price"), "Cases cheaper than the carbon price")
    p.card("price", (1600, 100, 300, 180), M("fact_macc", "Carbon price"), "ACCU reference price ($ per t)")
    p.text("read", (1280, 300, 620, 360), [
        ("How to read the chart", {"fontWeight": "bold"}),
        "A negative cost means the change makes money while it cuts emissions.",
        f"{heifers} costs about $6,000 per t for under 100 t a year, so it is left off the chart to keep the scale readable.",
        "The variants of one intervention are alternatives: do not add their tonnes together."], size=14)
    p.add("tonnes", "clusteredBarChart", (20, 680, 1880, 280),
          roles={"Category": [C("fact_macc", "intervention")],
                 "Y": [(M("fact_macc", "MACC avoided t a year"), "Avoided t CO2e a year")]},
          title="Emissions avoided a year by intervention (t CO2e, annualised)",
          sort=(C("fact_macc", "intervention"), "Ascending"))
    p.text("note", (20, 970, 1880, 90), [(NOTE, {"fontStyle": "italic"})], size=14)
    out.append(p)

    # 4. 30-year projection
    p = Page("dynamic", "30-year projection")
    p.title("Thirty years: how the change pays while the herd adjusts")
    line = p.add("path", "lineChart", (20, 100, 1100, 440),
                 roles={"Category": [C("fact_dynamic_path", "year")],
                        "Series": [C("fact_dynamic_path", "scenario")],
                        "Y": [(M("fact_dynamic_path", "Cumulative net cash"), "Cumulative change in net cash, 5% interest ($)")]},
                 title="Cumulative change in net cash against S0, with 5% interest ($)",
                 sort=(C("fact_dynamic_path", "year"), "Ascending"))
    sl = p.slicer("scenario", (1140, 100, 760, 90), C("dim_scenario", "scenario_code"), "S3",
                  filters=[cat_filter("onlyphased", "dim_scenario", "scenario_code", ["S1", "S2", "S3"])])
    p.no_filter(sl, line)
    for i, (k, f, d) in enumerate([("npv", M("fact_dynamic_appraisal", "Dynamic NPV"), "NPV over 30 years ($)"),
                                   ("ann", M("fact_dynamic_appraisal", "Dynamic annualised NPV"), "Annualised NPV ($ a year)"),
                                   ("kept", M("fact_dynamic_appraisal", "Share of steady-state value kept"), "Share of full value kept while phasing in"),
                                   ("payback", M("fact_dynamic_appraisal", "Payback"), "Payback"),
                                   ("deficit", M("fact_dynamic_appraisal", "Peak cash deficit"), "Peak cash deficit ($)")]):
        p.card(k, (1140 + (i % 2) * 390, 200 + (i // 2) * 115, 370, 105), f, d)
    sl2 = p.slicer("intervention", (1530, 430, 370, 105), C("fact_intervention_years", "intervention"),
                   "Phosphorus supplement, deficient-country response")
    p.add("intyears", "lineClusteredColumnComboChart", (20, 560, 1880, 400),
          roles={"Category": [C("fact_intervention_years", "year")],
                 "Y": [(M("fact_intervention_years", "Intervention net cash change"), "Change in net cash ($)")],
                 "Y2": [(M("fact_intervention_years", "Intervention cumulative net cash"), "Cumulative, 5% interest ($)")]},
          title="Selected intervention by year: change in net cash (columns) and cumulative position (line)",
          sort=(C("fact_intervention_years", "year"), "Ascending"))
    p.text("note", (20, 970, 1880, 90), [
        "Pick a scenario for the cards and an intervention for the lower chart. The year-by-year engine phases each change in "
        "and keeps the herd self-replacing.", (NOTE, {"fontStyle": "italic"})], size=14)
    out.append(p)
    _ = sl2

    # 5. Emissions
    p = Page("emissions", "Emissions")
    p.title("Emissions: where they come from and how they compare")
    p.add("scope", "columnChart", (20, 100, 920, 500),
          roles={"Category": [C("dim_scenario", "scenario_code")],
                 "Series": [C("fact_emissions_scope", "source_label")],
                 "Y": [(M("fact_emissions_scope", "Emissions by source t CO2e"), "t CO2e a year")]},
          title="Emissions by source and scenario (t CO2e a year, AR5)",
          filters=[cat_filter("gwpar5", "fact_emissions_scope", "gwp_set", ["AR5"])],
          sort=(C("dim_scenario", "scenario_code"), "Ascending"))
    p.add("enteric", "cardVisual", (960, 100, 300, 150),
          roles={"Data": [(M("fact_emissions_scope", "Enteric share"), "Enteric methane share of S0 emissions")]},
          filters=[cat_filter("gwpar5b", "fact_emissions_scope", "gwp_set", ["AR5"]),
                   cat_filter("s0only", "dim_scenario", "scenario_code", ["S0"])])
    capf = [cat_filter("captotal", "fact_emissions_cap", "scope", ["total"]),
            cat_filter("s3only", "dim_scenario", "scenario_code", ["S3"])]
    p.add("kept", "cardVisual", (1280, 100, 300, 150),
          roles={"Data": [(M("fact_emissions_cap", "Gain kept under cap"), "S3 gain kept with emissions held at S0")]},
          filters=capf)
    p.add("aecut", "cardVisual", (1600, 100, 300, 150),
          roles={"Data": [(M("fact_emissions_cap", "AE given up under cap"), "AE given up to hold emissions at S0, S3")]},
          filters=[dict(f, name=f["name"] + "b") for f in capf])
    p.add("bench", "clusteredBarChart", (960, 270, 940, 330),
          roles={"Category": [C("fact_benchmark", "benchmark_label")],
                 "Y": [(M("fact_benchmark", "Published intensity"), "Published"),
                       (M("fact_benchmark", "Model S0 intensity"), "This model, S0, same basis")]},
          title="Published emissions intensity against this model on the same basis")
    p.add("herd", "clusteredColumnChart", (20, 620, 1880, 340),
          roles={"Category": [C("fact_herd_class", "class_label")],
                 "Series": [C("dim_scenario", "scenario_code")],
                 "Y": [(M("fact_herd_class", "Enteric t CO2e by class"), "t CO2e a year")]},
          title="Enteric methane by animal class, S0 and S3 (t CO2e a year)",
          filters=[cat_filter("s0s3", "dim_scenario", "scenario_code", ["S0", "S3"])],
          sort=(C("fact_herd_class", "class_label"), "Ascending"))
    p.text("note", (20, 970, 1880, 90), [
        "Benchmarks use different methods and boundaries; each row compares the model on that study's basis (GWP set, scope, "
        "live export). The class chart is enteric methane only.", (NOTE, {"fontStyle": "italic"})], size=14)
    out.append(p)

    # 6. Checks
    p = Page("checks", "Checks")
    p.title("Checks: published results, sensitivity and carbon value")
    p.add("valid", "clusteredBarChart", (20, 100, 1100, 520),
          roles={"Category": [C("fact_intervention_validation", "case")],
                 "Y": [(M("fact_intervention_validation", "Model annualised NPV"), "This model"),
                       (M("fact_intervention_validation", "Published annualised NPV"), "Published")]},
          title="Katherine interventions: annualised NPV, this model against the published study ($ a year)")
    p.card("sign", (1140, 100, 370, 160), M("fact_intervention_validation", "Same sign cases"), "Cases with the same sign")
    p.card("rank", (1530, 100, 370, 160), M("fact_intervention_validation", "Same rank cases"), "Cases with the same rank")
    p.add("repro", "tableEx", (1140, 280, 760, 340),
          roles={"Values": [(C("fact_dynamic_reproduction", "case"), "Northern Gulf case"),
                            (C("fact_dynamic_reproduction", "model_annualised_npv"), "Model ($ a year)"),
                            (C("fact_dynamic_reproduction", "published_annualised_npv"), "Published ($ a year)"),
                            (C("fact_dynamic_reproduction", "annualised_gap"), "Gap ($)")]},
          title="Northern Gulf published cases reproduced (Tables 80 and 82)")
    p.add("tornado", "clusteredBarChart", (20, 640, 1100, 320),
          roles={"Category": [C("fact_sensitivity", "parameter")],
                 "Series": [C("fact_sensitivity", "level")],
                 "Y": [(M("fact_sensitivity", "Change from base GM gain per AE"), "Change from the base gain ($ per AE)")]},
          title="S3 gross margin gain per AE: change when one assumption moves to its low or high value",
          filters=[cat_filter("excludebase", "fact_sensitivity", "level", ["base"], negate=True)])
    p.add("carbon", "lineChart", (1140, 640, 760, 320),
          roles={"Category": [C("fact_carbon", "accu_price")],
                 "Y": [(M("fact_carbon", "Carbon value intensity basis"), "Intensity basis (illustrative)"),
                       (M("fact_carbon", "Carbon value absolute basis"), "Absolute emissions basis")]},
          title="Illustrative carbon value at different ACCU prices ($ a year)",
          sort=(C("fact_carbon", "accu_price"), "Ascending"))
    p.text("note", (20, 970, 1880, 90), [
        "The base S3 gain is $64.67 per AE. On an absolute emissions basis the carbon value is zero, because total emissions "
        "do not fall.", (NOTE, {"fontStyle": "italic"})], size=14)
    out.append(p)

    # 7. Market and survey check
    p = Page("market", "Market and survey check")
    p.title("Market and survey check: the model against market prices and the ABARES farm survey")
    p.text("mla_note", (20, 95, 1880, 80), [
        ("The two price visuals (left and top right) need local MLA data. MLA's terms allow personal use only, so no MLA data "
         "or MLA-derived figure is committed. Rebuild them with your own access: python -m herd.ingest_mla, then "
         "python -m herd.warehouse (see Data access in the README), then refresh. On a fresh clone they stay empty. "
         "Reproduced courtesy of Meat & Livestock Australia Limited - www.mla.com.au", {"fontStyle": "italic"}),
        ("The Barkly survey table below works from the committed ABARES data.", {})], size=13)
    p.add("stress", "lineChart", (20, 190, 930, 400),
          roles={"Category": [C("v_price_stress", "price_year")],
                 "Y": [(M("v_price_stress", "S3 annualised NPV by price year"),
                        "S3 change in annualised NPV from S0 ($ a year)")]},
          title="S3 gain at each year's real steer price level, 30-year engine (local MLA data; changes from S0)",
          sort=(C("v_price_stress", "price_year"), "Ascending"))
    p.add("ratios", "tableEx", (970, 190, 930, 400),
          roles={"Values": [(C("v_price_annual", "year"), "Year"),
                            (C("v_price_annual", "full_year"), "Full year"),
                            (C("v_price_annual", "heifer_over_steer_weighted"), "Heifer / steer (weighted)"),
                            (C("v_price_annual", "f02"), "Model F02"),
                            (C("v_price_annual", "cow_over_steer_weighted"), "Cull cow / steer (weighted)"),
                            (C("v_price_annual", "f03"), "Model F03"),
                            (C("v_price_annual", "low_volume_days"), "Low-volume days")]},
          title="Annual price ratios from MLA national indicators against the model's F02 and F03 (local MLA data)",
          sort=(C("v_price_annual", "year"), "Ascending"))
    measure = "Beef cattle receipts per head sold"
    p.slicer("measure", (20, 610, 930, 60), C("v_barkly_benchmark", "measure"), measure)
    p.add("barkly", "tableEx", (20, 680, 1880, 280),
          roles={"Values": [(C("v_barkly_benchmark", "year"), "Year"),
                            (C("v_barkly_benchmark", "survey_value"), "Survey (NT Barkly Tablelands, nominal)"),
                            (C("v_barkly_benchmark", "survey_value_real"), "Survey (dollars of latest full CPI year)"),
                            (C("v_barkly_benchmark", "rse_pct"), "RSE (%, worst component)"),
                            (C("v_barkly_benchmark", "rse_flag"), "Reliability"),
                            (C("v_barkly_benchmark", "sample_size"), "Farms in sample"),
                            (C("v_barkly_benchmark", "model_s0"), "Model S0"),
                            (C("v_barkly_benchmark", "model_s3"), "Model S3"),
                            (C("v_barkly_benchmark", "model_s3_minus_s0"), "Model S3 minus S0")]},
          title="ABARES Barkly survey beside the model, 2016 to latest (survey: real published statistics; model: modelled data)",
          sort=(C("v_barkly_benchmark", "year"), "Ascending"))
    p.text("note", (20, 970, 1880, 90), [
        "Survey values are per-farm means over a small sample, flagged by relative standard error (25% or less reliable, "
        "above 25% to 50% use with caution, above 50% unreliable). ABARES total cash costs include labour, fuel, repairs and "
        "interest; the model's direct costs do not, and gross margin is not farm profit. National saleyard indicators are "
        "mostly eastern saleyards and differ from Barkly live export prices. Source: ABARES Farm Data Portal, CC BY 4.0.",
        (NOTE, {"fontStyle": "italic"})], size=13)
    out.append(p)
    return out


def report():
    files = {}
    files["definition.pbir"] = json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{SM}"}}}, indent=2)
    files[".platform"] = platform("Report")
    d = "definition/"
    files[d + "version.json"] = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
                                 "version": "2.0.0"}
    files[d + "report.json"] = json.loads(REPORT_JSON)
    pg = pages()
    files[d + "pages/pages.json"] = {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.name for p in pg], "activePageName": pg[0].name}
    for p in pg:
        for k, v in p.files().items():
            files[d + k] = v
    return files


def write(base, files):
    for rel, content in files.items():
        path = base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        text = content if isinstance(content, str) else json.dumps(content, indent=2)
        path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")


def build(out=OUT):
    for d in (out / SM / "definition", out / RP / "definition"):
        if d.exists():
            shutil.rmtree(d)
    write(out / SM, semantic_model())
    write(out / RP, report())
    (out / f"{NAME}.pbip").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0", "artifacts": [{"report": {"path": RP}}], "settings": {"enableAutoRecovery": True}},
        indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    build()
    print(f"wrote powerbi/{NAME}.pbip, {SM}/ and {RP}/")
