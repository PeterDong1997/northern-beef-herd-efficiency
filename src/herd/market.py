"""Checks of the model against market prices (local MLA data) and farm survey data (ABARES).

Nothing here changes a model parameter. The price stress test reruns the 30-year engine (herd.dynamic) for S3
against S0 at each historical year's real price level, and reports changes from S0, never absolute profit.

The MLA price tables, views and results are built only when raw MLA data is present locally, and are never
committed: MLA's terms limit the data to personal use. The survey comparison (v_barkly_benchmark) uses only
public CC BY 4.0 data and is committed. Modelled data are for a representative Barkly breeding station.

Register IDs: P01 to P13 (docs/assumptions_register.md).
"""
from dataclasses import replace
from statistics import median

import pandas as pd

from herd import dynamic, econ
from herd.model import BASE, run

COMPARISON_START = 2016          # P03 first year of the ratio comparison and of the survey comparison
LOW_VOLUME_HEAD = 100            # P04 a day with fewer head than this is a low-volume day (data quality setting)
STRESS_REFERENCE = "latest full year"   # P06 the year whose real price level equals the model's F01
STRESS_SCALED = ("p_steer", "bull_price")   # P07 F01 and F04 scale together, as in R05; F02 and F03 follow as ratios
RSE_RELIABLE = 25                # P11 survey RSE up to this is "reliable" (%, data quality setting)
RSE_CAUTION = 50                 # P11 above this is "unreliable"; between the two is "use with caution"
BARKLY_REGION = "NT Barkly Tablelands"   # P13 the ABARES region compared with the model
DQ_MAX_GAP_DAYS = 14             # P12 longest gap between published dates for one indicator (data quality setting)
DQ_PRICE_RANGE = (20, 3000)      # P12 plausible indicator values, c/kg (data quality setting)


def rse_flag(rse):
    """Reliability label for a survey figure (P11). A derived figure takes the worst RSE of its components (P10)."""
    if rse is None or pd.isna(rse):
        return "no estimate"
    rse = abs(rse)   # the ABARES file gives a negative RSE for a negative estimate
    return "reliable" if rse <= RSE_RELIABLE else "use with caution" if rse <= RSE_CAUTION else "unreliable"


def worst_rse(*components):
    """P10: the largest component RSE; None if any component has no RSE. Conservative: no covariance is published."""
    if any(c is None or pd.isna(c) for c in components):
        return None
    return max(abs(c) for c in components)


def stress_case(code="S3", price_factor=1.0, years=econ.YEARS):
    """S0 to a scenario on the dynamic engine with F01 and F04 scaled by price_factor (P07).

    At a factor of 1 this equals dynamic.barkly_case(code). The break-even cost per breeder per year is the
    annualised NPV divided by S0's breeders joined, the same definition as econ.evaluate.
    """
    prices = {f: getattr(BASE, f) * price_factor for f in STRESS_SCALED}
    base_sc, case_sc = replace(BASE, **prices), replace(econ.scenario(code), **prices)
    first, full = econ.PHASE_IN[code]
    base_p, target_p = dynamic.from_scenario(base_sc), dynamic.from_scenario(case_sc)
    start = dynamic.steady_state(base_p)
    base_rows, _ = dynamic.project(lambda t: base_p, start, years)
    case_rows, _ = dynamic.project(lambda t: base_p.blend(target_p, econ.ramp(t, first, full)), start, years)
    r = dynamic.appraise(base_rows, case_rows)
    return {"scenario": code, "price_factor": price_factor, **prices, "npv": r["npv"],
            "annualised_npv": r["annualised_npv"],
            "break_even_per_breeder_yr": r["annualised_npv"] / run(base_sc)["breeders_joined"]}


def price_stress(annual, code="S3"):
    """One row per full price year: the real weighted steer price relative to the latest full year (P06), and the
    S3 appraisal at that price level. `annual` has year, full_year, steer_weighted and cpi_mean (v_price_annual)."""
    full = annual[annual.full_year & annual.steer_weighted.notna() & annual.cpi_mean.notna()].sort_values("year")
    if full.empty:
        raise ValueError("no full price year with a steer price and a CPI value")
    real = full.steer_weighted / full.cpi_mean
    index = real / real.iloc[-1]
    rows = []
    for (_, a), factor in zip(full.iterrows(), index):
        r = stress_case(code, factor)
        rows.append({"price_year": int(a.year), "steer_weighted_c_per_kg": a.steer_weighted, "cpi_mean": a.cpi_mean,
                     "real_price_index": factor, "price_factor": factor, "p_steer_model": r["p_steer"],
                     "bull_price_model": r["bull_price"], "s3_annualised_npv": r["annualised_npv"],
                     "s3_npv": r["npv"], "s3_break_even_per_breeder_yr": r["break_even_per_breeder_yr"]})
    out = pd.DataFrame(rows)
    ref = out.s3_annualised_npv.iloc[-1]
    out["s3_annualised_npv_vs_reference"] = out.s3_annualised_npv - ref
    out["gain_positive"] = out.s3_annualised_npv > 0
    return out


def ratio_summary(annual, start=COMPARISON_START):
    """Median and range of the weighted and plain ratios over full years from `start`, with F02 and F03 beside them."""
    d = annual[annual.full_year & (annual.year >= start)]
    rows = []
    for name, col, ref in (("heifer / steer", "heifer_over_steer", annual.f02.iloc[0]),
                           ("cull cow / steer", "cow_over_steer", annual.f03.iloc[0])):
        for basis in ("weighted", "plain"):
            v = d[f"{col}_{basis}"].dropna()
            rows.append({"ratio": name, "basis": basis, "model": ref, "median": median(v), "min": v.min(),
                         "max": v.max(), "years": len(v), "first_year": int(d.year.min()), "last_year": int(d.year.max())})
    return pd.DataFrame(rows)


def main():
    """Print the local MLA comparison from the warehouse. LOCAL OUTPUT: not for publication (MLA terms)."""
    import duckdb
    from herd.warehouse import DB
    con = duckdb.connect(str(DB), read_only=True)
    try:
        annual = con.execute("SELECT * FROM v_price_annual").df()
    except duckdb.CatalogException:
        raise SystemExit("No MLA tables in the warehouse. Run python -m herd.ingest_mla, then python -m herd.warehouse.")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print("LOCAL OUTPUT FROM MLA DATA: NOT FOR PUBLICATION (MLA terms: personal use)\n")
    print(annual.round(3).to_string(index=False))
    print(ratio_summary(annual).round(3).to_string(index=False))
    print(con.execute("SELECT * FROM v_price_stress").df().round(2).to_string(index=False))


if __name__ == "__main__":
    main()
