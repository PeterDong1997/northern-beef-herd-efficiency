# Processed data

All CSVs here are **modelled output for a representative enterprise**, not observed data from any real business.
Regenerate with `python -m herd.export`. Compare scenarios; do not quote absolute profit.

Emissions basis: all on-farm sources (enteric and manure methane, nitrous oxide and diesel, AR5), unless a column says otherwise. In `fact_scenario`, `t_co2e` and `intensity_kgco2e_per_kglw` count all on-farm sources; `t_ch4`, `t_co2e_enteric` and `intensity_enteric_kgco2e_per_kglw` are enteric methane only. `fact_herd_class` and `dim_class` are enteric methane by class. `fact_benchmark` uses each benchmark's own basis.

Herd and scenarios:

- `dim_scenario_parameters.csv`: the inputs for each scenario (S0 to S3, NF).
- `dim_class.csv`: liveweight, AE and enteric methane per head for each class of cattle.
- `fact_scenario.csv`: herd numbers, liveweight, emissions and gross margin for each scenario.
- `fact_herd_class.csv`: head and enteric methane by class and scenario.
- `fact_waterfall.csv`: the S0 to S3 change split into the breeding performance effect (S0 to S2) and the culling effect (S2 to S3).
- `fact_sensitivity.csv`: the S3 against S0 change in gross margin and emissions intensity, changing one input at a time.

Emissions and carbon:

- `fact_emissions_scope.csv`: emissions by source for each scenario under AR5 and AR4, with intensity including and excluding live export steers.
- `fact_emissions_cap.csv`: carrying capacity and gross margin change when total or enteric emissions are held at the S0 level.
- `fact_benchmark.csv`: model intensity beside the published benchmarks V04 to V06, on each benchmark's own basis.
- `fact_carbon.csv`: the S3 change on an absolute basis and on an illustrative intensity basis, at five reference carbon prices. No carbon income is counted.

Value over time:

- `fact_economics.csv`: NPV and break-even cost for S1 to S3, changing one of phase-in, cattle price or discount rate at a time.
- `fact_dynamic_appraisal.csv`: S1 to S3 from the year-by-year engine beside the phase-in ramp (the `stage1_` columns), with and without the change in year-30 herd value.
- `fact_dynamic_path.csv`: year-by-year AE, breeders joined, weaners, heifer shortfall and the change in net cash flow for S1 to S3, with S0 alongside.
- `fact_dynamic_reproduction.csv`: the engine's results for the published Northern Gulf cases (calf loss, first-calf heifer feeding) beside the report's values (V07, V08).

Interventions:

- `fact_interventions.csv`: each Barkly intervention case against S0 over 30 years: annualised NPV, peak deficit, payback, IRR, break-even cost where the method is unknown, and annualised emissions avoided and cost per tonne (I16), with and without the method's 4% baseline discount.
- `fact_macc.csv`: the marginal abatement cost curve. Only cases that avoid emissions, cheapest first; each bar's width is its annualised t CO2e avoided. The carbon price column is a reference line only: the herd management method closed in September 2025, so no credits are counted.
- `fact_intervention_years.csv`: year by year for each case: AE, breeders joined (case and S0), weaning rate, change in net cash flow, cumulative balance with interest, and emissions avoided.
- `fact_intervention_validation.csv`: the engine's results for the twelve published Katherine cases beside the report's values, with sign and rank checks (V10).
