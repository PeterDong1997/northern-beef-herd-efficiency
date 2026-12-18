"""Export tidy CSVs for Power BI (star-schema style)."""
from dataclasses import replace, asdict
from pathlib import Path
import pandas as pd
from herd.decompose import decompose
from herd.model import run, SCENARIOS, BASE, ACHIEVABLE, GWP_CH4, annual_ch4_kg, ae, W
from herd import emissions as em
OUT = Path(__file__).resolve().parents[2] / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)
res = [run(s) for s in SCENARIOS]
# fact_scenario: t_co2e and intensity count all on-farm sources (AR5); the enteric-only values follow at the end
rows=[]
for sc,r in zip(SCENARIOS,res):
    row={k:v for k,v in r.items() if not k.startswith("_")}
    inv=em.inventory(sc,res=r)
    row.update(t_co2e_enteric=row["t_co2e"],intensity_enteric_kgco2e_per_kglw=row["intensity_kgco2e_per_kglw"])
    row.update(t_co2e=inv["total"],intensity_kgco2e_per_kglw=em.intensity(inv))
    rows.append(row)
pd.DataFrame(rows).to_csv(OUT / "fact_scenario.csv", index=False)
# fact_herd_class: scenario x class
rows=[]
for r in res:
    for c,h in r["_heads"].items():
        rows.append({"scenario":r["scenario"],"class":c,"head":round(h),"t_ch4":r["_ch4"][c],"t_co2e":r["_ch4"][c]*GWP_CH4})
pd.DataFrame(rows).to_csv(OUT / "fact_herd_class.csv", index=False)
# dim_class
pd.DataFrame([{"class":c,"mean_lw_kg":sum(W[c])/4,"ae_per_head":ae(c),"kg_ch4_per_head_yr_lc0.7":annual_ch4_kg(c,0.7)} for c in W]).to_csv(OUT / "dim_class.csv", index=False)
# dim_scenario: parameters
pd.DataFrame([asdict(s) for s in SCENARIOS]).to_csv(OUT / "dim_scenario_parameters.csv", index=False)
# fact_sensitivity: one-at-a-time on S3 vs S0
tests = {"Steer price ($/kg)":("p_steer",[3.2,BASE.p_steer,4.8]),"Cull cow price ratio":("cull_ratio",[0.5,BASE.cull_ratio,0.7]),
 "Direct cost ($/head)":("cost_per_head",[45,BASE.cost_per_head,120]),"Youngstock mortality":("mort_youngstock",[0.01,BASE.mort_youngstock,0.06]),
 "Cow cull age":("cull_age",[9,BASE.cull_age,12]),"Steer sale weight (kg)":("w_steer",[300,BASE.w_steer,360]),
 "Bull ratio":("bull_ratio",[None,BASE.bull_ratio,0.04])}  # no lower value tested
rows=[]
for label,(p,vals) in tests.items():
    for lvl,v in zip(["low","base","high"],vals):
        if v is None:
            continue
        bc=replace(BASE,**{p:v}); sc=replace(BASE,cull_empty=SCENARIOS[3].cull_empty,**ACHIEVABLE,**{p:v})
        b=run(bc); s=run(sc)
        i_b=em.intensity(em.inventory(bc,res=b)); i_s=em.intensity(em.inventory(sc,res=s))  # all sources, AR5
        rows.append({"parameter":label,"level":lvl,"value":v,"delta_gm":s["gross_margin"]-b["gross_margin"],
                     "delta_gm_per_ae":(s["gross_margin"]-b["gross_margin"])/BASE.total_ae,
                     "delta_intensity_pct":(i_s/i_b-1)*100,
                     "baseline_gm_per_ae":b["gm_per_ae"]})
pd.DataFrame(rows).to_csv(OUT / "fact_sensitivity.csv", index=False)
# fact_carbon: ACCU price scenarios, illustrative intensity-based abatement S3 vs S0
b,s = res[0],res[3]
inv_b, inv_s = em.inventory(SCENARIOS[0], res=b), em.inventory(SCENARIOS[3], res=s)   # all sources, AR5
abate = (em.intensity(inv_b)-em.intensity(inv_s))*s["lw_produced_t"]  # t CO2e (kg/kg * t)
rows=[{"accu_price":p,"absolute_change_t":inv_s["total"]-inv_b["total"],"intensity_based_abatement_t":abate,
       "illustrative_value_intensity_basis":abate*p,"value_absolute_basis":max(0,inv_b["total"]-inv_s["total"])*p,
       "emissions_scope":"all sources"} for p in (0,25,BASE.accu_price,50,87.72)]  # C02
pd.DataFrame(rows).to_csv(OUT / "fact_carbon.csv", index=False)
# fact_waterfall: S0 to S3 split into reproduction and culling effects
pd.DataFrame(decompose()).to_csv(OUT / "fact_waterfall.csv", index=False)
# ---------- Stage 1: emission sources, economics, total-emissions cap, benchmarks (new files only)
from herd import benchmarks, econ, emissions as em
rows = []
for sc in SCENARIOS:
    for gwp in ("AR5", "AR4"):
        inv = em.inventory(sc, gwp)
        for source in ("enteric", "manure_ch4", "n2o", "diesel"):
            rows.append({"scenario": sc.name, "gwp_set": gwp, "source": source, "t_co2e": inv[source],
                         "share_of_total": inv[source] / inv["total"],
                         "intensity_total": em.intensity(inv),
                         "intensity_total_excl_live_export": em.intensity(inv, exclude_live_export=True)})
pd.DataFrame(rows).to_csv(OUT / "fact_emissions_scope.csv", index=False)
rows = []
for code in ("S1", "S2", "S3"):
    for case, phase in econ.PHASE_IN_CASES.items():
        for price_case, factor in (("low", 1 - econ.PRICE_RANGE), ("base", 1.0), ("high", 1 + econ.PRICE_RANGE)):
            for rate in (0.03, econ.DISCOUNT_RATE, 0.07):   # R01 sensitivity
                if (case != "base") + (price_case != "base") + (rate != econ.DISCOUNT_RATE) > 1:
                    continue   # one change at a time
                r = econ.evaluate(code, phase, factor, rate)
                rows.append({"scenario": code, "phase_in_case": case, "price_case": price_case, **r})
pd.DataFrame(rows).to_csv(OUT / "fact_economics.csv", index=False)
pd.DataFrame([econ.emissions_cap(code, scope) for code in ("S1", "S2", "S3") for scope in ("total", "enteric")]
             ).to_csv(OUT / "fact_emissions_cap.csv", index=False)
pd.DataFrame(benchmarks.comparison_rows()).to_csv(OUT / "fact_benchmark.csv", index=False)
# ---------- Stage 2: dynamic herd engine (new files only)
from herd import dynamic
rows, paths = dynamic.barkly_rows()
pd.DataFrame(rows).to_csv(OUT / "fact_dynamic_appraisal.csv", index=False)
pd.DataFrame(paths).to_csv(OUT / "fact_dynamic_path.csv", index=False)
pd.DataFrame(dynamic.reproduction_rows()).to_csv(OUT / "fact_dynamic_reproduction.csv", index=False)
# ---------- Stage 3: intervention library, abatement cost curve and the Katherine check (new files only)
from herd import interventions
macc = pd.DataFrame(interventions.macc_rows())
macc.to_csv(OUT / "fact_interventions.csv", index=False)
# MACC bars: cases that avoid emissions, cheapest first; bar width = annualised t CO2e avoided (I16)
curve = macc[macc["annualised_avoided_t"] > 0].sort_values("cost_per_t").copy()
curve["cumulative_avoided_t_end"] = curve["annualised_avoided_t"].cumsum()
curve["cumulative_avoided_t_start"] = curve["cumulative_avoided_t_end"] - curve["annualised_avoided_t"]
curve[["intervention", "case_type", "cost_per_t", "annualised_avoided_t", "cumulative_avoided_t_start",
       "cumulative_avoided_t_end", "annualised_npv", "cost_per_t_with_4pc_discount",
       "reference_carbon_price"]].to_csv(OUT / "fact_macc.csv", index=False)
pd.DataFrame(interventions.yearly_rows()).to_csv(OUT / "fact_intervention_years.csv", index=False)
pd.DataFrame(interventions.katherine_rows()).to_csv(OUT / "fact_intervention_validation.csv", index=False)
print((OUT / "fact_carbon.csv").read_text())
for f in sorted(OUT.glob("*.csv")): print(f.name, len(pd.read_csv(f)))
