# Processed data

All CSVs here are **modelled output for a representative enterprise**, not observed data from any real business.
Regenerate with `python -m herd.export`. Compare scenarios; do not quote absolute profit.

Stage 1 files:

- `fact_emissions_scope.csv`: emissions by source for each scenario under AR5 and AR4, with intensity including and excluding live export steers.
- `fact_economics.csv`: NPV and break-even cost for S1 to S3, changing one of phase-in, cattle price or discount rate at a time.
- `fact_emissions_cap.csv`: carrying capacity and gross margin change when total or enteric emissions are held at the S0 level.
- `fact_benchmark.csv`: model intensity beside the published benchmarks V04 to V06, on each benchmark's own basis.

Stage 2 files:

- `fact_dynamic_appraisal.csv`: S1 to S3 from the year-by-year engine beside the stage 1 ramp, with and without the change in year-30 herd value.
- `fact_dynamic_path.csv`: year-by-year AE, breeders joined, weaners, heifer shortfall and the change in net cash flow for S1 to S3, with S0 alongside.
- `fact_dynamic_reproduction.csv`: the engine's results for the published Northern Gulf cases (calf loss, first-calf heifer feeding) beside the report's values (V07, V08).
