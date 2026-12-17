# Processed data

All CSVs here are **modelled output for a representative enterprise**, not observed data from any real business.
Regenerate with `python -m herd.export`. Compare scenarios; do not quote absolute profit.

Stage 1 files:

- `fact_emissions_scope.csv`: emissions by source for each scenario under AR5 and AR4, with intensity including and excluding live export steers.
- `fact_economics.csv`: NPV and break-even cost for S1 to S3, changing one of phase-in, cattle price or discount rate at a time.
- `fact_emissions_cap.csv`: carrying capacity and gross margin change when total or enteric emissions are held at the S0 level.
- `fact_benchmark.csv`: model intensity beside the published benchmarks V04 to V06, on each benchmark's own basis.
