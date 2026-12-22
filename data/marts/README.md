# Marts

All CSVs here are **modelled output for a representative enterprise**, not observed data from any real business.
Compare scenarios; do not quote absolute profit.

Each file is one reporting view from the DuckDB warehouse (`sql/views.sql`), exported by
`python -m herd.warehouse` after `python -m herd.export`. Do not edit by hand. The Power BI project reads this folder.

- `v_fact_*.csv`: one per table the Power BI project reads. Each has the same columns and rows as the
  `data/processed/fact_*.csv` file of the same name, joined back from the star schema, and `tests/test_warehouse.py`
  checks that they match (numbers within 1e-9).
- `v_register_status.csv`: assumptions register rows by section and simplified status (sourced, derived, assumption,
  mixed, not_applicable for rows with no Status column, test_anchor).
- `v_intervention_quadrant.csv`: annualised NPV, annualised avoided t CO2e, cost per t and payback year for each
  intervention, with a quadrant label from the sign of the first two (no threshold). NPV is the change against S0.
- `v_barkly_benchmark.csv`: the ABARES Farm Data Portal figures for the NT Barkly Tablelands (real published
  statistics, CC BY 4.0, per-farm means over 7 to 10 farms) beside the modelled S0 and S3 equivalents (modelled data), one
  row per year from 2016 and measure. Each survey figure has a reliability flag from its relative standard error (25% or
  less reliable, above 25% to 50% use with caution, above 50% unreliable; a derived figure takes the worst RSE of its
  components). Cost scopes differ: ABARES total cash costs include labour, fuel, repairs and interest, the model's direct
  costs do not, and gross margin is not farm profit.

**Local only, not committed:** `v_price_annual.csv` and `v_price_stress.csv` are built from MLA price data when you have it
locally and are gitignored. MLA's terms limit the data to personal use, so no MLA data and no MLA-derived figure is
committed. See "Data access" in the main README.
