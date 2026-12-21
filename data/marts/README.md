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
