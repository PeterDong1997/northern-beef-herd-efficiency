"""Build model/herd_efficiency_model.xlsx: the herd model as live Excel formulas.

Run: .venv/bin/python -m herd.workbook

All figures are modelled data for a representative enterprise. Every result in
the workbook is an Excel formula, with two exceptions that are labelled as such:
the Python reference values on the Checks sheet, which exist to be compared with,
and the Year by year and Interventions sheets, which hold values written by the
year-by-year engine (src/herd/dynamic.py, src/herd/interventions.py) because a
30-year cohort projection is not practical as live formulas.
Register IDs used here: M, H, F, E (model), T01 to T04 (stress test),
K01 to K06 (cost items) and X01 (check tolerance).
"""
import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

from herd import dynamic, econ, interventions, practice, stress
from herd import emissions as em
from herd.decompose import decompose
from herd.model import ACHIEVABLE, BASE, DCCEEW_CLASSES, LWG, SCENARIOS, W, run

OUT = Path(__file__).resolve().parents[2] / "model" / "herd_efficiency_model.xlsx"
BANNER = ("SIMULATED / REPRESENTATIVE DATA: modelled for a representative Barkly breeding "
          "station. It does not describe any real business's performance.")
TOLERANCE = 0.001   # X01
CODES = [s.name.split()[0] for s in SCENARIOS]          # S0 S1 S2 S3 NF
SEASONS = ["spring", "summer", "autumn", "winter"]
CLASSES = list(DCCEEW_CLASSES)   # bull_gt1, cow_lt1, cow_1_2, cow_2_3, cow_gt3, steer_lt1, steer_1_2
CLASS_LABEL = {
    "bull_gt1": "Bulls over 1 year", "cow_lt1": "Female weaners (under 1)",
    "cow_1_2": "Females 1 to 2 years", "cow_2_3": "Cows 2 to 3 years",
    "cow_gt3": "Cows over 3 years", "steer_lt1": "Male weaners (under 1)",
    "steer_1_2": "Steers 1 to 2 years",
}
SHEET_ORDER = ["Summary", "Inputs", "Model", "Scenarios", "Emissions", "Economics", "Year by year", "Interventions",
               "Costs", "Stress test", "Checks", "Practice data"]
MAX_AGE = 12        # cohort rows run from age 2 to 12; cull age is limited to 3 to 12

# ---------------------------------------------------------------- styles
FONT = "Arial"
F_BASE = Font(name=FONT, size=10)
F_BOLD = Font(name=FONT, size=10, bold=True)
F_INPUT = Font(name=FONT, size=10, color="0000FF")
F_HDR = Font(name=FONT, size=10, bold=True, color="FFFFFF")
F_TITLE = Font(name=FONT, size=14, bold=True)
F_NOTE = Font(name=FONT, size=9, italic=True, color="555555")
F_BANNER = Font(name=FONT, size=9, bold=True, color="9C0006")
FILL_INPUT = PatternFill("solid", fgColor="FFF2CC")
FILL_HDR = PatternFill("solid", fgColor="2F5D50")
FILL_SUB = PatternFill("solid", fgColor="DDEBE5")
FILL_BANNER = PatternFill("solid", fgColor="FFE7E7")
WRAP = Alignment(wrap_text=True, vertical="top")

PCT, NUM0, NUM1, NUM2, NUM3 = "0.0%", "#,##0", "#,##0.0", "#,##0.00", "0.000"
MONEY = "$#,##0.00;-$#,##0.00"
DELTA_MONEY = "+$#,##0.00;-$#,##0.00;$0.00"
DELTA_NUM = "+#,##0.0;-#,##0.0;0.0"
DELTA_PCT = "+0.0%;-0.0%;0.0%"


def signed_text(ref, digits="0.00", money=True):
    """Formula text for a signed number: +$1.23 or -$1.23, or n/a when the cell is text."""
    sym = '"$"&' if money else ""
    return f'IF(ISNUMBER({ref}),IF({ref}<0,"-","+")&{sym}TEXT(ABS({ref}),"{digits}"),"n/a")'


def put(ws, ref, value, font=F_BASE, fmt=None, fill=None, align=None):
    cell = ws[ref]
    cell.value = value
    cell.font = font
    if fmt:
        cell.number_format = fmt
    if fill:
        cell.fill = fill
    if align:
        cell.alignment = align
    return cell


def inp(ws, ref, value, fmt=None):
    """An input cell: blue text on a yellow fill, the same on every sheet."""
    return put(ws, ref, value, F_INPUT, fmt, FILL_INPUT)


def header(ws, row, labels, first_col=1):
    for i, text in enumerate(labels):
        put(ws, f"{L(first_col + i)}{row}", text, F_HDR, fill=FILL_HDR,
            align=Alignment(wrap_text=True, vertical="center"))


def section(ws, row, text, last_col=9):
    for c in range(1, last_col + 1):
        ws.cell(row=row, column=c).fill = FILL_SUB
    put(ws, f"A{row}", text, F_BOLD, fill=FILL_SUB)


def banner(ws, title, note=None, last_col=9):
    put(ws, "A1", BANNER, F_BANNER, fill=FILL_BANNER)
    for c in range(2, last_col + 1):
        ws.cell(row=1, column=c).fill = FILL_BANNER
    put(ws, "A2", title, F_TITLE)
    if note:
        put(ws, "A3", note, F_NOTE)


def widths(ws, spec):
    for col, w in spec.items():
        ws.column_dimensions[col].width = w


def name(wb, label, ws, ref):
    """Define a workbook-level name for a block of cells."""
    absolute = re.sub(r"([A-Z]+)(\d+)", r"$\1$\2", ref)
    wb.defined_names[label] = DefinedName(label, attr_text=f"'{ws.title}'!{absolute}")


def validate(ws, ref, kind, lo=None, hi=None, message="", allow_blank=False, items=None):
    if kind == "list":
        dv = DataValidation(type="list", formula1=items, allow_blank=allow_blank)
    else:
        dv = DataValidation(type=kind, operator="between", formula1=str(lo), formula2=str(hi),
                            allow_blank=allow_blank)
    dv.showErrorMessage = True
    dv.errorStyle = "stop"
    dv.errorTitle = "Value not allowed"
    dv.error = message or "This value is outside the allowed range."
    ws.add_data_validation(dv)
    dv.add(ref)


# ---------------------------------------------------------------- Inputs
SINGLE = [
    # (key, name, ID, label, unit, value, fmt, (kind, lo, hi, message), source, status)
    ("mort_youngstock", "Youngstock_Mort", "M01", "Annual mortality, weaners and yearlings", "fraction per year", BASE.mort_youngstock, PCT, ("decimal", 0, 1, "Enter a rate between 0% and 100%."), "No direct source yet. Register: sensitivity tested at 1% and 6%", "Assumption"),
    ("cull_age", "Cull_Age", "M03", "Age after which all remaining cows are sold", "years", BASE.cull_age, "0", ("whole", 3, MAX_AGE, "Enter a whole number of years from 3 to 12."), "Modeller's choice. Sensitivity tested at 9 and 12", "Assumption"),
    ("bull_ratio", "Bull_Ratio", "M04", "Bulls per cow joined", "ratio", BASE.bull_ratio, PCT, ("decimal", 0, 0.2, "Enter a ratio from 0% to 20%."), "Common northern practice; no direct source yet. Sensitivity tested at 4%", "Assumption"),
    ("bull_replace", "Bull_Replace", "M05", "Share of bulls replaced each year", "fraction per year", BASE.bull_replace, PCT, ("decimal", 0, 1, "Enter a rate between 0% and 100%."), "No direct source yet", "Assumption"),
    ("total_ae", "Total_AE", "M06", "Fixed carrying capacity of the station", "AE", BASE.total_ae, NUM0, ("decimal", 1, 10_000_000, "Enter a positive number of adult equivalents."), "Chosen to represent a large Barkly breeding station", "Assumption"),
    ("w_steer", "W_Steer", "M07", "Sale weight, steers", "kg", BASE.w_steer, NUM0, ("decimal", 100, 1000, "Enter a liveweight from 100 to 1,000 kg."), "Rounded from DCCEEW Barkly default liveweights [S2] Table A.1.2.2", "Derived"),
    ("w_heifer", "W_Heifer", "M07", "Sale weight, surplus heifers", "kg", BASE.w_heifer, NUM0, ("decimal", 100, 1000, "Enter a liveweight from 100 to 1,000 kg."), "As above", "Derived"),
    ("w_cull", "W_Cull", "M07", "Sale weight, cull cows", "kg", BASE.w_cull, NUM0, ("decimal", 100, 1000, "Enter a liveweight from 100 to 1,000 kg."), "As above", "Derived"),
    ("w_bull_buy", "W_Bull_Buy", "M07", "Purchase weight, bulls", "kg", BASE.w_bull_buy, NUM0, ("decimal", 100, 1200, "Enter a liveweight from 100 to 1,200 kg."), "As above", "Derived"),
    ("ae_ref", "AE_Ref_Weight", "M09", "Reference weight for one adult equivalent", "kg", 450, NUM0, ("decimal", 100, 1000, "Enter a liveweight from 100 to 1,000 kg."), "One AE is a 450 kg steer at maintenance [S7]", "Assumption"),
    ("ae_exp", "AE_Exponent", "M09", "Exponent in AE = (mean weight / reference)^exponent", "number", 0.75, NUM2, ("decimal", 0.1, 2, "Enter an exponent from 0.1 to 2."), "Simplification, see register M09", "Assumption"),
    ("calving", "Calving_Season", "M10", "Calving season", "season", "summer", None, ("list", None, None, "Choose a season from the list."), "Wet-season calving, model choice", "Assumption"),
    ("after", "After_Season", "M10", "Season after calving", "season", "autumn", None, ("list", None, None, "Choose a season from the list."), "Model choice", "Assumption"),
    ("p_steer", "Steer_Price", "F01", "Steer price", "$ per kg liveweight", BASE.p_steer, MONEY, ("decimal", 0.5, 20, "Enter a price from $0.50 to $20 per kg."), "Set below Darwin live export prices; freight not deducted. Sensitivity tested at 3.20 and 4.80", "Derived"),
    ("heifer_ratio", "Heifer_Ratio", "F02", "Heifer price as a ratio of steer price", "ratio", BASE.heifer_ratio, NUM2, ("decimal", 0, 1.5, "Enter a ratio from 0 to 1.5."), "MLA cost of production case study [S6] Table 4", "Derived"),
    ("cull_ratio", "Cull_Ratio", "F03", "Cull cow price as a ratio of steer price", "ratio", BASE.cull_ratio, NUM2, ("decimal", 0, 1.5, "Enter a ratio from 0 to 1.5."), "[S6] Table 4. Sensitivity tested at 0.50 and 0.70", "Derived"),
    ("bull_price", "Bull_Price", "F04", "Purchased bull price", "$ per head", BASE.bull_price, NUM0, ("decimal", 0, 100_000, "Enter a price from $0 to $100,000."), "No current source", "Assumption"),
    ("cost_per_head", "Cost_Per_Head", "F05", "Direct cattle costs", "$ per head on hand per year", BASE.cost_per_head, NUM0, ("decimal", 0, 1000, "Enter a cost from $0 to $1,000."), "[S6], dated; likely too low. Sensitivity tested at 45 and 120", "Derived"),
    ("ch4", "CH4_Factor", "E01", "Methane per kg dry matter intake", "g CH4 per kg DMI", 20.7, NUM1, ("decimal", 1, 100, "Enter a factor from 1 to 100."), "DCCEEW [S3] eq. 3.2.1.1(2)", "Sourced"),
    ("a0", "DMI_A0", "E02", "Intake equation: constant", "coefficient", 1.185, "0.000000", ("decimal", -10, 10, "Enter a coefficient from -10 to 10."), "DCCEEW [S3] eq. 3.2.1.1(3)", "Sourced"),
    ("a1", "DMI_A1", "E02", "Intake equation: coefficient on W", "coefficient", 0.00454, "0.000000", ("decimal", -10, 10, "Enter a coefficient from -10 to 10."), "As above", "Sourced"),
    ("a2", "DMI_A2", "E02", "Intake equation: coefficient on W squared", "coefficient", -0.0000026, "0.0000000", ("decimal", -10, 10, "Enter a coefficient from -10 to 10."), "As above", "Sourced"),
    ("a3", "DMI_A3", "E02", "Intake equation: coefficient on liveweight gain", "coefficient", 0.315, "0.000000", ("decimal", -10, 10, "Enter a coefficient from -10 to 10."), "As above", "Sourced"),
    ("days", "Days_Per_Season", "E03", "Days per season", "days", 91.25, NUM2, ("decimal", 1, 92, "Enter 1 to 92 days."), "DCCEEW [S3] p.10", "Sourced"),
    ("fa_calving", "FA_Calving", "E06", "Lactation feed adjustment, calving season", "factor", 1.3, NUM2, ("decimal", 1, 3, "Enter a factor from 1 to 3."), "DCCEEW [S2] Table A.1.2.7, Northern Brahman cross", "Sourced"),
    ("fa_after", "FA_After", "E06", "Lactation feed adjustment, season after calving", "factor", 1.1, NUM2, ("decimal", 1, 3, "Enter a factor from 1 to 3."), "As above", "Sourced"),
    ("gwp", "GWP_CH4", "E07", "Global warming potential of methane (100-year)", "t CO2e per t CH4", 28, NUM0, ("decimal", 1, 100, "Enter a value from 1 to 100."), "IPCC AR5, used in Australian reporting [S4]", "Sourced"),
    # stress test (T) and checks (X)
    ("low_price", "Low_Price_Steer", "T01", "Low cattle price: steer price", "$ per kg liveweight", stress.LOW_PRICE_STEER, MONEY, ("decimal", 0.5, 20, "Enter a price from $0.50 to $20 per kg."), "Equals the low value tested for F01 in the register's sensitivity range. A test level, not a forecast", "Assumption"),
    ("poor_preg", "Poor_Preg_Cut", "T02", "Poor season: cut in every pregnancy rate", "fraction (percentage points)", stress.POOR_PREG_CUT, PCT, ("decimal", 0, 1, "Enter a cut between 0% and 100%."), "Test level chosen by the modeller; no source", "Assumption"),
    ("poor_mort", "Poor_Mort_Add", "T03", "Poor season: added breeder mortality", "fraction per year", stress.POOR_MORT_ADD, PCT, ("decimal", 0, 1, "Enter a rate between 0% and 100%."), "Test level chosen by the modeller; no source", "Assumption"),
    ("poor_young", "Poor_Mort_Youngstock", "T04", "Poor season: youngstock mortality", "fraction per year", stress.POOR_MORT_YOUNGSTOCK, PCT, ("decimal", 0, 1, "Enter a rate between 0% and 100%."), "Equals the high value tested for M01 in the register's sensitivity range", "Assumption"),
    ("tol", "Check_Tol", "X01", "Tolerance for Excel against Python checks", "relative difference", TOLERANCE, "0.0%", ("decimal", 0, 0.1, "Enter a tolerance from 0% to 10%."), "Brief for this workbook: within 0.1%", "Assumption"),
]
HERD = [  # field, ID, label, validation message
    ("preg_heifer", "H01", "Annual pregnancy rate, heifers"),
    ("preg_first", "H02", "Annual pregnancy rate, first-lactation cows"),
    ("preg_mature", "H03", "Annual pregnancy rate, mature and aged cows"),
    ("loss_first", "H04", "Calf loss, first calf"),
    ("loss_second", "H05", "Calf loss, second calf"),
    ("loss_mature", "H06", "Calf loss, third and later calves"),
    ("mort_young_cow", "H07", "Annual mortality, cows aged 2 to 3"),
    ("mort_mature", "H08", "Annual mortality, cows aged 4 and over"),
]
PERF_SETS = ["Baseline", "Achievable", "Northern Forest"]
SCEN_TEXT = {
    "S0": "Northern Downs median performance, half of empty cows culled",
    "S1": "S0 with all empty cows culled",
    "S2": "Achievable performance, half of empty cows culled",
    "S3": "Achievable performance, all empty cows culled",
    "NF": "Northern Forest median performance, no empty cows culled (a contrast, not a management option)",
}


def build_inputs(wb):
    ws = wb.active
    ws.title = "Inputs"
    banner(ws, "Inputs: every parameter, with its register ID",
           "Yellow cells with blue text are inputs; everything else in the workbook is a formula. "
           "Cells refuse impossible values. Sources are listed in docs/assumptions_register.md. "
           "Cost items K01 to K06 are entered on the Costs sheet.")
    widths(ws, {"A": 9, "B": 50, "C": 26, "D": 14, "E": 14, "F": 16, "G": 14, "H": 70, "I": 26})
    refs = {}

    section(ws, 5, "A. Scenario definitions (a scenario is a performance set plus a culling share)")
    header(ws, 6, ["Code", "Scenario", "Performance set", "Empty cows culled (M02)", "", "", "", "Definition", "Status"])
    for i, (code, sc) in enumerate(zip(CODES, SCENARIOS)):
        r = 7 + i
        put(ws, f"A{r}", code, F_BOLD)
        put(ws, f"B{r}", sc.name)
        perf = "Northern Forest" if code == "NF" else ("Achievable" if code in ("S2", "S3") else "Baseline")
        inp(ws, f"C{r}", perf)
        inp(ws, f"D{r}", sc.cull_empty, PCT)
        put(ws, f"H{r}", SCEN_TEXT[code])
        put(ws, f"I{r}", "Assumption (lever)")
    validate(ws, "C7:C11", "list", items='"' + ",".join(PERF_SETS) + '"', message="Choose Baseline, Achievable or Northern Forest.")
    validate(ws, "D7:D11", "decimal", 0, 1, "Enter a share between 0% and 100%.")
    name(wb, "Scen_Code", ws, "A7:A11")
    name(wb, "Scen_PerfSet", ws, "C7:C11")
    name(wb, "Scen_Cull", ws, "D7:D11")
    refs["scen_first"], refs["scen_last"] = 7, 11

    section(ws, 13, "B. Herd performance by performance set (Cash Cow, Northern Downs and Northern Forest medians)")
    header(ws, 14, ["ID", "Parameter", "Unit"] + PERF_SETS + ["", "Source", "Status"])
    nf = SCENARIOS[4]
    for i, (field, rid, label) in enumerate(HERD):
        r = 15 + i
        put(ws, f"A{r}", rid, F_BOLD)
        put(ws, f"B{r}", label)
        put(ws, f"C{r}", "fraction per year")
        inp(ws, f"D{r}", getattr(BASE, field), PCT)
        inp(ws, f"E{r}", ACHIEVABLE[field], PCT)
        inp(ws, f"F{r}", getattr(nf, field), PCT)
        put(ws, f"H{r}", "MLA Cash Cow technical synopsis [S1] Tables 6 to 13. Achievable = better quarter of producers")
        put(ws, f"I{r}", "Sourced" if i < 3 else "Derived")
    validate(ws, "D15:F22", "decimal", 0, 1, "Enter a rate between 0% and 100%.")
    name(wb, "Perf_Table", ws, "D15:F22")
    name(wb, "Perf_Sets", ws, "D14:F14")

    section(ws, 24, "C. Other parameters")
    header(ws, 25, ["ID", "Parameter", "Unit", "Value", "", "", "", "Source", "Status"])
    r = 26
    for key, nm, rid, label, unit, value, fmt, (kind, lo, hi, msg), source, status in SINGLE:
        put(ws, f"A{r}", rid, F_BOLD)
        put(ws, f"B{r}", label)
        put(ws, f"C{r}", unit)
        inp(ws, f"D{r}", value, fmt)
        put(ws, f"H{r}", source)
        put(ws, f"I{r}", status)
        if kind == "list":
            validate(ws, f"D{r}", "list", items='"' + ",".join(SEASONS) + '"', message=msg)
        else:
            validate(ws, f"D{r}", kind, lo, hi, msg)
        name(wb, nm, ws, f"D{r}")
        refs[key] = r
        r += 1

    r += 1
    section(ws, r, "D. Seasonal liveweight by class (kg), NT Barkly, DCCEEW [S2] Table A.1.2.2 (E04)")
    header(ws, r + 1, ["ID", "Class", "Code"] + [s.capitalize() for s in SEASONS] + ["Source", "Status"])
    refs["w_hdr"] = r + 1
    for i, cls in enumerate(CLASSES):
        rr = r + 2 + i
        put(ws, f"A{rr}", "E04", F_BOLD)
        put(ws, f"B{rr}", CLASS_LABEL[cls])
        put(ws, f"C{rr}", cls)
        for j, v in enumerate(W[cls]):
            inp(ws, f"{L(4 + j)}{rr}", v, NUM0)
        put(ws, f"H{rr}", "DCCEEW Methodological Guidance Appendix A [S2]")
        put(ws, f"I{rr}", "Sourced")
    refs["w_first"] = r + 2
    validate(ws, f"D{r + 2}:G{r + 8}", "decimal", 50, 1200, "Enter a liveweight from 50 to 1,200 kg.")
    r += 10
    section(ws, r, "E. Seasonal liveweight gain by class (kg per head per day), DCCEEW [S2] Table A.1.2.4 (E05)")
    header(ws, r + 1, ["ID", "Class", "Code"] + [s.capitalize() for s in SEASONS] + ["Source", "Status"])
    for i, cls in enumerate(CLASSES):
        rr = r + 2 + i
        put(ws, f"A{rr}", "E05", F_BOLD)
        put(ws, f"B{rr}", CLASS_LABEL[cls])
        put(ws, f"C{rr}", cls)
        for j, v in enumerate(LWG[cls]):
            inp(ws, f"{L(4 + j)}{rr}", v, "0.00")
        put(ws, f"H{rr}", "DCCEEW [S2]. Unit treated as kg per head per day (register E05)")
        put(ws, f"I{rr}", "Sourced (unit ambiguity noted)")
    refs["lwg_first"] = r + 2
    validate(ws, f"D{r + 2}:G{r + 8}", "decimal", -3, 3, "Enter a gain from -3 to 3 kg per day.")
    refs.update(build_inputs_stage1(wb, ws, r + 10))
    ws.freeze_panes = "C5"
    return refs


# ---------------------------------------------------------------- Model
CASES = [("S0", "Normal"), ("S1", "Normal"), ("S2", "Normal"), ("S3", "Normal"), ("NF", "Normal"),
         ("S0", "Low price"), ("CHOSEN", "Low price"), ("S0", "Poor season"), ("CHOSEN", "Poor season")]
FIRST_COL = 3                       # column C
CASE_COLS = [L(FIRST_COL + i) for i in range(len(CASES))]
BASE_COLS = CASE_COLS[:5]           # C to G: the five scenarios
PARAMS = ["preg_heifer", "preg_first", "preg_mature", "loss_first", "loss_second", "loss_mature",
          "mort_young_cow", "mort_mature", "cull_empty", "mort_youngstock", "cull_age", "bull_ratio",
          "bull_replace", "total_ae", "w_steer", "w_heifer", "w_cull", "w_bull_buy", "p_steer",
          "heifer_ratio", "cull_ratio", "bull_price", "cost_per_head"]
PARAM_LABEL = {
    "preg_heifer": ("Pregnancy rate, heifers (H01)", PCT), "preg_first": ("Pregnancy rate, first-lactation (H02)", PCT),
    "preg_mature": ("Pregnancy rate, mature (H03)", PCT), "loss_first": ("Calf loss, first calf (H04)", PCT),
    "loss_second": ("Calf loss, second calf (H05)", PCT), "loss_mature": ("Calf loss, later calves (H06)", PCT),
    "mort_young_cow": ("Mortality, cows 2 to 3 (H07)", PCT), "mort_mature": ("Mortality, cows 4 and over (H08)", PCT),
    "cull_empty": ("Empty cows culled (M02)", PCT), "mort_youngstock": ("Youngstock mortality (M01)", PCT),
    "cull_age": ("Cull age (M03)", "0"), "bull_ratio": ("Bulls per cow joined (M04)", PCT),
    "bull_replace": ("Bulls replaced per year (M05)", PCT), "total_ae": ("Carrying capacity, AE (M06)", NUM0),
    "w_steer": ("Steer sale weight, kg (M07)", NUM0), "w_heifer": ("Heifer sale weight, kg (M07)", NUM0),
    "w_cull": ("Cull cow sale weight, kg (M07)", NUM0), "w_bull_buy": ("Bull purchase weight, kg (M07)", NUM0),
    "p_steer": ("Steer price, $/kg (F01; T01 in Low price)", MONEY), "heifer_ratio": ("Heifer price ratio (F02)", NUM2),
    "cull_ratio": ("Cull cow price ratio (F03)", NUM2), "bull_price": ("Bull price, $/head (F04)", NUM0),
    "cost_per_head": ("Direct cost, $/head (F05)", NUM0),
}
NAMED = {"cull_age": "Cull_Age", "bull_ratio": "Bull_Ratio", "bull_replace": "Bull_Replace", "total_ae": "Total_AE",
         "w_steer": "W_Steer", "w_heifer": "W_Heifer", "w_cull": "W_Cull", "w_bull_buy": "W_Bull_Buy",
         "heifer_ratio": "Heifer_Ratio", "cull_ratio": "Cull_Ratio", "bull_price": "Bull_Price",
         "cost_per_head": "Cost_Per_Head"}
HERD_INDEX = {f: i + 1 for i, (f, _, _) in enumerate(HERD)}
COHORT_BLOCKS = ["n", "alive", "wean", "lact", "empt", "cull", "sold"]
COHORT_TITLE = {
    "n": "Cows at the start of the year, per 1 heifer joined at age 2",
    "alive": "Cows alive after mortality",
    "wean": "Calves weaned",
    "lact": "Calves weaned per cow at the start of the year (lactating share)",
    "empt": "Empty cows at pregnancy test (not counted at cull age)",
    "cull": "Empty cows culled at the test",
    "sold": "Cows sold (empties culled, plus all cows at cull age)",
}
# Results block: Python run() key -> (label, number format, count?)
RESULTS = [
    ("breeders_joined", "Breeders joined (head)", NUM0, True),
    ("total_head", "Total head on hand", NUM0, True),
    ("weaners", "Calves weaned (head)", NUM0, True),
    ("weaning_rate", "Weaning rate (weaners per breeder joined)", PCT, False),
    ("breeder_deaths", "Breeder deaths (head)", NUM0, True),
    ("youngstock_deaths", "Youngstock deaths (head)", NUM0, True),
    ("steers_sold", "Steers sold (head)", NUM0, True),
    ("surplus_heifers_sold", "Surplus heifers sold (head)", NUM0, True),
    ("cull_cows_sold", "Cull cows sold (head)", NUM0, True),
    ("lw_produced_t", "Liveweight produced (t)", NUM1, False),
    ("kg_lw_per_ae", "Liveweight produced per AE (kg)", NUM1, False),
    ("t_co2e_all", "Total emissions, all on-farm sources (t CO2e)", NUM0, False),
    ("intensity_all", "Emissions intensity, all on-farm sources (kg CO2e per kg liveweight)", NUM2, False),
    ("t_ch4", "Of which enteric methane (t CH4)", NUM1, False),
    ("t_co2e", "Of which enteric methane (t CO2e)", NUM0, False),
    ("intensity_kgco2e_per_kglw", "Emissions intensity, enteric methane only (kg CO2e per kg liveweight)", NUM2, False),
    ("revenue", "Revenue ($)", NUM0, False),
    ("direct_costs", "Direct costs ($)", NUM0, False),
    ("gross_margin", "Gross margin ($)", NUM0, False),
    ("gm_per_ae", "Gross margin per AE ($)", MONEY, False),
    ("empty_cows_tested", "Empty cows tested (head)", NUM0, True),
    ("empty_cows_culled", "Empty cows culled (head)", NUM0, True),
]


def build_model(wb, inp_refs):
    ws = wb.create_sheet("Model")
    banner(ws, "Model: one column per case, read down each column",
           "Block order follows src/herd/model.py: case set-up, class tables, cohort, herd structure, "
           "emissions, gross margin, results. Columns H to K are the stress-test cases (rows 6 and 7 say how).",
           last_col=11)
    widths(ws, {"A": 58, "B": 12, **{c: 14 for c in CASE_COLS}})
    R = {}

    def row(key, label, unit, fn, fmt, r):
        R[key] = r
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", unit, F_NOTE)
        for c in CASE_COLS:
            put(ws, f"{c}{r}", fn(c), fmt=fmt)

    # --- Block 1: case set-up and parameters
    section(ws, 4, "1. Case set-up and parameters for each case", 11)
    put(ws, "A5", "Case", F_BOLD)
    put(ws, "A6", "Scenario code (looked up in Inputs section A)", F_BOLD)
    put(ws, "A7", "Condition (Normal, Low price or Poor season)", F_BOLD)
    put(ws, "A8", "Performance set used")
    R.update(label=5, code=6, cond=7, perf=8)
    for i, ((code, cond), c) in enumerate(zip(CASES, CASE_COLS)):
        if code == "CHOSEN":
            put(ws, f"{c}6", "=Chosen_Costs", F_BASE)
            put(ws, f"{c}5", f'="Chosen ("&{c}6&") | {cond.lower()}"', F_BOLD)
        else:
            put(ws, f"{c}6", f"=Inputs!$A${inp_refs['scen_first'] + CODES.index(code)}", F_BASE)
            put(ws, f"{c}5", code if cond == "Normal" else f"{code} | {cond.lower()}", F_BOLD)
        put(ws, f"{c}7", cond)
        put(ws, f"{c}8", f"=INDEX(Scen_PerfSet,MATCH({c}$6,Scen_Code,0))")
        ws[f"{c}5"].alignment = Alignment(wrap_text=True)
    ws.row_dimensions[5].height = 30
    r = 9
    for key in PARAMS:
        label, fmt = PARAM_LABEL[key]
        if key in HERD_INDEX:
            def fn(c, key=key):
                base = f"INDEX(Perf_Table,{HERD_INDEX[key]},MATCH({c}$8,Perf_Sets,0))"
                if key.startswith("preg"):
                    return f'=MAX(0,{base}-IF({c}$7="Poor season",Poor_Preg_Cut,0))'
                if key.startswith("mort"):
                    return f'=MIN(1,{base}+IF({c}$7="Poor season",Poor_Mort_Add,0))'
                return f"={base}"
        elif key == "cull_empty":
            def fn(c):
                return f"=INDEX(Scen_Cull,MATCH({c}$6,Scen_Code,0))"
        elif key == "mort_youngstock":
            def fn(c):
                return f'=IF({c}$7="Poor season",Poor_Mort_Youngstock,Youngstock_Mort)'
        elif key == "p_steer":
            def fn(c):
                return f'=IF({c}$7="Low price",Low_Price_Steer,Steer_Price)'
        else:
            def fn(c, key=key):
                return f"={NAMED[key]}"
        row(key, label, "", fn, fmt, r)
        r += 1

    # --- Block 2: class tables (own column headings)
    r += 1
    section(ws, r, "2. Class tables: adult equivalents and intake (not per case). Intake = (a0 + a1 W + a2 W^2 + a3 LWG)^2, E02", 11)
    h = r + 1
    header(ws, h, ["Class", "Mean W (kg)", "AE per head", "Intake spring", "Intake summer", "Intake autumn",
                   "Intake winter", "Sum of intake", "Extra for lactation"])
    for j, s in enumerate(SEASONS):   # season names that the lactation test compares against
        put(ws, f"{L(4 + j)}{h + 1}", s, F_NOTE)
    put(ws, f"A{h + 1}", "Season name (lower case)", F_NOTE)
    put(ws, f"A{h + 2}", "Lactation feed adjustment minus 1, by season (E06, M10)", F_BASE)
    for j in range(4):
        c = L(4 + j)
        put(ws, f"{c}{h + 2}", f"=IF({c}${h + 1}=Calving_Season,FA_Calving-1,IF({c}${h + 1}=After_Season,FA_After-1,0))", fmt=NUM2)
    R["fa_extra"] = h + 2
    R["class_first"] = h + 3
    for i, cls in enumerate(CLASSES):
        rr = h + 3 + i
        wr, lr = inp_refs["w_first"] + i, inp_refs["lwg_first"] + i
        put(ws, f"A{rr}", f"{CLASS_LABEL[cls]} ({cls})")
        put(ws, f"B{rr}", f"=AVERAGE(Inputs!D{wr}:G{wr})", fmt=NUM1)
        put(ws, f"C{rr}", f"=(B{rr}/AE_Ref_Weight)^AE_Exponent", fmt=NUM3)
        for j in range(4):
            col = L(4 + j)
            put(ws, f"{col}{rr}", f"=(DMI_A0+DMI_A1*Inputs!{col}{wr}+DMI_A2*Inputs!{col}{wr}^2+DMI_A3*Inputs!{col}{lr})^2", fmt=NUM2)
        put(ws, f"H{rr}", f"=SUM(D{rr}:G{rr})", fmt=NUM2)
        put(ws, f"I{rr}", f"=SUMPRODUCT(D{rr}:G{rr},$D${h + 2}:$G${h + 2})", fmt=NUM2)
        R[f"class_{cls}"] = rr
    c1, c7 = R["class_first"], R["class_first"] + 6
    r = c7 + 2

    # --- Block 3: cohort
    section(ws, r, "3. Cohort: follow 1 heifer joined at age 2 to the cull age (pregnancy, calf loss, mortality, culling)", 11)
    r += 1
    start = {k: r + i * 14 for i, k in enumerate(COHORT_BLOCKS)}

    def cr(key, a):
        return start[key] + 1 + (a - 2)

    def tot(key):
        return start[key] + 12 + 0

    for key in COHORT_BLOCKS:
        s0 = start[key]
        put(ws, f"A{s0}", COHORT_TITLE[key], F_BOLD)
        put(ws, f"B{s0}", "Age", F_BOLD)
        for a in range(2, MAX_AGE + 1):
            rr = cr(key, a)
            put(ws, f"A{rr}", f"  age {a}")
            put(ws, f"B{rr}", a, fmt="0")
            for c in CASE_COLS:
                pk = lambda f: f"{c}${R[f]}"          # parameter cell for this case
                b = f"$B{rr}"
                if key == "n":
                    f = "=1" if a == 2 else (f"=IF({b}<={pk('cull_age')},{c}{cr('alive', a - 1)}-{c}{cr('cull', a - 1)},0)")
                elif key == "alive":
                    f = f"={c}{cr('n', a)}*(1-IF({b}<=3,{pk('mort_young_cow')},{pk('mort_mature')}))"
                elif key == "wean":
                    f = (f"={c}{cr('alive', a)}*IF({b}=2,{pk('preg_heifer')},IF({b}=3,{pk('preg_first')},{pk('preg_mature')}))"
                         f"*(1-IF({b}=2,{pk('loss_first')},IF({b}=3,{pk('loss_second')},{pk('loss_mature')})))")
                elif key == "lact":
                    f = f"=IF({c}{cr('n', a)}>0,{c}{cr('wean', a)}/{c}{cr('n', a)},0)"
                elif key == "empt":
                    f = (f"=IF({b}<{pk('cull_age')},{c}{cr('alive', a)}*(1-IF({b}=2,{pk('preg_heifer')},"
                         f"IF({b}=3,{pk('preg_first')},{pk('preg_mature')}))),0)")
                elif key == "cull":
                    f = f"={c}{cr('empt', a)}*{pk('cull_empty')}"
                else:
                    f = f"={c}{cr('cull', a)}+IF({b}={pk('cull_age')},{c}{cr('alive', a)},0)"
                put(ws, f"{c}{rr}", f, fmt="0.0000")
        put(ws, f"A{tot(key)}", {"n": "  Total (cow-years joined)", "lact": "  (no total)"}.get(key, "  Total"), F_BOLD)
        if key != "lact":
            for c in CASE_COLS:
                put(ws, f"{c}{tot(key)}", f"=SUM({c}{cr(key, 2)}:{c}{cr(key, MAX_AGE)})", F_BOLD, "0.0000")
    r = start["sold"] + 14

    # --- Block 4: herd structure
    section(ws, r, "4. Self-replacing herd and scale to fixed carrying capacity (per 1 heifer joined, then scaled by k)", 11)
    r += 1
    P = lambda f, c: f"{c}${R[f]}"
    row("ys", "Survival of weaners and yearlings, per year", "", lambda c: f"=1-{P('mort_youngstock', c)}", PCT, r); r += 1
    row("fem_wean", "Female weaners (half of calves weaned)", "per heifer", lambda c: f"={c}{tot('wean')}/2", "0.0000", r); r += 1
    row("heifers2", "Heifers reaching age 2", "per heifer", lambda c: f"={c}{R['fem_wean']}*{c}{R['ys']}^2", "0.0000", r); r += 1
    row("surplus", "Surplus heifers (heifers at 2 less the 1 needed to replace)", "per heifer", lambda c: f"={c}{R['heifers2']}-1", "0.0000", r); r += 1
    row("sr", "Self-replacing? (surplus heifers at least 0)", "", lambda c: f'=IF({c}{R["surplus"]}>=0,"Yes","No")', None, r); r += 1
    row("steers", "Steers sold", "per heifer", lambda c: f"={c}{R['fem_wean']}*{c}{R['ys']}^2", "0.0000", r); r += 1
    row("young_deaths", "Youngstock deaths", "per heifer", lambda c: f"={c}{tot('wean')}*(1-{c}{R['ys']}^2)", "0.0000", r); r += 1
    row("cows23", "Cows 2 to 3 (age 2 cows)", "per heifer", lambda c: f"={c}{cr('n', 2)}", "0.0000", r); r += 1
    row("cowsgt3", "Cows over 3 (ages 3 to cull age)", "per heifer", lambda c: f"=SUM({c}{cr('n', 3)}:{c}{cr('n', MAX_AGE)})", "0.0000", r); r += 1
    row("lc23", "Lactating share, cows 2 to 3", "", lambda c: f"={c}{cr('lact', 2)}", PCT, r); r += 1
    row("lcgt3", "Lactating share, cows over 3 (weighted by cows)", "",
        lambda c: f"=IF({c}{R['cowsgt3']}>0,SUMPRODUCT({c}{cr('n', 3)}:{c}{cr('n', MAX_AGE)},{c}{cr('lact', 3)}:{c}{cr('lact', MAX_AGE)})/{c}{R['cowsgt3']},0)", PCT, r); r += 1
    row("bulls", "Bulls", "per heifer", lambda c: f"={P('bull_ratio', c)}*{c}{tot('n')}", "0.0000", r); r += 1
    heads = {"cow_lt1": "fem_wean", "steer_lt1": "fem_wean", "cow_1_2": "fem_wean", "steer_1_2": "fem_wean",
             "cow_2_3": "cows23", "cow_gt3": "cowsgt3", "bull_gt1": "bulls"}

    def head_formula(cls):
        def fn(c):
            if cls in ("cow_1_2", "steer_1_2"):
                return f"={c}{R['fem_wean']}*{c}{R['ys']}"
            return f"={c}{R[heads[cls]]}"
        return fn

    for cls in CLASSES:
        row(f"head_{cls}", f"Head, {CLASS_LABEL[cls]}", "per heifer", head_formula(cls), "0.0000", r); r += 1
    h1, h7 = R[f"head_{CLASSES[0]}"], R[f"head_{CLASSES[-1]}"]
    row("ae_unit", "Adult equivalents in the unit herd", "AE per heifer", lambda c: f"=SUMPRODUCT({c}{h1}:{c}{h7},$C${c1}:$C${c7})", "0.0000", r); r += 1
    row("k", "Scale k = carrying capacity / AE in the unit herd", "", lambda c: f"={P('total_ae', c)}/{c}{R['ae_unit']}", NUM1, r); r += 1
    for cls in CLASSES:
        row(f"sh_{cls}", f"Head, {CLASS_LABEL[cls]}, whole station", "head", lambda c, cls=cls: f"={c}{R['head_' + cls]}*{c}${R['k']}", NUM0, r); r += 1
    s1, s7 = R[f"sh_{CLASSES[0]}"], R[f"sh_{CLASSES[-1]}"]
    row("head_total", "Total head on hand, whole station", "head", lambda c: f"=SUM({c}{s1}:{c}{s7})", NUM0, r); r += 2

    # --- Block 5: emissions
    section(ws, r, "5. Enteric methane: days x factor x intake, summed over seasons (E01 to E07)", 11)
    r += 1
    lcs = {"cow_2_3": "lc23", "cow_gt3": "lcgt3"}
    for cls in CLASSES:
        cr_ = R[f"class_{cls}"]
        lc = f"{{c}}{R[lcs[cls]]}" if cls in lcs else "0"
        row(f"kg_{cls}", f"kg CH4 per head per year, {CLASS_LABEL[cls]}", "kg/head",
            lambda c, cr_=cr_, lc=lc: f"=Days_Per_Season*CH4_Factor/1000*($H${cr_}+{lc.replace('{c}', c)}*$I${cr_})", NUM1, r); r += 1
    for cls in CLASSES:
        row(f"t_{cls}", f"t CH4, {CLASS_LABEL[cls]}", "t CH4",
            lambda c, cls=cls: f"={c}{R['sh_' + cls]}*{c}{R['kg_' + cls]}/1000", NUM1, r); r += 1
    t1, t7 = R[f"t_{CLASSES[0]}"], R[f"t_{CLASSES[-1]}"]
    row("t_ch4", "Total enteric methane", "t CH4", lambda c: f"=SUM({c}{t1}:{c}{t7})", NUM1, r); r += 1
    row("t_co2e", "Total enteric methane", "t CO2e", lambda c: f"={c}{R['t_ch4']}*GWP_CH4", NUM0, r); r += 2

    # --- Block 6: gross margin
    section(ws, r, "6. Gross margin: cattle sales less direct cattle costs and bull purchases", 11)
    r += 1
    row("sold_steers", "Steers sold", "head", lambda c: f"={c}{R['steers']}*{c}${R['k']}", NUM0, r); r += 1
    row("sold_heifers", "Surplus heifers sold", "head", lambda c: f"={c}{R['surplus']}*{c}${R['k']}", NUM0, r); r += 1
    row("sold_cows", "Cull cows sold", "head", lambda c: f"={c}{tot('sold')}*{c}${R['k']}", NUM0, r); r += 1
    row("lw_sold", "Liveweight sold", "kg",
        lambda c: f"={c}{R['sold_steers']}*{P('w_steer', c)}+{c}{R['sold_heifers']}*{P('w_heifer', c)}+{c}{R['sold_cows']}*{P('w_cull', c)}", NUM0, r); r += 1
    row("bulls_bought", "Bulls bought", "head", lambda c: f"={c}{R['bulls']}*{c}${R['k']}*{P('bull_replace', c)}", NUM1, r); r += 1
    row("lw_prod", "Liveweight produced (sold less bulls bought)", "kg", lambda c: f"={c}{R['lw_sold']}-{c}{R['bulls_bought']}*{P('w_bull_buy', c)}", NUM0, r); r += 1
    row("revenue", "Revenue", "$",
        lambda c: (f"={c}{R['sold_steers']}*{P('w_steer', c)}*{P('p_steer', c)}"
                   f"+{c}{R['sold_heifers']}*{P('w_heifer', c)}*{P('p_steer', c)}*{P('heifer_ratio', c)}"
                   f"+{c}{R['sold_cows']}*{P('w_cull', c)}*{P('p_steer', c)}*{P('cull_ratio', c)}"), NUM0, r); r += 1
    row("costs", "Direct costs (head on hand x cost per head, plus bulls bought x price)", "$",
        lambda c: f"={c}{R['head_total']}*{P('cost_per_head', c)}+{c}{R['bulls_bought']}*{P('bull_price', c)}", NUM0, r); r += 1
    row("gm", "Gross margin (used only to form differences between scenarios)", "$", lambda c: f"={c}{R['revenue']}-{c}{R['costs']}", NUM0, r); r += 2

    # --- Block 7: results with the same names as model.run()
    section(ws, r, "7. Results, named as in Python run(). Scenarios, Summary, Costs, Stress test and Checks read from here", 11)
    r += 1
    src = {
        "breeders_joined": lambda c: f"={c}{tot('n')}*{c}${R['k']}",
        "total_head": lambda c: f"={c}{R['head_total']}",
        "weaners": lambda c: f"={c}{tot('wean')}*{c}${R['k']}",
        "weaning_rate": lambda c: f"={c}{tot('wean')}/{c}{tot('n')}",
        "breeder_deaths": lambda c: f"=({c}{tot('n')}-{c}{tot('alive')})*{c}${R['k']}",
        "youngstock_deaths": lambda c: f"={c}{R['young_deaths']}*{c}${R['k']}",
        "steers_sold": lambda c: f"={c}{R['sold_steers']}",
        "surplus_heifers_sold": lambda c: f"={c}{R['sold_heifers']}",
        "cull_cows_sold": lambda c: f"={c}{R['sold_cows']}",
        "lw_produced_t": lambda c: f"={c}{R['lw_prod']}/1000",
        "kg_lw_per_ae": lambda c: f"={c}{R['lw_prod']}/{P('total_ae', c)}",
        # all-source rows are linked to the Emissions sheet by link_model_totals() once that sheet exists
        "t_co2e_all": lambda c: None,
        "intensity_all": lambda c: None,
        "t_ch4": lambda c: f"={c}{R['t_ch4']}",
        "t_co2e": lambda c: f"={c}{R['t_co2e']}",
        "intensity_kgco2e_per_kglw": lambda c: f"={c}{R['t_co2e']}*1000/{c}{R['lw_prod']}",
        "revenue": lambda c: f"={c}{R['revenue']}",
        "direct_costs": lambda c: f"={c}{R['costs']}",
        "gross_margin": lambda c: f"={c}{R['gm']}",
        "gm_per_ae": lambda c: f"={c}{R['gm']}/{P('total_ae', c)}",
        "empty_cows_tested": lambda c: f"={c}{tot('empt')}*{c}${R['k']}",
        "empty_cows_culled": lambda c: f"={c}{tot('cull')}*{c}${R['k']}",
    }
    for key, label, fmt, _ in RESULTS:
        row("res_" + key, label, "", src[key], fmt, r); r += 1
    ws.freeze_panes = "C9"
    R["code_row"] = 6
    return R


# ---------------------------------------------------------------- Stage 1: inputs for emissions and economics
STAGE1_SINGLE = [
    # (key, name, ID, label, unit, value, fmt, (kind, lo, hi, message), source, status)
    ("b0", "Manure_B0", "N01", "Manure methane: emissions potential B0", "m3 CH4 per kg volatile solids", em.B0, NUM3, ("decimal", 0, 1, "Enter a value from 0 to 1."), "DCCEEW Chapter 4 [S13] eq. 4.2.1.1(2), p.27", "Sourced"),
    ("rho", "Methane_Density", "N01", "Methane density", "kg per m3", em.RHO, "0.0000", ("decimal", 0.1, 2, "Enter a value from 0.1 to 2."), "As above", "Sourced"),
    ("ash", "Feed_Ash", "N01", "Ash content of intake", "fraction", em.ASH, NUM2, ("decimal", 0, 0.5, "Enter a fraction from 0 to 0.5."), "[S13] eq. 4.2.1.1(3), p.27", "Sourced"),
    ("mms", "MMS_Pasture", "N03", "Share of manure deposited on pasture, Barkly", "fraction", em.MMS_PASTURE, "0.00000", ("decimal", 0, 1, "Enter a fraction from 0 to 1."), "DCCEEW Appendix A [S2] Table A.1.2.9, p.16", "Sourced"),
    ("mcf", "MCF_Pasture", "N04", "Methane conversion factor, pasture", "fraction", em.MCF_PASTURE, "0.0000", ("decimal", 0, 1, "Enter a fraction from 0 to 1."), "[S2] Table A.1.2.10, p.17 (one merged pasture cell for all states)", "Sourced"),
    ("srw_cow", "SRW_Cow", "N06", "Standard reference weight, cows", "kg", em.SRW["cow"], NUM0, ("decimal", 100, 1500, "Enter a weight from 100 to 1,500 kg."), "[S2] Table A.1.2.8, p.15", "Sourced"),
    ("srw_steer", "SRW_Steer", "N06", "Standard reference weight, steers", "kg", em.SRW["steer"], NUM0, ("decimal", 100, 1500, "Enter a weight from 100 to 1,500 kg."), "As above", "Sourced"),
    ("srw_bull", "SRW_Bull", "N06", "Standard reference weight, bulls", "kg", em.SRW["bull"], NUM0, ("decimal", 100, 1500, "Enter a weight from 100 to 1,500 kg."), "As above", "Sourced"),
    ("milk_c", "Milk_Calving", "N12", "Milk per lactating cow, and per calf, calving season", "kg per day", em.MILK[1], NUM1, ("decimal", 0, 30, "Enter 0 to 30 kg per day."), "[S2] Table A.1.2.7, p.15", "Sourced"),
    ("milk_a", "Milk_After", "N12", "Milk per lactating cow, and per calf, season after calving", "kg per day", em.MILK[2], NUM1, ("decimal", 0, 30, "Enter 0 to 30 kg per day."), "As above", "Sourced"),
    ("ef_prp", "EF_PRP", "N07", "Direct nitrous oxide from urine and dung on pasture", "kg N2O-N per kg N", em.EF_PRP, "0.0000", ("decimal", 0, 0.1, "Enter a factor from 0 to 0.1."), "[S2] Table A.2.2.2, p.43; dry tropical zone (Barkly about 480 mm). Test 0.006", "Derived"),
    ("n2o_n", "N2O_Per_N", "N08", "Nitrogen to nitrous oxide (44/28)", "factor", em.N2O_PER_N, NUM2, ("decimal", 1, 2, "Enter a factor from 1 to 2."), "[S13]", "Sourced"),
    ("gasm", "Frac_GASM", "N09", "Share of excreted nitrogen volatilised", "fraction", em.FRAC_GASM, NUM2, ("decimal", 0, 1, "Enter a fraction from 0 to 1."), "[S13] p.29", "Sourced"),
    ("ef_vol", "EF_Vol", "N09", "Nitrous oxide factor for volatilised nitrogen, non-irrigated pasture", "kg N2O-N per kg N", em.EF_VOL, "0.0000", ("decimal", 0, 0.1, "Enter a factor from 0 to 0.1."), "[S2] Table A.2.2.1, p.43", "Sourced"),
    ("frac_wet", "Frac_Wet", "N10", "Share of area where leaching occurs", "fraction", em.FRAC_WET, NUM2, ("decimal", 0, 1, "Enter a fraction from 0 to 1."), "Barkly is not a leaching zone. Test 1", "Derived"),
    ("frac_leach", "Frac_Leach", "N10", "Share of nitrogen leached where leaching occurs", "fraction", em.FRAC_LEACH, NUM2, ("decimal", 0, 1, "Enter a fraction from 0 to 1."), "[S13] pp.29 to 30", "Derived"),
    ("ef_leach", "EF_Leach", "N10", "Nitrous oxide factor for leached nitrogen", "kg N2O-N per kg N", em.EF_LEACH, "0.0000", ("decimal", 0, 0.1, "Enter a factor from 0 to 0.1."), "[S13] pp.29 to 30", "Derived"),
    ("gj_kl", "Diesel_GJ_kL", "D01", "Diesel energy content", "GJ per kL", em.DIESEL_GJ_PER_KL, NUM1, ("decimal", 1, 100, "Enter 1 to 100 GJ per kL."), "[S2] Table A.4.2.1, p.54", "Sourced"),
    ("d_co2", "Diesel_CO2", "D01", "Diesel factor, carbon dioxide", "kg CO2e per GJ", em.DIESEL_KG_PER_GJ["co2"], NUM1, ("decimal", 0, 200, "Enter 0 to 200."), "As above, scope 1", "Sourced"),
    ("d_ch4", "Diesel_CH4", "D01", "Diesel factor, methane (at AR5)", "kg CO2e per GJ", em.DIESEL_KG_PER_GJ["ch4"], NUM1, ("decimal", 0, 20, "Enter 0 to 20."), "As above", "Sourced"),
    ("d_n2o", "Diesel_N2O", "D01", "Diesel factor, nitrous oxide (at AR5)", "kg CO2e per GJ", em.DIESEL_KG_PER_GJ["n2o"], NUM1, ("decimal", 0, 20, "Enter 0 to 20."), "As above", "Sourced"),
    ("l_ae", "Diesel_L_AE", "D02", "Diesel used per AE per year", "litres", em.DIESEL_L_PER_AE, NUM1, ("decimal", 0, 500, "Enter 0 to 500 litres."), "Back-calculated low value. Test 37", "Derived"),
    ("le", "Live_Export_Share", "D04", "Share of steers sold to live export (taken out when the intensity excludes live export)", "fraction", em.LIVE_EXPORT_STEERS, PCT, ("decimal", 0, 1, "Enter a share from 0% to 100%."), "S0: all steers, matching the Darwin price in F01. NT background 41.5%", "Assumption"),
    ("rate", "Discount_Rate", "R01", "Real discount rate", "per year", econ.DISCOUNT_RATE, PCT, ("decimal", 0.001, 0.3, "Enter a rate from 0.1% to 30%."), "Northern Gulf report [S17] p.iv. Test 3% and 7%", "Sourced"),
    ("years", "Eval_Years", "R02", "Evaluation period", "years", econ.YEARS, "0", ("whole", 1, econ.YEARS, "Enter 1 to 30 years."), "[S17]", "Sourced"),
]


def build_inputs_stage1(wb, ws, r):
    """Sections F to I of Inputs. r is the first free row."""
    refs = {}
    section(ws, r, "F. Manure, nitrous oxide, diesel and economic parameters (register N, D and R)")
    header(ws, r + 1, ["ID", "Parameter", "Unit", "Value", "", "", "", "Source", "Status"])
    r += 2
    for key, nm, rid, label, unit, value, fmt, (kind, lo, hi, msg), source, status in STAGE1_SINGLE:
        put(ws, f"A{r}", rid, F_BOLD); put(ws, f"B{r}", label); put(ws, f"C{r}", unit)
        inp(ws, f"D{r}", value, fmt)
        put(ws, f"H{r}", source); put(ws, f"I{r}", status)
        validate(ws, f"D{r}", kind, lo, hi, msg)
        name(wb, nm, ws, f"D{r}")
        refs[key] = r
        r += 1
    r += 1
    section(ws, r, "G. Diet by season, NT (register N02 and N05)")
    header(ws, r + 1, ["ID", "Parameter", "Unit"] + [s.capitalize() for s in SEASONS] + ["Source", "Status"])
    for i, (rid, label, values, nm, src) in enumerate((
            ("N02", "Dry matter digestibility", em.DMD, "DMD_Season", "[S2] Table A.1.2.5, p.14"),
            ("N05", "Crude protein of intake", em.CP, "CP_Season", "[S2] Table A.1.2.6, p.14"))):
        rr = r + 2 + i
        put(ws, f"A{rr}", rid, F_BOLD); put(ws, f"B{rr}", label); put(ws, f"C{rr}", "fraction")
        for j, v in enumerate(values):
            inp(ws, f"{L(4 + j)}{rr}", v, "0.000")
        validate(ws, f"D{rr}:G{rr}", "decimal", 0, 1, "Enter a fraction from 0 to 1.")
        name(wb, nm, ws, f"D{rr}:G{rr}")
        put(ws, f"H{rr}", src); put(ws, f"I{rr}", "Sourced")
    r += 5
    section(ws, r, "H. Global warming potentials, 100-year (register E07 and N11). AR5 methane is E07 above")
    header(ws, r + 1, ["Set", "Use", "", "Methane", "Nitrous oxide", "", "", "Source", "Status"])
    first = r + 2
    uses = {"AR5": "Main (current Australian reporting)", "AR4": "To compare with Wiedemann et al. 2015 (V05)",
            "AR2": "To compare with Ash et al. 2015 (V06)"}
    for i, (code, (g_ch4, g_n2o)) in enumerate(em.GWP_SETS.items()):
        rr = first + i
        put(ws, f"A{rr}", code, F_BOLD); put(ws, f"B{rr}", uses[code])
        if code == "AR5":
            put(ws, f"D{rr}", "=GWP_CH4", fmt=NUM0)
        else:
            inp(ws, f"D{rr}", g_ch4, NUM0)
            validate(ws, f"D{rr}", "decimal", 1, 100, "Enter a value from 1 to 100.")
        inp(ws, f"E{rr}", g_n2o, NUM0)
        validate(ws, f"E{rr}", "decimal", 1, 1000, "Enter a value from 1 to 1,000.")
        put(ws, f"H{rr}", "Clean Energy Regulator [S4]"); put(ws, f"I{rr}", "Sourced")
    last = first + 2
    name(wb, "GWP_Sets", ws, f"A{first}:A{last}")
    name(wb, "GWP_CH4_Col", ws, f"D{first}:D{last}")
    name(wb, "GWP_N2O_Col", ws, f"E{first}:E{last}")
    name(wb, "GWP_N2O_AR5", ws, f"E{first}")
    rr = last + 1
    put(ws, f"A{rr}", "N11", F_BOLD); put(ws, f"B{rr}", "GWP set used on the Emissions sheet")
    inp(ws, f"D{rr}", "AR5")
    validate(ws, f"D{rr}", "list", items='"' + ",".join(em.GWP_SETS) + '"', message="Choose AR5, AR4 or AR2.")
    name(wb, "GWP_Set", ws, f"D{rr}")
    put(ws, f"E{rr}", f"=INDEX(GWP_CH4_Col,MATCH(GWP_Set,GWP_Sets,0))", fmt=NUM0)
    put(ws, f"F{rr}", f"=INDEX(GWP_N2O_Col,MATCH(GWP_Set,GWP_Sets,0))", fmt=NUM0)
    name(wb, "GWP_CH4_Sel", ws, f"E{rr}")
    name(wb, "GWP_N2O_Sel", ws, f"F{rr}")
    put(ws, f"H{rr}", "Columns E and F show the methane and nitrous oxide values in use. The Checks sheet assumes AR5")
    put(ws, f"I{rr}", "Choice")
    r = rr + 2
    section(ws, r, "I. Phase-in: first year of effect and year of full effect (register R03)")
    header(ws, r + 1, ["Code", "Scenario", "", "First year", "Full year", "", "", "Source", "Status"])
    first = r + 2
    for i, code in enumerate(econ.PHASE_IN):
        rr = first + i
        f1, f2 = econ.PHASE_IN[code]
        put(ws, f"A{rr}", code, F_BOLD); put(ws, f"B{rr}", SCEN_TEXT[code])
        inp(ws, f"D{rr}", f1, "0"); inp(ws, f"E{rr}", f2, "0")
        put(ws, f"H{rr}", "Northern Gulf report [S17] p.42 and pp.100 to 103" if code != "S1" else "Modeller's choice: culling starts at the next pregnancy test")
        put(ws, f"I{rr}", "Derived" if code != "S1" else "Assumption")
    validate(ws, f"D{first}:E{first + 2}", "whole", 1, econ.YEARS, "Enter a year from 1 to 30.")
    name(wb, "Phase_Codes", ws, f"A{first}:A{first + 2}")
    name(wb, "Phase_First", ws, f"D{first}:D{first + 2}")
    name(wb, "Phase_Full", ws, f"E{first}:E{first + 2}")
    put(ws, f"A{first + 3}", "If the full year is before the first year, the change counts as full from the first year.", F_NOTE)
    return refs


# ---------------------------------------------------------------- Emissions
EM_CASES = CODES                      # S0 S1 S2 S3 NF, Model columns C to G
LC_ROW = {"cow_2_3": "lc23", "cow_gt3": "lcgt3"}
SRW_NAME = {"cow": "SRW_Cow", "steer": "SRW_Steer", "bull": "SRW_Bull"}
EM_RESULTS = [  # key, label, format; Python values from emission_reference()
    ("manure_ch4", "Manure methane (t CO2e)", NUM0),
    ("n2o", "Nitrous oxide (t CO2e)", NUM0),
    ("diesel", "Diesel (t CO2e)", NUM0),
    ("total", "Total emissions (t CO2e)", NUM0),
    ("intensity_total", "Intensity, all sources (kg CO2e per kg liveweight)", NUM2),
    ("intensity_excl", "Intensity, all sources, live export steers taken out", NUM2),
    ("ae_cap", "Carrying capacity that holds total emissions at S0 (AE)", NUM0),
]


def build_emissions(wb, R, inp_refs):
    ws = wb.create_sheet("Emissions")
    banner(ws, "Emissions: enteric methane plus manure methane, nitrous oxide and diesel",
           "DCCEEW Methodological Guidance V1.2, Chapter 4 and Appendix A (register N and D). "
           "Columns C to G read each scenario from the Model sheet. Urea supplement is not counted (D03).", 11)
    widths(ws, {"A": 58, "B": 14, **{L(3 + i): 14 for i in range(9)}})
    E = {}
    # --- A. season helpers
    section(ws, 4, "A. Season helpers", 11)
    header(ws, 5, ["Row", "", ""] + [s.capitalize() for s in SEASONS])
    h = R["fa_extra"] - 1     # Model row with season names
    rows = [
        ("season", "Season name", lambda c: f"=Model!{c}{h}", None),
        ("dmd", "Dry matter digestibility (N02)", lambda c: f"=INDEX(DMD_Season,1,{ord(c) - ord('C')})", "0.000"),
        ("cp", "Crude protein (N05)", lambda c: f"=INDEX(CP_Season,1,{ord(c) - ord('C')})", "0.000"),
        ("vs", "Volatile solids per kg intake: (1 − DMD + 0.04) x (1 − ash)", lambda c: f"=({c}7*0+1-{c}{7}+0.04)*(1-Feed_Ash)", "0.0000"),
        ("milk", "Milk produced per lactating cow, or drunk per calf, kg per day (N12)",
         lambda c: f"=IF({c}6=Calving_Season,Milk_Calving,IF({c}6=After_Season,Milk_After,0))", NUM1),
        ("fa", "Lactation feed adjustment minus 1 (E06)", lambda c: f"=Model!{c}{R['fa_extra']}", NUM2),
    ]
    for i, (key, label, fn, fmt) in enumerate(rows):
        rr = 6 + i
        put(ws, f"A{rr}", label)
        for c in "DEFG":
            put(ws, f"{c}{rr}", fn(c), fmt=fmt)
        E[key] = rr
    # fix the volatile solids row to the DMD row
    for c in "DEFG":
        put(ws, f"{c}{E['vs']}", f"=(1-{c}{E['dmd']}+0.04)*(1-Feed_Ash)", fmt="0.0000")
    # --- B. class table
    r = 13
    section(ws, r, "B. Per head of each class (not per scenario). Nitrogen retained in body growth, kg N per day, eq. 4.2.1.3(4)", 11)
    header(ws, r + 1, ["Class", "Code", "SRW (kg)", "N retained spring", "N retained summer", "N retained autumn",
                       "N retained winter", "Manure CH4, kg per year", "Manure CH4 per unit lactating share",
                       "N excreted, kg per year", "N excreted per unit lactating share"])
    ws.row_dimensions[r + 1].height = 54
    kman = "Days_Per_Season*Manure_B0*MMS_Pasture*MCF_Pasture*Methane_Density"
    for i, cls in enumerate(CLASSES):
        rr = r + 2 + i
        wr, lr = inp_refs["w_first"] + i, inp_refs["lwg_first"] + i
        cr = R[f"class_{cls}"]
        put(ws, f"A{rr}", CLASS_LABEL[cls]); put(ws, f"B{rr}", cls)
        put(ws, f"C{rr}", f"={SRW_NAME[cls.split('_')[0]]}", fmt=NUM0)
        for c in "DEFG":
            w, g = f"Inputs!{c}{wr}", f"Inputs!{c}{lr}"
            a = f"(DMI_A0+DMI_A1*{w}+DMI_A2*{w}^2)"
            lvl = f"((({a}+DMI_A3*{g})/{a})^2)"
            put(ws, f"{c}{rr}", f"=(0.212-0.008*({lvl}-2)-(0.14-0.008*({lvl}-2))/(1+EXP(-6*({w}/$C{rr}-0.4))))*{g}*0.92/6.25",
                fmt="0.00000")
        intake = f"Model!$D${cr}:$G${cr}"
        put(ws, f"H{rr}", f"={kman}*SUMPRODUCT({intake},$D${E['vs']}:$G${E['vs']})", fmt=NUM3)
        cow, calf = cls in em.COW_CLASSES, cls in em.CALF_CLASSES
        put(ws, f"I{rr}", f"={kman}*SUMPRODUCT({intake},$D${E['fa']}:$G${E['fa']},$D${E['vs']}:$G${E['vs']})" if cow else "=0", fmt=NUM3)
        milk_in = f"+0.032*SUM($D${E['milk']}:$G${E['milk']})/6.38" if calf else ""
        put(ws, f"J{rr}", f"=Days_Per_Season*(SUMPRODUCT({intake},$D${E['cp']}:$G${E['cp']})/6.25{milk_in}"
                          f"-SUM(D{rr}:G{rr})-0.00011*SUMPRODUCT(Inputs!D{wr}:G{wr}^0.75)/6.25)", fmt=NUM2)
        put(ws, f"K{rr}", (f"=Days_Per_Season*(SUMPRODUCT({intake},$D${E['fa']}:$G${E['fa']},$D${E['cp']}:$G${E['cp']})/6.25"
                           f"-0.032*SUM($D${E['milk']}:$G${E['milk']})/6.38)") if cow else "=0", fmt=NUM2)
        E[f"cls_{cls}"] = rr
    put(ws, f"A{r + 9}", "Level of feeding L is read as intake over maintenance intake (register N06), so the lactation adjustment cancels. "
        "Equation coefficients (0.212, 0.008, 0.140, 0.92, 6.25, 6.38, 0.032, 1.1E-4) are DCCEEW's and are written in the formulas.", F_NOTE)
    # --- C. per scenario
    r += 11
    section(ws, r, "C. Each case (columns C to K = Model columns C to K; H to K are the Stress test cases). GWP set chosen on Inputs section H", 11)
    header(ws, r + 1, ["Measure", "Unit"] + EM_CASES)
    for c in CASE_COLS[len(EM_CASES):]:      # stress test cases, labelled as on the Model sheet
        put(ws, f"{c}{r + 1}", f"=Model!{c}5", F_BOLD, align=WRAP)
    ws.row_dimensions[r + 1].height = 42
    cols = CASE_COLS                       # Model columns C to K; H to K feed the Stress test sheet
    r += 2

    def row(key, label, unit, fn, fmt, only=None):
        nonlocal r
        E[key] = r
        put(ws, f"A{r}", label); put(ws, f"B{r}", unit, F_NOTE)
        for c in (only or cols):
            put(ws, f"{c}{r}", fn(c), fmt=fmt)
        r += 1

    def lc(cls, c):
        return f"Model!{c}{R[LC_ROW[cls]]}" if cls in LC_ROW else "0"

    for cls in CLASSES:
        cr = E[f"cls_{cls}"]
        row(f"man_{cls}", f"Manure methane, {CLASS_LABEL[cls]}", "t CH4",
            lambda c, cls=cls, cr=cr: f"=Model!{c}{R['sh_' + cls]}*($H${cr}+{lc(cls, c)}*$I${cr})/1000", NUM2)
    for cls in CLASSES:
        cr = E[f"cls_{cls}"]
        row(f"n_{cls}", f"Nitrogen excreted, {CLASS_LABEL[cls]}", "t N",
            lambda c, cls=cls, cr=cr: f"=Model!{c}{R['sh_' + cls]}*($J${cr}+{lc(cls, c)}*$K${cr})/1000", NUM1)
    m1, m7 = E[f"man_{CLASSES[0]}"], E[f"man_{CLASSES[-1]}"]
    n1, n7 = E[f"n_{CLASSES[0]}"], E[f"n_{CLASSES[-1]}"]
    per_n = "(EF_PRP+Frac_GASM*EF_Vol+Frac_Wet*Frac_Leach*EF_Leach)*N2O_Per_N"
    row("man_t", "Manure methane, all classes", "t CH4", lambda c: f"=SUM({c}{m1}:{c}{m7})", NUM1)
    row("n_t", "Nitrogen excreted, all classes", "t N", lambda c: f"=SUM({c}{n1}:{c}{n7})", NUM1)
    row("n2o_t", "Nitrous oxide: direct, volatilised and leached", "t N2O", lambda c: f"={c}{E['n_t']}*{per_n}", NUM2)
    row("enteric", "Enteric methane", "t CO2e", lambda c: f"=Model!{c}{R['t_ch4']}*GWP_CH4_Sel", NUM0)
    row("manure_ch4", "Manure methane", "t CO2e", lambda c: f"={c}{E['man_t']}*GWP_CH4_Sel", NUM0)
    row("n2o", "Nitrous oxide", "t CO2e", lambda c: f"={c}{E['n2o_t']}*GWP_N2O_Sel", NUM0)
    row("diesel", "Diesel, scope 1", "t CO2e",
        lambda c: (f"=Model!{c}{R['total_ae']}*Diesel_L_AE/1000*Diesel_GJ_kL*(Diesel_CO2+Diesel_CH4*GWP_CH4_Sel/GWP_CH4"
                   f"+Diesel_N2O*GWP_N2O_Sel/GWP_N2O_AR5)/1000"), NUM0)
    row("total", "Total emissions", "t CO2e", lambda c: f"={c}{E['enteric']}+{c}{E['manure_ch4']}+{c}{E['n2o']}+{c}{E['diesel']}", NUM0)
    for src in ("enteric", "manure_ch4", "n2o", "diesel"):
        row(f"share_{src}", f"Share of total: {dict(enteric='enteric methane', manure_ch4='manure methane', n2o='nitrous oxide', diesel='diesel')[src]}",
            "", lambda c, src=src: f"={c}{E[src]}/{c}{E['total']}", PCT)
    row("intensity_enteric", "Intensity, enteric methane only", "kg CO2e per kg LW",
        lambda c: f"={c}{E['enteric']}*1000/Model!{c}{R['lw_prod']}", NUM2)
    row("intensity_total", "Intensity, all sources", "kg CO2e per kg LW",
        lambda c: f"={c}{E['total']}*1000/Model!{c}{R['lw_prod']}", NUM2)
    steer_parts = "+".join(
        f"Model!{{c}}{R['t_' + s]}*GWP_CH4_Sel+{{c}}{E['man_' + s]}*GWP_CH4_Sel+{{c}}{E['n_' + s]}*{per_n}*GWP_N2O_Sel"
        for s in em.STEER_CLASSES)
    row("steer_e", "Emissions of the steer classes (no diesel)", "t CO2e", lambda c: "=" + steer_parts.replace("{c}", c), NUM0)
    row("steer_lw", "Liveweight of steers sold", "kg", lambda c: f"=Model!{c}{R['sold_steers']}*Model!{c}{R['w_steer']}", NUM0)
    row("intensity_excl", "Intensity, all sources, live export steers taken out (D04)", "kg CO2e per kg LW",
        lambda c: (f"=({c}{E['total']}-Live_Export_Share*({c}{E['steer_e']}+({c}{E['total']}-{c}{E['steer_e']})"
                   f"*{c}{E['steer_lw']}/Model!{c}{R['lw_sold']}))*1000/(Model!{c}{R['lw_prod']}-Live_Export_Share*{c}{E['steer_lw']})"), NUM2)
    r += 1
    section(ws, r, "D. Total emissions held at S0 (register R13): carrying capacity lowered until total emissions equal S0's", 11)
    r += 1
    row("ae_cap", "Carrying capacity that holds total emissions at S0", "AE",
        lambda c: f"=Model!{c}{R['total_ae']}*$C${E['total']}/{c}{E['total']}", NUM0, BASE_COLS)
    row("gm_cap", "Change in gross margin from S0, with the cap", "$",
        lambda c: f"=Model!{c}{R['gm']}*{c}{E['ae_cap']}/Model!{c}{R['total_ae']}-Model!$C${R['gm']}", NUM0, BASE_COLS)
    row("gm_uncap", "Change in gross margin from S0, without the cap", "$",
        lambda c: f"=Model!{c}{R['gm']}-Model!$C${R['gm']}", NUM0, BASE_COLS)
    row("gain_kept", "Share of the gain kept under the cap", "",
        lambda c: f'=IF({c}{E["gm_uncap"]}<1,"n/a",{c}{E["gm_cap"]}/{c}{E["gm_uncap"]})', PCT, BASE_COLS)
    put(ws, f"A{r}", "n/a where the change loses money without the cap. Exact because the herd and diesel use both scale with carrying capacity. Compare Ash et al. (2015) Table 7, 'methane = baseline'.", F_NOTE)
    ws.freeze_panes = "C4"
    return E


# ---------------------------------------------------------------- Economics
ECON_CODES = list(econ.PHASE_IN)      # S1 S2 S3
ECON_MODEL_COL = {code: L(3 + CODES.index(code)) for code in ECON_CODES}


def build_economics(wb, R):
    ws = wb.create_sheet("Economics")
    banner(ws, "Economics: 30-year value of each change, and the cost at which it breaks even",
           "Changes from S0 only. The steady-state gain is ramped in from the first year of effect to the full year "
           "(Inputs section I). Implementation costs stay blank on the Costs sheet; this sheet reports the break-even cost.", 11)
    widths(ws, {"A": 52, "B": 14, **{L(3 + i): 14 for i in range(9)}})
    X = {}
    section(ws, 4, "A. Value of each change (register R01 to R04)", 11)
    header(ws, 5, ["Measure", "Unit"] + ECON_CODES)
    cols = {code: L(3 + i) for i, code in enumerate(ECON_CODES)}
    table_first = 24
    flow_cols = {code: (L(2 + 3 * i), L(3 + 3 * i), L(4 + 3 * i)) for i, code in enumerate(ECON_CODES)}
    lines = [
        ("delta", "Change in gross margin at full effect", "$ per year",
         lambda code: f"=Model!{ECON_MODEL_COL[code]}{R['gm']}-Model!$C${R['gm']}", NUM0),
        ("first", "First year of effect", "year", lambda code: f"=INDEX(Phase_First,MATCH(\"{code}\",Phase_Codes,0))", "0"),
        ("full", "Year of full effect", "year", lambda code: f"=INDEX(Phase_Full,MATCH(\"{code}\",Phase_Codes,0))", "0"),
        ("npv", "Net present value of the change", "$",
         lambda code: f"=SUM({flow_cols[code][2]}{table_first}:{flow_cols[code][2]}{table_first + econ.YEARS - 1})", NUM0),
        ("af", "Annuity factor", "", lambda code: "=(1-(1+Discount_Rate)^-Eval_Years)/Discount_Rate", NUM3),
        ("annual", "Annualised value", "$ per year", lambda code: f"={cols[code]}{{npv}}/{cols[code]}{{af}}", NUM0),
        ("breeders", "Breeders joined in S0", "head", lambda code: f"=Model!$C${R['res_breeders_joined']}", NUM0),
        ("be_breeder", "Break-even cost per breeder per year", "$", lambda code: f"={cols[code]}{{annual}}/{cols[code]}{{breeders}}", MONEY),
        ("be_upfront", "Break-even one-off cost in year 0", "$", lambda code: f"={cols[code]}{{npv}}", NUM0),
        ("share", "Share of the value if the full change came at once", "",
         lambda code: f'=IF(ABS({cols[code]}{{delta}})<1,"n/a",{cols[code]}{{npv}}/({cols[code]}{{delta}}*{cols[code]}{{af}}))', PCT),
    ]
    for i, (key, *_r) in enumerate(lines):
        X[key] = 6 + i
    for key, label, unit, fn, fmt in lines:
        rr = X[key]
        put(ws, f"A{rr}", label, F_BOLD if key in ("npv", "be_breeder") else F_BASE); put(ws, f"B{rr}", unit, F_NOTE)
        for code in ECON_CODES:
            put(ws, f"{cols[code]}{rr}", fn(code).format(**X), fmt=fmt)
    rr = X["share"] + 2
    put(ws, f"A{rr}", "Reference (register R04): the Northern Gulf report found halving calf loss breaks even at about $9 to $10 per breeder "
        "per year and suggests spending no more than $7.50 (2019 prices). S2 and S3 assume a much larger change in performance.", F_NOTE)
    put(ws, f"A{rr + 1}", "A negative value means the change loses money before any cost is spent.", F_NOTE)
    put(ws, f"A{rr + 2}", "Steady state: the transition years (for example heifers kept back to rebuild numbers) are not modelled.", F_NOTE)
    section(ws, table_first - 2, "B. Cash flow by year (change from S0, not discounted, then discounted)", 11)
    labels = ["Year"]
    for code in ECON_CODES:
        labels += [f"{code} share of full effect", f"{code} change ($)", f"{code} discounted ($)"]
    header(ws, table_first - 1, labels)
    ws.row_dimensions[table_first - 1].height = 42
    for t in range(1, econ.YEARS + 1):
        rr = table_first + t - 1
        put(ws, f"A{rr}", "=1" if t == 1 else f"=A{rr - 1}+1", fmt="0")
        for code in ECON_CODES:
            cs, cf, cd = flow_cols[code]
            c = cols[code]
            put(ws, f"{cs}{rr}", (f"=IF($A{rr}>Eval_Years,0,IF($A{rr}<{c}${X['first']},0,IF($A{rr}>={c}${X['full']},1,"
                                  f"($A{rr}-{c}${X['first']}+1)/({c}${X['full']}-{c}${X['first']}+1))))"), fmt=PCT)
            put(ws, f"{cf}{rr}", f"={cs}{rr}*{c}${X['delta']}", fmt=NUM0)
            put(ws, f"{cd}{rr}", f"={cf}{rr}/(1+Discount_Rate)^$A{rr}", fmt=NUM0)
    ws.freeze_panes = "C6"
    return X


# ---------------------------------------------------------------- Year by year (values from herd.dynamic)
YBY_NOTE = ("VALUES, NOT FORMULAS: written by the year-by-year engine (src/herd/dynamic.py, register Y01 to Y09) "
            "when the workbook is built. Inputs on this workbook do not change them; rebuild after changing the model.")
YBY_CODES = ("S1", "S2", "S3")
YBY_PATH = [("ae", "AE"), ("breeders_joined", "breeders joined"), ("weaners", "weaners"),
            ("delta_net_cash", "change in net cash ($)"), ("cumulative_with_interest", "cumulative with 5% interest ($)")]


def build_year_by_year(wb):
    """Static values: the 30-year transition for S1 to S3 and the Northern Gulf reproduction."""
    ws = wb.create_sheet("Year by year")
    last = 2 + 3 * len(YBY_PATH) + 3
    banner(ws, "Year by year: the herd in transition, and a published case reproduced", None, last)
    put(ws, "A3", YBY_NOTE, F_BANNER, fill=FILL_BANNER)
    for c in range(2, last + 1):
        ws.cell(row=3, column=c).fill = FILL_BANNER
    widths(ws, {"A": 46, "B": 14, **{L(3 + i): 14 for i in range(last)}})
    rows, paths = dynamic.barkly_rows()
    by_code = {r["scenario"]: r for r in rows}

    # A. Summary per scenario
    section(ws, 5, "A. Change from S0 over 30 years: year-by-year engine against the phase-in ramp (Economics sheet)", 8)
    header(ws, 6, ["Measure", "Unit", *YBY_CODES])
    summary = [
        ("Annualised NPV, phase-in ramp", "$ per year", lambda r: r["stage1_annualised_npv"], NUM0),
        ("Annualised NPV, year-by-year engine", "$ per year", lambda r: r["dynamic_annualised_excl_closing_herd"], NUM0),
        ("Engine as share of the phase-in ramp", "", lambda r: r["dynamic_share_of_stage1"], PCT),
        ("Annualised NPV, engine incl. change in year-30 herd value", "$ per year", lambda r: r["dynamic_annualised_npv"], NUM0),
        ("Break-even cost per breeder per year, engine", "$",
         lambda r: r["dynamic_annualised_excl_closing_herd"] / econ.evaluate(r["scenario"])["breeders_s0"], MONEY),
        ("Lowest AE in the 30 years", "AE", lambda r: r["min_ae"], NUM0),
        ("Years short of replacement heifers", "years", lambda r: r["years_short_of_heifers"], "0"),
    ]
    for i, (label, unit, fn, fmt) in enumerate(summary):
        rr = 7 + i
        put(ws, f"A{rr}", label, F_BOLD if "engine" in label and "Annualised" in label and "incl" not in label else F_BASE)
        put(ws, f"B{rr}", unit, F_NOTE)
        for j, code in enumerate(YBY_CODES):
            put(ws, f"{L(3 + j)}{rr}", fn(by_code[code]), fmt=fmt)
    rr = 7 + len(summary)
    put(ws, f"A{rr}", "Engine values leave out the change in year-30 herd value unless the row says otherwise. Carrying capacity is "
        "50,000 AE; the herd runs under it while replacement heifers come through.", F_NOTE)

    # B. Northern Gulf reproduction
    r0 = rr + 2
    section(ws, r0, "B. Reproducing a published case: Northern Gulf section 5 base herd, 1,500 AE, 2019 prices "
            "(register G01 to G20, V07, V08)", 8)
    header(ws, r0 + 1, ["Case", "Source", "Report NPV ($)", "Engine NPV ($)", "Report annualised ($)",
                        "Engine annualised ($)", "Gap, annualised ($)", "Same sign"])
    ws.row_dimensions[r0 + 1].height = 30
    case_label = {
        "calf_loss_$5/female/yr": "Halve calf loss, $5 per female a year",
        "calf_loss_$7.50/female/yr": "Halve calf loss, $7.50 per female a year",
        "calf_loss_$10/female/yr": "Halve calf loss, $10 per female a year",
        "calf_loss_$50k_capital": "Halve calf loss, $50,000 once",
        "calf_loss_$75k_capital": "Halve calf loss, $75,000 once",
        "calf_loss_$100k_capital": "Halve calf loss, $100,000 once",
        "first_calf_heifer_feeding": "Feed first-calf heifers",
    }
    repro = dynamic.reproduction_rows()
    for i, r in enumerate(repro):
        rr = r0 + 2 + i
        put(ws, f"A{rr}", case_label[r["case"]])
        put(ws, f"B{rr}", r["source"].replace("[S17] ", ""), F_NOTE)
        for col, key in zip("CDEFG", ("published_npv", "model_npv", "published_annualised_npv", "model_annualised_npv",
                                      "annualised_gap")):
            put(ws, f"{col}{rr}", r[key], fmt=NUM0)
        put(ws, f"H{rr}", "yes" if r["same_sign"] else "no")
    rr = r0 + 2 + len(repro)
    put(ws, f"A{rr}", "Report values: Tables 80 and 82 of the Northern Gulf report [S17]. The calf loss benefit is about $1,000 a "
        "year high in every column, mostly timing (Y05); see the README.", F_NOTE)

    # C. 30-year path
    t0 = rr + 3
    section(ws, t0 - 1, "C. Year by year (S0 is the same baseline for every scenario)", last)
    labels = ["Year", "S0 AE", "S0 breeders joined", "S0 weaners"]
    for code in YBY_CODES:
        labels += [f"{code} {lab}" for _, lab in YBY_PATH]
    header(ws, t0, labels)
    ws.row_dimensions[t0].height = 42
    path = {(p["scenario"], p["year"]): p for p in paths}
    years = sorted({p["year"] for p in paths})
    for i, y in enumerate(years):
        rr = t0 + 1 + i
        base = path[("S1", y)]
        put(ws, f"A{rr}", y, fmt="0")
        for col, key in zip("BCD", ("ae_s0", "breeders_joined_s0", "weaners_s0")):
            put(ws, f"{col}{rr}", base[key], fmt=NUM0)
        for j, code in enumerate(YBY_CODES):
            for k, (key, _lab) in enumerate(YBY_PATH):
                put(ws, f"{L(5 + j * len(YBY_PATH) + k)}{rr}", path[(code, y)][key], fmt=NUM0)
    t_last = t0 + len(years)
    ws.freeze_panes = f"B{t0 + 1}"

    chart = LineChart()
    chart.title = "Cumulative change in net cash from S0, with 5% interest"
    chart.y_axis.title = "$"
    chart.x_axis.title = "Year"
    for j, code in enumerate(YBY_CODES):
        col = 5 + j * len(YBY_PATH) + len(YBY_PATH) - 1
        chart.add_data(Reference(ws, min_col=col, min_row=t0, max_row=t_last), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=t0 + 1, max_row=t_last))
    chart.height, chart.width = 9, 18
    ws.add_chart(chart, f"J{5}")
    return {"summary_first": 7, "repro_first": r0 + 2, "path_header": t0, "years": len(years)}


INT_NOTE = ("VALUES, NOT FORMULAS: written by the intervention library (src/herd/interventions.py, register I01 to I17 "
            "and J01 to J13) when the workbook is built. Inputs on this workbook do not change them; rebuild after "
            "changing the model.")
INT_COLUMNS = [("Intervention", None, None), ("Case", "case_type", None), ("Register", "register_ids", None),
               ("Annualised NPV ($ per year)", "annualised_npv", NUM0),
               ("Peak deficit with 5% interest ($)", "peak_deficit", NUM0),
               ("Payback year", "payback_year", "0"),
               ("Break-even cost ($ per female a year)", "break_even_per_female_yr", MONEY),
               ("Avoided t CO2e per year (annualised)", "annualised_avoided_t", NUM0),
               ("Cost of abatement ($ per t CO2e)", "cost_per_t", NUM0),
               ("Cost per t with the 4% baseline discount", "cost_per_t_with_4pc_discount", NUM0),
               ("Emissions intensity, year 30 (kg CO2e per kg)", "intensity_year30_kg_per_kg", NUM2)]


def build_interventions(wb):
    """Static values: Barkly intervention cases, abatement cost curve and the Katherine check."""
    ws = wb.create_sheet("Interventions")
    last = len(INT_COLUMNS)
    banner(ws, "Interventions: what each change returns, and what it costs to avoid a tonne of CO2e", None, last)
    put(ws, "A3", INT_NOTE, F_BANNER, fill=FILL_BANNER)
    for c in range(2, last + 1):
        ws.cell(row=3, column=c).fill = FILL_BANNER
    widths(ws, {"A": 50, "B": 14, "C": 16, **{L(4 + i): 15 for i in range(last - 3)}})

    rows = interventions.macc_rows()
    section(ws, 5, "A. Barkly interventions against S0, 50,000 AE, October 2026 prices, 30 years at 5% "
            "(fact_interventions.csv)", last)
    header(ws, 6, [c[0] for c in INT_COLUMNS])
    ws.row_dimensions[6].height = 54
    for i, r in enumerate(rows):
        rr = 7 + i
        put(ws, f"A{rr}", r["intervention"], F_BOLD if r["case_type"] == "base" else F_BASE)
        for j, (_lab, key, fmt) in enumerate(INT_COLUMNS[1:], start=2):
            v = r[key]
            if isinstance(v, float) and v != v:   # NaN: no emissions avoided
                v = "n/a"
            if key == "payback_year" and v is None:
                v = "never"
            put(ws, f"{L(j)}{rr}", v, fmt=fmt if not isinstance(v, str) else None)
    rr = 7 + len(rows)
    notes = ["Avoided t CO2e = S0 emissions intensity x the case's liveweight produced, less the case's emissions, each "
             "year (I16). Cost per t = minus the annualised NPV / annualised avoided t: a negative cost means the change "
             "pays for itself.",
             "No carbon income is counted. The beef herd management method closed on 30 September 2025; the carbon "
             f"price of ${interventions.BASE.accu_price:.2f} (C01) is a reference line only.",
             "Break-even cost: the most a method can cost per female a year before the change loses money. No proven "
             "method or cost exists for halving deaths or calf loss (I14, I15)."]
    for k, text in enumerate(notes):
        put(ws, f"A{rr + k}", text, F_NOTE)

    # B. MACC bars, cheapest first
    m0 = rr + len(notes) + 2
    section(ws, m0, "B. Abatement cost curve: cases that avoid emissions, cheapest first (fact_macc.csv)", last)
    header(ws, m0 + 1, ["Intervention", "Cost ($ per t CO2e)", "Avoided t CO2e per year", "Cumulative t CO2e"])
    ws.row_dimensions[m0 + 1].height = 30
    curve = sorted((r for r in rows if r["annualised_avoided_t"] > 0), key=lambda r: r["cost_per_t"])
    cum = 0.0
    for i, r in enumerate(curve):
        cum += r["annualised_avoided_t"]
        rr = m0 + 2 + i
        put(ws, f"A{rr}", r["intervention"])
        put(ws, f"B{rr}", r["cost_per_t"], fmt=NUM0)
        put(ws, f"C{rr}", r["annualised_avoided_t"], fmt=NUM0)
        put(ws, f"D{rr}", cum, fmt=NUM0)
    m_last = m0 + 1 + len(curve)
    put(ws, f"A{m_last + 1}", "Bars are drawn at equal width here; in Power BI use the avoided tonnes as the bar width.",
        F_NOTE)
    chart = BarChart()
    chart.type = "bar"
    chart.title = "Cost of abatement, $ per t CO2e (negative = pays for itself)"
    chart.add_data(Reference(ws, min_col=2, min_row=m0 + 1, max_row=m_last), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=m0 + 2, max_row=m_last))
    chart.legend = None
    chart.height, chart.width = 9, 18
    ws.add_chart(chart, f"F{m0}")

    # C. Katherine check
    k0 = max(m_last + 3, m0 + 20)
    section(ws, k0, "C. Checking the engine against a published study: Katherine starting herd, 7,400 AE, 2019 prices "
            "(register J01 to J13, V09, V10)", last)
    header(ws, k0 + 1, ["Case", "Report annualised ($)", "Engine annualised ($)", "Gap ($)", "Same sign",
                        "Report rank", "Engine rank"])
    ws.row_dimensions[k0 + 1].height = 30
    krows = interventions.katherine_rows()
    for i, r in enumerate(krows):
        rr = k0 + 2 + i
        put(ws, f"A{rr}", r["case"])
        for col, key in zip("BCD", ("published_annualised_npv", "model_annualised_npv", "gap")):
            put(ws, f"{col}{rr}", r[key], fmt=NUM0)
        put(ws, f"E{rr}", "yes" if r["same_sign"] else "no")
        put(ws, f"F{rr}", r["published_rank"], fmt="0")
        put(ws, f"G{rr}", r["model_rank"], fmt="0")
    rr = k0 + 2 + len(krows)
    put(ws, f"A{rr}", "Report values: Table 2 and section 6 of Chudleigh, Oxley and Bowen (2019) [S22]. The test is the "
        "direction and ranking of the cases, not the exact amount; see the README for the larger gaps.", F_NOTE)
    ws.freeze_panes = "B7"
    return {"cases_first": 7, "macc_first": m0 + 2, "katherine_first": k0 + 2}


def stage1_reference():
    """Python values for the stage 1 rows on the Checks sheet (AR5, default phase-in)."""
    ref = {}
    s0_total = em.inventory(BASE)["total"]
    for sc, code in zip(SCENARIOS, CODES):
        inv = em.inventory(sc)
        ref[code] = {"manure_ch4": inv["manure_ch4"], "n2o": inv["n2o"], "diesel": inv["diesel"], "total": inv["total"],
                     "intensity_total": em.intensity(inv), "intensity_excl": em.intensity(inv, exclude_live_export=True),
                     "ae_cap": sc.total_ae * s0_total / inv["total"]}
    for code in ECON_CODES:
        r = econ.evaluate(code)
        ref[code].update(npv=r["npv"], be_breeder=r["break_even_per_breeder_yr"])
    return ref


# ---------------------------------------------------------------- Scenarios
def build_scenarios(wb, R, EM):
    ws = wb.create_sheet("Scenarios")
    banner(ws, "Scenarios side by side",
           "Gross margin is shown only as a change from S0 (CLAUDE.md rule 5: deltas, not absolute profit).", 8)
    widths(ws, {"A": 56, "B": 20, "C": 14, "D": 14, "E": 14, "F": 14, "G": 14, "H": 14})
    S = {}
    section(ws, 4, "A. Results by scenario (levels)", 8)
    header(ws, 5, ["Measure", "Unit"] + CODES)
    for i, code in enumerate(CODES):
        put(ws, f"{L(3 + i)}6", SCEN_TEXT[code], F_NOTE, align=WRAP)
    ws.row_dimensions[6].height = 62
    put(ws, "A6", "What the scenario is", F_NOTE)
    levels = [("kg_lw_per_ae", "Liveweight produced per AE", "kg", NUM1),
              ("intensity_kgco2e_per_kglw", "Emissions intensity, all on-farm sources", "kg CO2e per kg liveweight", NUM2),
              ("t_co2e", "Total emissions, all on-farm sources", "t CO2e", NUM0),
              ("weaning_rate", "Weaning rate", "weaners per breeder joined", PCT)]
    em_row = {"intensity_kgco2e_per_kglw": EM["intensity_total"], "t_co2e": EM["total"]}
    r = 7
    for key, label, unit, fmt in levels:
        put(ws, f"A{r}", label); put(ws, f"B{r}", unit, F_NOTE)
        for i, c in enumerate(BASE_COLS):
            src = f"=Emissions!{c}{em_row[key]}" if key in em_row else f"=Model!{c}{R['res_' + key]}"
            put(ws, f"{L(3 + i)}{r}", src, fmt=fmt)
        S["lvl_" + key] = r
        r += 1
    put(ws, f"A{r}", "Self-replacing herd?");
    for i, c in enumerate(BASE_COLS):
        put(ws, f"{L(3 + i)}{r}", f"=Model!{c}{R['sr']}")
    S["sr"] = r
    r += 2
    section(ws, r, "B. Change from S0 (each scenario less S0)", 8)
    header(ws, r + 1, ["Measure", "Unit"] + CODES)
    r += 2
    gm = R["res_gm_per_ae"]
    deltas = [("gm", "Gross margin per AE", "$ per AE", DELTA_MONEY, lambda c: f"=Model!{c}{gm}-Model!$C{gm}"),
              ("lw", "Liveweight produced per AE", "kg", DELTA_NUM, None),
              ("int", "Emissions intensity", "kg CO2e per kg liveweight", "+0.00;-0.00;0.00", None),
              ("int_pct", "Emissions intensity", "% change", DELTA_PCT, None),
              ("tot", "Total emissions", "t CO2e", "+#,##0;-#,##0;0", None),
              ("tot_pct", "Total emissions", "% change", DELTA_PCT, None)]
    lv = {k: S["lvl_" + k] for k, *_ in levels}
    for key, label, unit, fmt, fn in deltas:
        put(ws, f"A{r}", label); put(ws, f"B{r}", unit, F_NOTE)
        for i in range(5):
            c = L(3 + i)
            if key == "gm":
                f = fn(BASE_COLS[i])
            elif key == "lw":
                f = f"={c}{lv['kg_lw_per_ae']}-$C{lv['kg_lw_per_ae']}"
            elif key == "int":
                f = f"={c}{lv['intensity_kgco2e_per_kglw']}-$C{lv['intensity_kgco2e_per_kglw']}"
            elif key == "int_pct":
                f = f"={c}{lv['intensity_kgco2e_per_kglw']}/$C{lv['intensity_kgco2e_per_kglw']}-1"
            elif key == "tot":
                f = f"={c}{lv['t_co2e']}-$C{lv['t_co2e']}"
            else:
                f = f"={c}{lv['t_co2e']}/$C{lv['t_co2e']}-1"
            put(ws, f"{c}{r}", f, fmt=fmt)
        S["d_" + key] = r
        r += 1
    put(ws, f"A{r}", "Intensity falls while total emissions barely move: the station stays fully stocked. "
        "Emissions count all on-farm sources (Emissions sheet, GWP set on Inputs section H).", F_NOTE)
    r += 2

    section(ws, r, "C. Where the S0 to S3 change comes from (two steps, in this order; the split depends on the order)", 8)
    header(ws, r + 1, ["Measure", "Unit", "Breeding and survival (S0 to S2)", "Culling (S2 to S3)", "Total (S0 to S3)",
                       "Share from breeding and survival", "Share from culling"])
    ws.row_dimensions[r + 1].height = 42
    r += 2
    steps = [("gm", "Gross margin per AE", "$ per AE", DELTA_MONEY, "gm_per_ae"),
             ("lw", "Liveweight produced per AE", "kg", DELTA_NUM, "kg_lw_per_ae"),
             ("int", "Emissions intensity", "kg CO2e per kg liveweight", "+0.00;-0.00;0.00", "intensity_kgco2e_per_kglw"),
             ("tot", "Total emissions", "t CO2e", "+#,##0;-#,##0;0", "t_co2e")]
    for key, label, unit, fmt, mkey in steps:
        sh, mr = ("Emissions", em_row[mkey]) if mkey in em_row else ("Model", R["res_" + mkey])
        put(ws, f"A{r}", label); put(ws, f"B{r}", unit, F_NOTE)
        put(ws, f"C{r}", f"={sh}!E{mr}-{sh}!C{mr}", fmt=fmt)
        put(ws, f"D{r}", f"={sh}!F{mr}-{sh}!E{mr}", fmt=fmt)
        put(ws, f"E{r}", f"=C{r}+D{r}", F_BOLD, fmt)
        put(ws, f"F{r}", f"=IF(E{r}=0,0,C{r}/E{r})", fmt="0%")
        put(ws, f"G{r}", f"=IF(E{r}=0,0,D{r}/E{r})", fmt="0%")
        S["step_" + key] = r
        r += 1
    put(ws, f"A{r}", "A share above 100% means the other step moves the opposite way (for gross margin, culling all empties slightly lowers it).", F_NOTE)
    ws.freeze_panes = "C6"
    return S


# ---------------------------------------------------------------- Costs
COST_ITEMS = [
    ("K01", "Pregnancy testing", "$ per head tested", "Head tested per payment"),
    ("K02", "Heifer management", "$ per heifer managed", "Heifers managed per payment"),
    ("K03", "Supplementation", "$ per head supplemented", "Head supplemented per payment"),
    ("K04", "Genetics", "$ per bull or per straw", "Bulls or straws bought per payment"),
    ("K05", "Extra labour", "$ per day", "Days per payment"),
    ("K06", "Record keeping", "$ per head recorded, or per system fee", "Head or fees per payment"),
]


def build_costs(wb, R, S):
    ws = wb.create_sheet("Costs")
    banner(ws, "Costs and net benefit calculator",
           "Unit costs are blank on purpose: enter your own. Nothing here is a quote or an estimate.", 9)
    widths(ws, {"A": 9, "B": 46, "C": 34, "D": 16, "E": 28, "F": 16, "G": 16, "H": 28, "I": 14})
    C = {}
    put(ws, "A4", "Scenario the gain comes from", F_BOLD)
    inp(ws, "D4", "S3")
    validate(ws, "D4", "list", items=f"=Inputs!$A${7}:$A${11}", message="Choose one of the scenario codes.")
    wb.defined_names["Chosen_Costs"] = DefinedName("Chosen_Costs", attr_text="'Costs'!$D$4")
    put(ws, "E4", '=INDEX(Inputs!$H$7:$H$11,MATCH(Chosen_Costs,Scen_Code,0))', F_NOTE)
    put(ws, "A5", "The gain is the chosen scenario less S0, as a change in gross margin per AE (before the costs below).", F_NOTE)

    section(ws, 7, "A. Cost items (annual cost = unit cost x number of units / years between payments)", 9)
    header(ws, 8, ["ID", "Cost item", "Unit", "Unit cost ($): enter your own", "Number of units (see unit)",
                   "Years between payments", "Annual cost ($)", "Status", ""])
    ws.row_dimensions[8].height = 42
    for i, (rid, item, unit, units_text) in enumerate(COST_ITEMS):
        r = 9 + i
        put(ws, f"A{r}", rid, F_BOLD); put(ws, f"B{r}", item)
        put(ws, f"C{r}", f"{unit}; units = {units_text.lower()}", F_NOTE, align=WRAP)
        inp(ws, f"D{r}", None, MONEY); inp(ws, f"E{r}", None, NUM0); inp(ws, f"F{r}", None, "0.0")
        put(ws, f"G{r}", f'=IF(OR(D{r}="",E{r}=""),0,D{r}*E{r}/IF(OR(F{r}="",F{r}=0),1,F{r}))', fmt=MONEY)
        put(ws, f"H{r}", f'=IF(OR(D{r}="",E{r}=""),"enter your own","entered")', F_NOTE)
    validate(ws, "D9:D14", "decimal", 0, 100_000_000, "Enter a cost of zero or more.", allow_blank=True)
    validate(ws, "E9:E14", "decimal", 0, 100_000_000, "Enter a number of units of zero or more.", allow_blank=True)
    validate(ws, "F9:F14", "decimal", 1, 50, "Enter years between payments from 1 to 50 (leave blank for every year).", allow_blank=True)
    put(ws, "A15", "Blank years between payments counts as 1 (paid every year). A row with no unit cost or no units counts as zero. "
        "Enter whole-station quantities, not per-AE quantities.", F_NOTE)
    put(ws, "B16", "Total annual cost ($)", F_BOLD)
    put(ws, "G16", "=SUM(G9:G14)", F_BOLD, MONEY)
    C["total"] = 16

    section(ws, 18, "B. Net benefit (change from S0, per year)", 9)
    gm = R["res_gm_per_ae"]
    cols = f"Model!$C${R['code_row']}:$G${R['code_row']}"
    pick = lambda key: f"INDEX(Model!$C${R['res_' + key]}:$G${R['res_' + key]},MATCH(Chosen_Costs,{cols},0))"
    rows = [
        (19, "Gross margin gain per AE (chosen scenario less S0)", f"={pick('gm_per_ae')}-Model!$C${gm}", DELTA_MONEY, "gain"),
        (20, "Annual cost per AE", "=G16/Total_AE", MONEY, "cost_ae"),
        (21, "Net benefit per AE = gain per AE less annual cost per AE", "=G19-G20", DELTA_MONEY, "net_ae"),
        (22, "Total annual net benefit ($)", "=G21*Total_AE", '+$#,##0;-$#,##0;$0', "net_total"),
        (24, "Break-even annual cost per AE (the most that can be spent before net benefit reaches zero)", "=G19", MONEY, "be_ae"),
        (25, "The same break-even as a total ($ per year, whole station)", "=G24*Total_AE", '$#,##0', "be_total"),
        (26, "Breeders joined, chosen scenario (head)", f"={pick('breeders_joined')}", NUM0, "joined"),
        (27, "The same break-even per breeder joined ($ per breeder per year)", "=G25/G26", MONEY, "be_breeder"),
        (28, "Your annual cost per breeder joined, for comparison ($)", "=G16/G26", MONEY, "cost_breeder"),
    ]
    for r, label, f, fmt, key in rows:
        put(ws, f"B{r}", label, F_BOLD if key in ("net_ae", "be_ae") else F_BASE, align=WRAP)
        put(ws, f"G{r}", f, F_BOLD if key in ("net_ae", "be_ae") else F_BASE, fmt)
        ws.row_dimensions[r].height = 28
        C[key] = r
    put(ws, "B23", "Break-even", F_BOLD)
    put(ws, "A29", "Per AE and per breeder joined are two ways to show one total: break-even per AE x total AE = break-even per breeder x breeders joined.", F_NOTE)
    section(ws, 31, "C. Read this before using the numbers", 9)
    notes = [
        "Benefits of single measures cannot be added together. Each scenario is a package: S2 changes pregnancy, calf loss and breeder survival at once, and S1 changes only culling.",
        "Do not add the gain from S1 to the gain from S2, and do not split one scenario's gain across cost lines. Use one scenario at a time, with the total cost of delivering that whole package.",
        "The gain is modelled change in gross margin for a representative station at steady state. It already deducts the direct cattle cost per head (F05) and bull purchases.",
        "Costs are not matched to benefits line by line, so a cost item cannot be judged on its own here.",
    ]
    for i, t in enumerate(notes):
        put(ws, f"A{32 + i}", t, F_BASE)
    return C


# ---------------------------------------------------------------- Stress test
def build_stress(wb, R, C, EM):
    ws = wb.create_sheet("Stress test")
    banner(ws, "Stress test: does the gain hold in a bad year?",
           "Static test of a steady-state model. It does not show destocking or recovery after a drought.", 6)
    widths(ws, {"A": 62, "B": 18, "C": 16, "D": 16, "E": 16, "F": 60})
    put(ws, "A4", "S0 is compared with the scenario chosen on the Costs sheet, under the same conditions in each column.", F_BASE)
    put(ws, "A5", "Scenario compared with S0", F_BOLD)
    put(ws, "C5", "=Chosen_Costs", F_BOLD)
    header(ws, 7, ["Measure", "Unit", "Normal", "Low price", "Poor season", "Basis"])
    col_map = {"C": ("C", None), "D": ("H", "I"), "E": ("J", "K")}   # sheet col -> (S0 model col, chosen model col)
    codes = f"Model!$C${R['code_row']}:$G${R['code_row']}"
    S = {}

    def chosen_normal(key):
        return f"INDEX(Model!$C${R[key]}:$G${R[key]},MATCH(Chosen_Costs,{codes},0))"

    def s0_ref(col, key):
        return f"Model!{col_map[col][0]}{R[key]}"

    def sel_ref(col, key):
        m = col_map[col][1]
        return chosen_normal(key) if m is None else f"Model!{m}{R[key]}"

    section(ws, 8, "Conditions applied to both S0 and the chosen scenario", 6)
    cond_rows = [("p_steer", "Steer price", "$ per kg", MONEY, "T01 (Low price); F01 otherwise"),
                 ("preg_mature", "Pregnancy rate, mature cows (S0)", "fraction", PCT, "T02 cuts every pregnancy rate"),
                 ("mort_mature", "Breeder mortality, cows 4 and over (S0)", "fraction per year", PCT, "T03 adds to breeder mortality"),
                 ("mort_youngstock", "Youngstock mortality", "fraction per year", PCT, "T04 (Poor season); M01 otherwise")]
    r = 9
    for key, label, unit, fmt, basis in cond_rows:
        put(ws, f"A{r}", label); put(ws, f"B{r}", unit, F_NOTE); put(ws, f"F{r}", basis, F_NOTE)
        for c in "CDE":
            put(ws, f"{c}{r}", f"={s0_ref(c, key)}", fmt=fmt)
        r += 1
    r += 1
    section(ws, r, "Change from S0 to the chosen scenario, under each condition", 6)
    r += 1
    for lab, key in (("Self-replacing herd, S0?", "S0"), ("Self-replacing herd, chosen scenario?", "SEL")):
        put(ws, f"A{r}", lab)
        for c in "CDE":
            put(ws, f"{c}{r}", f"={s0_ref(c, 'sr')}" if key == "S0" else f"={sel_ref(c, 'sr')}")
        S["sr_" + key] = r
        r += 1
    put(ws, f"F{r - 2}", "If either herd is No, the results are shown as n/a: the model needs surplus heifers", F_NOTE)
    ok = lambda c: f'AND({c}{S["sr_S0"]}="Yes",{c}{S["sr_SEL"]}="Yes")'
    items = [("gain", "Gross margin gain per AE", "$ per AE", DELTA_MONEY, "gm_per_ae", 0),
             ("lw", "Liveweight produced per AE", "kg", DELTA_NUM, "kg_lw_per_ae", 0),
             ("int", "Emissions intensity, all on-farm sources", "kg CO2e per kg liveweight", "+0.00;-0.00;0.00", "intensity_kgco2e_per_kglw", 0),
             ("tot", "Total emissions, all on-farm sources", "t CO2e", "+#,##0;-#,##0;0", "t_co2e", 0)]
    em_row = {"intensity_kgco2e_per_kglw": EM["intensity_total"], "t_co2e": EM["total"]}

    def em_ref(c, mkey, chosen):
        er = em_row[mkey]
        if not chosen:
            return f"Emissions!{col_map[c][0]}{er}"
        m = col_map[c][1]
        return f"INDEX(Emissions!$C${er}:$G${er},MATCH(Chosen_Costs,{codes},0))" if m is None else f"Emissions!{m}{er}"

    for key, label, unit, fmt, mkey, _ in items:
        put(ws, f"A{r}", label); put(ws, f"B{r}", unit, F_NOTE)
        for c in "CDE":
            if mkey in em_row:
                put(ws, f"{c}{r}", f'=IF({ok(c)},{em_ref(c, mkey, True)}-{em_ref(c, mkey, False)},"n/a")', fmt=fmt)
            else:
                put(ws, f"{c}{r}", f'=IF({ok(c)},{sel_ref(c, "res_" + mkey)}-{s0_ref(c, "res_" + mkey)},"n/a")', fmt=fmt)
        S[key] = r
        r += 1
    put(ws, f"F{S['int']}", "Intensity and total emissions are shown together on purpose", F_NOTE)
    put(ws, f"A{r}", "Annual cost per AE (Costs sheet, the same in every condition)"); put(ws, f"B{r}", "$ per AE", F_NOTE)
    for c in "CDE":
        put(ws, f"{c}{r}", f"=Costs!$G${C['cost_ae']}", fmt=MONEY)
    S["cost"] = r; r += 1
    put(ws, f"A{r}", "Net benefit per AE", F_BOLD); put(ws, f"B{r}", "$ per AE", F_NOTE)
    for c in "CDE":
        put(ws, f"{c}{r}", f'=IF(ISNUMBER({c}{S["gain"]}),{c}{S["gain"]}-{c}{S["cost"]},"n/a")', F_BOLD, DELTA_MONEY)
    S["net"] = r; r += 1
    put(ws, f"A{r}", "Does the net benefit stay above zero?")
    for c in "CDE":
        put(ws, f"{c}{r}", f'=IF(ISNUMBER({c}{S["net"]}),IF({c}{S["net"]}>0,"Yes","No"),"n/a")')
    S["holds"] = r; r += 1
    put(ws, f"A{r}", "Break-even annual cost per AE (gain per AE in this condition)"); put(ws, f"B{r}", "$ per AE", F_NOTE)
    for c in "CDE":
        put(ws, f"{c}{r}", f"={c}{S['gain']}", fmt=MONEY)
    S["be"] = r
    r += 2
    notes = ["Gross margin is shown only as a change between two herds under the same conditions, never as absolute profit.",
             "This is a static test of a steady-state model. It does not show destocking, herd rebuilding or recovery after a drought, so a poor season here is a lower steady state, not a drought year.",
             "Condition values T01 to T04 are on the Inputs sheet and in the register. T01 and T04 reuse values the register already tested; T02 and T03 are assumptions.",
             "While the Costs sheet has no unit costs, net benefit equals the gain."]
    for t in notes:
        put(ws, f"A{r}", t, F_NOTE)
        r += 1
    return S


def link_model_totals(wb, R, EM):
    """Fill the Model results rows for all on-farm sources from the Emissions sheet (built after Model)."""
    ws = wb["Model"]
    for c in CASE_COLS:
        put(ws, f"{c}{R['res_t_co2e_all']}", f"=Emissions!{c}{EM['total']}", fmt=NUM0)
        put(ws, f"{c}{R['res_intensity_all']}", f"=Emissions!{c}{EM['intensity_total']}", fmt=NUM2)


# ---------------------------------------------------------------- Checks
def model_results(sc):
    """Python run() for one case plus total emissions and intensity over all on-farm sources (AR5)."""
    res = run(sc)
    inv = em.inventory(sc, res=res)
    return {**res, "t_co2e_all": inv["total"], "intensity_all": em.intensity(inv)}


def python_reference():
    """Python run() results for every scenario under every condition."""
    ref = {}
    for sc, code in zip(SCENARIOS, CODES):
        for cond in stress.CONDITIONS:
            try:
                res = model_results(stress.apply_condition(sc, cond))
                ref[(code, cond)] = {k: res[k] for k, *_ in RESULTS}
            except ValueError:
                ref[(code, cond)] = None   # not self-replacing: Python stops with an error
    return ref


def build_checks(wb, R, S, EM=None, X=None):
    ws = wb.create_sheet("Checks")
    banner(ws, "Checks: Excel results against the Python model",
           "Python values are static numbers written when the workbook was built (python -m herd.workbook). "
           "Rebuild after changing model.py.", 10)
    widths(ws, {"A": 30, "B": 8, "C": 12, "D": 46, "E": 16, "F": 16, "G": 14, "H": 12, "I": 12, "J": 9, "K": 3, "L": 16,
                **{L(13 + i): 14 for i in range(len(RESULTS))}})
    ref = python_reference()
    ref_keys = [(c, cond) for c in CODES for cond in stress.CONDITIONS]
    # reference table (right-hand side)
    put(ws, "L5", "Python reference values (static)", F_BOLD)
    header(ws, 6, ["Key (scenario|condition)"] + [lab for _, lab, *_ in RESULTS], first_col=12)
    ws.row_dimensions[6].height = 54
    ref_first = 7
    for i, key in enumerate(ref_keys):
        r = ref_first + i
        put(ws, f"L{r}", f"{key[0]}|{key[1]}")
        data = ref[key]
        for j, (mkey, *_rest) in enumerate(RESULTS):
            put(ws, f"{L(13 + j)}{r}", data[mkey] if data else "not self-replacing")
    ref_last = ref_first + len(ref_keys) - 1
    refrng = lambda j: f"${L(13 + j)}${ref_first}:${L(13 + j)}${ref_last}"
    keyrng = f"$L${ref_first}:$L${ref_last}"

    put(ws, "A4", "Overall", F_BOLD)
    header(ws, 6, ["Case", "Code", "Condition", "Measure", "Excel (live)", "Python (static)", "Difference",
                   "Relative", "Tolerance", "Result"])
    r = 7
    first = r
    for (code, cond), c in zip(CASES, CASE_COLS):
        for j, (mkey, label, fmt, is_count) in enumerate(RESULTS):
            put(ws, f"A{r}", f"=Model!{c}$5")
            put(ws, f"B{r}", f"=Model!{c}$6")
            put(ws, f"C{r}", f"=Model!{c}$7")
            put(ws, f"D{r}", label)
            put(ws, f"E{r}", f"=Model!{c}{R['res_' + mkey]}", fmt=fmt if fmt != PCT else "0.0000")
            put(ws, f"F{r}", f'=INDEX({refrng(j)},MATCH(B{r}&"|"&C{r},{keyrng},0))', fmt=fmt if fmt != PCT else "0.0000")
            put(ws, f"G{r}", f'=IF(ISNUMBER(F{r}),E{r}-F{r},"n/a")', fmt="0.0000")
            put(ws, f"H{r}", f'=IF(ISNUMBER(F{r}),IF(F{r}=0,0,G{r}/F{r}),"n/a")', fmt="0.0000%")
            floor = 0.5 if is_count else 0
            put(ws, f"I{r}", f'=IF(ISNUMBER(F{r}),MAX(Check_Tol*ABS(F{r}),{floor}),"n/a")', fmt="0.0000")
            put(ws, f"J{r}", f'=IF(ISNUMBER(F{r}),IF(ABS(G{r})<=I{r},"PASS","FAIL"),IF(Model!{c}${R["sr"]}="No","PASS","FAIL"))', F_BOLD)
            r += 1
    last_case_row = r - 1
    # decomposition rows
    dec = decompose()
    put(ws, f"A{r}", "Two-step split (Scenarios sheet section C)", F_BOLD)
    r += 1
    cell_of = {("gm_per_ae", 1): "C", ("gm_per_ae", 2): "D", ("kg_lw_per_ae", 1): "C", ("kg_lw_per_ae", 2): "D",
               ("intensity_kgco2e_per_kglw", 1): "C", ("intensity_kgco2e_per_kglw", 2): "D"}
    step_row = {"gm_per_ae": S["step_gm"], "kg_lw_per_ae": S["step_lw"], "intensity_kgco2e_per_kglw": S["step_int"]}
    for d in dec:
        col = cell_of[(d["metric_key"], d["step_order"])]
        put(ws, f"A{r}", "Scenarios sheet")
        put(ws, f"D{r}", f"{d['metric']}: {d['step']}")
        put(ws, f"E{r}", f"=Scenarios!{col}{step_row[d['metric_key']]}", fmt="0.0000")
        put(ws, f"F{r}", d["change"], fmt="0.0000")
        put(ws, f"G{r}", f"=E{r}-F{r}", fmt="0.0000")
        put(ws, f"H{r}", f"=IF(F{r}=0,0,G{r}/F{r})", fmt="0.0000%")
        put(ws, f"I{r}", f"=MAX(Check_Tol*ABS(F{r}),0)", fmt="0.0000")
        put(ws, f"J{r}", f'=IF(ABS(G{r})<=I{r},"PASS","FAIL")', F_BOLD)
        r += 1
    if EM is not None:
        r = stage1_checks(ws, r, EM, X)
    last = r - 1
    put(ws, "B4", f'=IF(COUNTIF(J{first}:J{last},"FAIL")=0,"ALL PASS","CHECK FAILS")', F_BOLD)
    put(ws, "C4", f'=COUNTIF(J{first}:J{last},"PASS")&" pass, "&COUNTIF(J{first}:J{last},"FAIL")&" fail, tolerance "&TEXT(Check_Tol,"0.0%")', F_BASE)
    put(ws, "D4", "Chosen-scenario rows follow the scenario selected on the Costs sheet.", F_NOTE)
    ws.freeze_panes = "E7"
    return {"first": first, "last": last}


def stage1_checks(ws, r, EM, X):
    """Rows comparing the Emissions and Economics sheets with Python (AR5, default phase-in)."""
    ref = stage1_reference()
    put(ws, f"A{r}", "Emissions and Economics sheets (GWP set AR5, default phase-in)", F_BOLD)
    r += 1
    items = [(code, key, label, f"=Emissions!{L(3 + i)}{EM[key]}")
             for i, code in enumerate(CODES) for key, label, _fmt in EM_RESULTS]
    items += [(code, key, label, f"=Economics!{L(3 + j)}{X[key]}")
              for j, code in enumerate(ECON_CODES)
              for key, label in (("npv", "Net present value of the change ($)"),
                                 ("be_breeder", "Break-even cost per breeder per year ($)"))]
    for code, key, label, formula in items:
        put(ws, f"A{r}", "Emissions sheet" if formula.startswith("=Emissions") else "Economics sheet")
        put(ws, f"B{r}", code)
        put(ws, f"D{r}", label)
        put(ws, f"E{r}", formula, fmt="0.0000")
        put(ws, f"F{r}", ref[code][key], fmt="0.0000")
        put(ws, f"G{r}", f"=E{r}-F{r}", fmt="0.0000")
        put(ws, f"H{r}", f"=IF(F{r}=0,0,G{r}/F{r})", fmt="0.0000%")
        put(ws, f"I{r}", f"=MAX(Check_Tol*ABS(F{r}),0)", fmt="0.0000")
        put(ws, f"J{r}", f'=IF(ABS(G{r})<=I{r},"PASS","FAIL")', F_BOLD)
        r += 1
    return r


# ---------------------------------------------------------------- Summary
def build_summary(wb, R, S, C, ST):
    ws = wb.create_sheet("Summary", 0)
    banner(ws, "Herd efficiency model: summary", None, 7)
    widths(ws, {"A": 44, "B": 24, "C": 16, "D": 16, "E": 16, "F": 14, "G": 14})
    put(ws, "A3", "Pick a scenario in the yellow cell. It is compared with S0, the baseline.", F_NOTE)
    put(ws, "A4", "Scenario to compare with S0", F_BOLD)
    inp(ws, "C4", "S3")
    validate(ws, "C4", "list", items="=Inputs!$A$7:$A$11", message="Choose one of the scenario codes.")
    wb.defined_names["Chosen_Summary"] = DefinedName("Chosen_Summary", attr_text="'Summary'!$C$4")
    put(ws, "D4", "=INDEX(Inputs!$H$7:$H$11,MATCH(Chosen_Summary,Scen_Code,0))", F_NOTE)
    header(ws, 6, ["Measure", "Unit", "S0", "Selected", "Change", "Change %"])
    pick = lambda mkey: f"INDEX(Scenarios!$C${S['lvl_' + mkey]}:$G${S['lvl_' + mkey]},MATCH(Chosen_Summary,Scen_Code,0))"
    gm = f"INDEX(Scenarios!$C${S['d_gm']}:$G${S['d_gm']},MATCH(Chosen_Summary,Scen_Code,0))"
    put(ws, "A7", "Gross margin per AE"); put(ws, "B7", "$ per AE", F_NOTE)
    put(ws, "C7", "change only", F_NOTE); put(ws, "D7", "change only", F_NOTE)
    put(ws, "E7", f"={gm}", F_BOLD, DELTA_MONEY); put(ws, "F7", "n/a", F_NOTE)
    rows = [(8, "Liveweight produced per AE", "kg", "kg_lw_per_ae", NUM1, DELTA_NUM),
            (9, "Emissions intensity, all on-farm sources", "kg CO2e per kg liveweight", "intensity_kgco2e_per_kglw", NUM2, "+0.00;-0.00;0.00"),
            (10, "Total emissions, all on-farm sources", "t CO2e", "t_co2e", NUM0, "+#,##0;-#,##0;0")]
    for r, label, unit, mkey, fmt, dfmt in rows:
        put(ws, f"A{r}", label, F_BOLD if r in (9, 10) else F_BASE); put(ws, f"B{r}", unit, F_NOTE)
        put(ws, f"C{r}", f"=Scenarios!$C${S['lvl_' + mkey]}", fmt=fmt)
        put(ws, f"D{r}", f"={pick(mkey)}", fmt=fmt)
        put(ws, f"E{r}", f"=D{r}-C{r}", F_BOLD, dfmt)
        put(ws, f"F{r}", f"=IF(C{r}=0,0,D{r}/C{r}-1)", fmt=DELTA_PCT)
    put(ws, "A11", "Intensity and total emissions are shown together: a better herd lowers intensity but not total emissions.", F_NOTE)
    put(ws, "A12", f'="Selected scenario: intensity "&{signed_text("F9", "0.0%", False)}&", total emissions "&{signed_text("F10", "0.0%", False)}&"."', F_BOLD)
    put(ws, "A13", "Self-replacing herd?"); put(ws, "C13", f"=INDEX(Scenarios!$C${S['sr']}:$G${S['sr']},MATCH(Chosen_Summary,Scen_Code,0))")
    put(ws, "A14", "Gross margin is shown only as a change (rule: deltas between scenarios, not absolute profit).", F_NOTE)

    section(ws, 16, "Three questions this workbook answers", 7)
    put(ws, "A17", "1. What should we do first?", F_BOLD)
    gm_row = S["step_gm"]
    breeding, culling = signed_text(f"Scenarios!C{gm_row}"), signed_text(f"Scenarios!D{gm_row}")
    put(ws, "B17", f'="Better breeding and survival (S0 to S2): "&{breeding}&" per AE. Then culling all empties (S2 to S3): "&{culling}&" per AE."')
    put(ws, "A18", "2. How much can we spend?", F_BOLD)
    put(ws, "B18", f'="Break-even annual cost for "&Chosen_Costs&": $"&TEXT(Costs!G{C["be_ae"]},"0.00")&" per AE, or $"&TEXT(Costs!G{C["be_total"]},"#,##0")&" a year in total (Costs sheet)."')
    put(ws, "A19", "3. Does it hold in a bad year?", F_BOLD)
    net = lambda c: signed_text(f"'Stress test'!{c}{ST['net']}")
    put(ws, "B19", f'="Net benefit per AE for "&Chosen_Costs&": normal "&{net("C")}&", low price "&{net("D")}&", poor season "&{net("E")}&" (Stress test sheet)."')
    put(ws, "A20", "While the Costs sheet has no unit costs, net benefit equals the gain.", F_NOTE)

    chart = BarChart()
    chart.type = "col"
    chart.title = "Change from S0 (%): emissions intensity and total emissions"
    chart.y_axis.title = "Change from S0"
    chart.y_axis.number_format = "0%"
    sc = wb["Scenarios"]
    for key, title in (("d_int_pct", "Emissions intensity"), ("d_tot_pct", "Total emissions")):
        ref = Reference(sc, min_col=4, max_col=7, min_row=S[key])
        chart.add_data(ref, from_rows=True, titles_from_data=False)
    from openpyxl.chart.series import SeriesLabel
    chart.series[0].tx = SeriesLabel(v="Emissions intensity")
    chart.series[1].tx = SeriesLabel(v="Total emissions")
    chart.set_categories(Reference(sc, min_col=4, max_col=7, min_row=5))
    chart.roundedCorners = False
    chart.legend.overlay = False
    chart.title.overlay = False
    chart.y_axis.title.overlay = False
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.height, chart.width = 8.5, 17
    ws.add_chart(chart, "A22")
    put(ws, "A41", "Chart: all scenarios against S0. Simulated, representative data.", F_NOTE)
    return ws


# ---------------------------------------------------------------- Practice data
def build_practice(wb):
    ws = wb.create_sheet("Practice data")
    put(ws, "A1", "SYNTHETIC PRACTICE DATA: invented muster records for PivotTable practice. Not from any real property.", F_BANNER, fill=FILL_BANNER)
    for c in range(2, 10):
        ws.cell(row=1, column=c).fill = FILL_BANNER
    put(ws, "A2", "One row per cow per year. Build your own PivotTable from row 5 down; no PivotTable is included. Some entries contain errors on purpose.", F_NOTE)
    rows = practice.make_practice_records()
    header(ws, 5, practice.COLUMNS)
    for i, rec in enumerate(rows):
        for j, key in enumerate(practice.COLUMNS):
            cell = ws.cell(row=6 + i, column=1 + j, value=rec[key])
            cell.font = F_BASE
    ws.auto_filter.ref = f"A5:{L(len(practice.COLUMNS))}{5 + len(rows)}"
    ws.freeze_panes = "A6"
    widths(ws, {"A": 14, "B": 11, "C": 8, "D": 14, "E": 16, "F": 16, "G": 12, "H": 9, "I": 11})
    return rows


def build(path=OUT):
    wb = Workbook()
    wb.properties.creator = "herd.workbook (representative model)"
    wb.properties.title = "Herd efficiency model (simulated, representative data)"
    refs = build_inputs(wb)
    R = build_model(wb, refs)
    EM = build_emissions(wb, R, refs)
    link_model_totals(wb, R, EM)
    S = build_scenarios(wb, R, EM)
    X = build_economics(wb, R)
    build_year_by_year(wb)
    build_interventions(wb)
    C = build_costs(wb, R, S)
    ST = build_stress(wb, R, C, EM)
    build_checks(wb, R, S, EM, X)
    build_summary(wb, R, S, C, ST)
    build_practice(wb)
    wb._sheets = [wb[n] for n in SHEET_ORDER]
    wb.active = 0
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


if __name__ == "__main__":
    print("wrote", build())
