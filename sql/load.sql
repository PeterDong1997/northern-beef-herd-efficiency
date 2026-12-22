-- Loads the star schema from the staged source tables.
-- warehouse.py registers each CSV in data/processed as src_<file name> with a _row column (0-based row
-- position), and the parsed register as src_register and the year range as src_year.
-- Dimensions load first so that every foreign key has its parent row.

INSERT INTO dim_scenario BY NAME
SELECT p._row + 1 AS scenario_key, left(p.name, 2) AS scenario_code, p.name AS scenario_name,
       p._row + 1 AS sort_order,
       p.* EXCLUDE (_row, name)
FROM src_dim_scenario_parameters p;

INSERT INTO dim_intervention BY NAME
SELECT _row + 1 AS intervention_key, intervention AS intervention_name, case_type, register_ids
FROM src_fact_interventions;

INSERT INTO dim_class BY NAME
SELECT _row + 1 AS class_key, "class" AS class_name, mean_lw_kg, ae_per_head,
       "kg_ch4_per_head_yr_lc0.7" AS kg_ch4_per_head_yr_lc0_7
FROM src_dim_class;

INSERT INTO dim_emission_source BY NAME
SELECT row_number() OVER (ORDER BY first_row) AS source_key, source AS source_name
FROM (SELECT source, min(_row) AS first_row FROM src_fact_emissions_scope GROUP BY source);

INSERT INTO dim_gwp_set BY NAME
SELECT row_number() OVER (ORDER BY gwp) AS gwp_set_key, gwp AS gwp_set_name
FROM (SELECT gwp_set AS gwp FROM src_fact_emissions_scope
      UNION SELECT gwp_set FROM src_fact_benchmark
      UNION SELECT gwp FROM src_fact_emissions_cap);

INSERT INTO dim_year BY NAME
SELECT year AS year_key, year FROM src_year;

INSERT INTO dim_register BY NAME
SELECT _row + 1 AS register_key, * EXCLUDE (_row) FROM src_register;

INSERT INTO bridge_intervention_register BY NAME
SELECT b.intervention_key, b.register_id, r.register_key
FROM (SELECT intervention_key, trim(unnest(string_split(register_ids, ','))) AS register_id
      FROM dim_intervention) b
LEFT JOIN dim_register r ON r.register_id = b.register_id;

-- ------------------------------------------------------------------ facts
INSERT INTO fact_scenario_result BY NAME
SELECT s._row + 1 AS scenario_result_key, d.scenario_key, s._row AS row_order,
       s.* EXCLUDE (_row, scenario)
FROM src_fact_scenario s JOIN dim_scenario d ON d.scenario_name = s.scenario;

INSERT INTO fact_herd_class BY NAME
SELECT h._row + 1 AS herd_class_key, d.scenario_key, c.class_key, h._row AS row_order,
       h.head, h.t_ch4, h.t_co2e
FROM src_fact_herd_class h
JOIN dim_scenario d ON d.scenario_name = h.scenario
JOIN dim_class c ON c.class_name = h."class";

INSERT INTO fact_emissions BY NAME
SELECT e._row + 1 AS emissions_key, d.scenario_key, g.gwp_set_key, s.source_key, e._row AS row_order,
       e.t_co2e, e.share_of_total, e.intensity_total, e.intensity_total_excl_live_export
FROM src_fact_emissions_scope e
JOIN dim_scenario d ON d.scenario_name = e.scenario
JOIN dim_gwp_set g ON g.gwp_set_name = e.gwp_set
JOIN dim_emission_source s ON s.source_name = e.source;

INSERT INTO fact_projection BY NAME
SELECT p._row + 1 AS projection_key, 'scenario path' AS case_type, d.scenario_key, p.year AS year_key,
       p._row AS row_order,
       p.ae, p.ae_s0, p.breeders_joined, p.breeders_joined_s0, p.weaners, p.weaners_s0, p.heifer_shortfall,
       p.delta_net_cash, p.cumulative_with_interest
FROM src_fact_dynamic_path p JOIN dim_scenario d ON d.scenario_code = p.scenario;

INSERT INTO fact_projection BY NAME
SELECT (SELECT count(*) FROM src_fact_dynamic_path) + y._row + 1 AS projection_key,
       'intervention' AS case_type, i.intervention_key, y.year AS year_key,
       (SELECT count(*) FROM src_fact_dynamic_path) + y._row AS row_order,
       y.ae, y.breeders_joined, y.breeders_joined_s0, y.weaning_rate, y.delta_net_cash,
       y.cumulative_with_interest, y.avoided_t_co2e, y.delta_total_t_co2e
FROM src_fact_intervention_years y JOIN dim_intervention i ON i.intervention_name = y.intervention;

INSERT INTO fact_intervention BY NAME
SELECT f._row + 1 AS intervention_fact_key, i.intervention_key, f._row AS row_order,
       f.* EXCLUDE (_row, intervention, case_type, register_ids)
FROM src_fact_interventions f JOIN dim_intervention i ON i.intervention_name = f.intervention;

INSERT INTO fact_macc BY NAME
SELECT m._row + 1 AS macc_key, i.intervention_key, m._row AS row_order,
       m.* EXCLUDE (_row, intervention, case_type)
FROM src_fact_macc m JOIN dim_intervention i ON i.intervention_name = m.intervention;

INSERT INTO fact_sensitivity BY NAME
SELECT _row + 1 AS sensitivity_key, _row AS row_order, * EXCLUDE (_row) FROM src_fact_sensitivity;

INSERT INTO fact_economics BY NAME
SELECT e._row + 1 AS economics_key, d.scenario_key, e._row AS row_order,
       e.* EXCLUDE (_row, scenario)
FROM src_fact_economics e JOIN dim_scenario d ON d.scenario_code = e.scenario;

INSERT INTO fact_benchmark BY NAME
SELECT b._row + 1 AS benchmark_key, r.register_key, g.gwp_set_key, b._row AS row_order,
       b.* EXCLUDE (_row, id, gwp_set)
FROM src_fact_benchmark b
JOIN dim_register r ON r.register_id = b.id
JOIN dim_gwp_set g ON g.gwp_set_name = b.gwp_set;

INSERT INTO fact_emissions_cap BY NAME
SELECT c._row + 1 AS emissions_cap_key, d.scenario_key, g.gwp_set_key, c._row AS row_order,
       c.* EXCLUDE (_row, scenario, gwp)
FROM src_fact_emissions_cap c
JOIN dim_scenario d ON d.scenario_code = c.scenario
JOIN dim_gwp_set g ON g.gwp_set_name = c.gwp;

INSERT INTO fact_dynamic_appraisal BY NAME
SELECT a._row + 1 AS dynamic_appraisal_key, d.scenario_key, a._row AS row_order,
       a.* EXCLUDE (_row, scenario)
FROM src_fact_dynamic_appraisal a JOIN dim_scenario d ON d.scenario_code = a.scenario;

INSERT INTO fact_intervention_validation BY NAME
SELECT _row + 1 AS intervention_validation_key, _row AS row_order, "case" AS case_name,
       * EXCLUDE (_row, "case")
FROM src_fact_intervention_validation;

INSERT INTO fact_dynamic_reproduction BY NAME
SELECT _row + 1 AS dynamic_reproduction_key, _row AS row_order, "case" AS case_name,
       * EXCLUDE (_row, "case")
FROM src_fact_dynamic_reproduction;

INSERT INTO fact_carbon BY NAME
SELECT _row + 1 AS carbon_key, _row AS row_order, * EXCLUDE (_row) FROM src_fact_carbon;

INSERT INTO fact_waterfall BY NAME
SELECT _row + 1 AS waterfall_key, _row AS row_order, * EXCLUDE (_row) FROM src_fact_waterfall;

-- ------------------------------------------------------------------ survey and CPI data
-- src_abares and src_cpi are the CSVs in data/external, staged by warehouse.py with a _row column.
INSERT INTO dim_abares_region BY NAME
SELECT row_number() OVER (ORDER BY region) AS region_key, region AS region_name, split_part(region, ' ', 1) AS state
FROM (SELECT DISTINCT region FROM src_abares);

INSERT INTO dim_abares_variable BY NAME
SELECT row_number() OVER (ORDER BY first_row) AS variable_key, variable AS variable_name,
       regexp_extract(variable, '\(([^)]*)\)$', 1) AS unit
FROM (SELECT variable, min(_row) AS first_row FROM src_abares WHERE variable <> 'Sample Contributing' GROUP BY variable);

INSERT INTO fact_abares_region_year BY NAME
SELECT row_number() OVER (ORDER BY a._row) AS abares_key, r.region_key, v.variable_key, a.year, a.value, a.rse,
       s.value::INTEGER AS sample_size, a.retrieved::DATE AS retrieved,
       row_number() OVER (ORDER BY a._row) - 1 AS row_order
FROM src_abares a
JOIN dim_abares_region r ON r.region_name = a.region
JOIN dim_abares_variable v ON v.variable_name = a.variable
LEFT JOIN src_abares s ON s.region = a.region AND s.year = a.year AND s.variable = 'Sample Contributing';

INSERT INTO fact_cpi_annual BY NAME
SELECT left(quarter, 4)::INTEGER AS year, avg(cpi_index) AS cpi_mean, count(*) AS quarters, count(*) = 4 AS full_year
FROM src_cpi GROUP BY 1;
