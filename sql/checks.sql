-- Data checks. Each query returns the rows that FAIL, so zero rows means the check passes.
-- tests/test_warehouse.py runs every query below (one per "-- check:" line) and prints any failing rows.
-- Row counts against the source CSVs and the mart-equals-CSV comparison are in the test file,
-- because they need the CSVs.

-- check: primary keys are unique
SELECT 'dim_scenario' AS tbl, scenario_key AS pk, count(*) AS n FROM dim_scenario GROUP BY 2 HAVING n > 1
UNION ALL SELECT 'dim_intervention', intervention_key, count(*) FROM dim_intervention GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'dim_class', class_key, count(*) FROM dim_class GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'dim_emission_source', source_key, count(*) FROM dim_emission_source GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'dim_gwp_set', gwp_set_key, count(*) FROM dim_gwp_set GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'dim_year', year_key, count(*) FROM dim_year GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'dim_register', register_key, count(*) FROM dim_register GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_scenario_result', scenario_result_key, count(*) FROM fact_scenario_result GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_herd_class', herd_class_key, count(*) FROM fact_herd_class GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_emissions', emissions_key, count(*) FROM fact_emissions GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_projection', projection_key, count(*) FROM fact_projection GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_intervention', intervention_fact_key, count(*) FROM fact_intervention GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_macc', macc_key, count(*) FROM fact_macc GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_sensitivity', sensitivity_key, count(*) FROM fact_sensitivity GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_economics', economics_key, count(*) FROM fact_economics GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_benchmark', benchmark_key, count(*) FROM fact_benchmark GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_emissions_cap', emissions_cap_key, count(*) FROM fact_emissions_cap GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_dynamic_appraisal', dynamic_appraisal_key, count(*) FROM fact_dynamic_appraisal GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_intervention_validation', intervention_validation_key, count(*) FROM fact_intervention_validation GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_dynamic_reproduction', dynamic_reproduction_key, count(*) FROM fact_dynamic_reproduction GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_carbon', carbon_key, count(*) FROM fact_carbon GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_waterfall', waterfall_key, count(*) FROM fact_waterfall GROUP BY 2 HAVING count(*) > 1;

-- check: natural keys are unique (the grain of each fact)
SELECT 'dim_scenario.scenario_code' AS grain, scenario_code AS val, count(*) AS n FROM dim_scenario GROUP BY 2 HAVING n > 1
UNION ALL SELECT 'dim_register.register_id', register_id, count(*) FROM dim_register GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_herd_class (scenario, class)', scenario_key || '/' || class_key, count(*) FROM fact_herd_class GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_emissions (scenario, gwp_set, source)', scenario_key || '/' || gwp_set_key || '/' || source_key, count(*) FROM fact_emissions GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_projection (case_type, scenario or intervention, year)',
       case_type || '/' || coalesce(scenario_key, 0) || '/' || coalesce(intervention_key, 0) || '/' || year_key, count(*)
       FROM fact_projection GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_economics (scenario, phase_in, price, rate)',
       scenario_key || '/' || phase_in_case || '/' || price_case || '/' || discount_rate, count(*)
       FROM fact_economics GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_benchmark (register id, region)', register_key || '/' || region, count(*) FROM fact_benchmark GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_emissions_cap (scenario, scope)', scenario_key || '/' || scope, count(*) FROM fact_emissions_cap GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_sensitivity (parameter, level)', parameter || '/' || level, count(*) FROM fact_sensitivity GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_waterfall (metric_key, step_order)', metric_key || '/' || step_order, count(*) FROM fact_waterfall GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_intervention_validation (case)', case_name, count(*) FROM fact_intervention_validation GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_dynamic_reproduction (case)', case_name, count(*) FROM fact_dynamic_reproduction GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_carbon (accu_price)', accu_price::VARCHAR, count(*) FROM fact_carbon GROUP BY 2 HAVING count(*) > 1;

-- check: no orphan foreign keys in any fact
SELECT 'fact_scenario_result.scenario_key' AS fk, f.scenario_key AS val FROM fact_scenario_result f LEFT JOIN dim_scenario d USING (scenario_key) WHERE d.scenario_key IS NULL
UNION ALL SELECT 'fact_herd_class.scenario_key', f.scenario_key FROM fact_herd_class f LEFT JOIN dim_scenario d USING (scenario_key) WHERE d.scenario_key IS NULL
UNION ALL SELECT 'fact_herd_class.class_key', f.class_key FROM fact_herd_class f LEFT JOIN dim_class d USING (class_key) WHERE d.class_key IS NULL
UNION ALL SELECT 'fact_emissions.scenario_key', f.scenario_key FROM fact_emissions f LEFT JOIN dim_scenario d USING (scenario_key) WHERE d.scenario_key IS NULL
UNION ALL SELECT 'fact_emissions.gwp_set_key', f.gwp_set_key FROM fact_emissions f LEFT JOIN dim_gwp_set d USING (gwp_set_key) WHERE d.gwp_set_key IS NULL
UNION ALL SELECT 'fact_emissions.source_key', f.source_key FROM fact_emissions f LEFT JOIN dim_emission_source d USING (source_key) WHERE d.source_key IS NULL
UNION ALL SELECT 'fact_projection.scenario_key', f.scenario_key FROM fact_projection f LEFT JOIN dim_scenario d USING (scenario_key) WHERE f.scenario_key IS NOT NULL AND d.scenario_key IS NULL
UNION ALL SELECT 'fact_projection.intervention_key', f.intervention_key FROM fact_projection f LEFT JOIN dim_intervention d USING (intervention_key) WHERE f.intervention_key IS NOT NULL AND d.intervention_key IS NULL
UNION ALL SELECT 'fact_projection.year_key', f.year_key FROM fact_projection f LEFT JOIN dim_year d USING (year_key) WHERE d.year_key IS NULL
UNION ALL SELECT 'fact_intervention.intervention_key', f.intervention_key FROM fact_intervention f LEFT JOIN dim_intervention d USING (intervention_key) WHERE d.intervention_key IS NULL
UNION ALL SELECT 'fact_macc.intervention_key', f.intervention_key FROM fact_macc f LEFT JOIN dim_intervention d USING (intervention_key) WHERE d.intervention_key IS NULL
UNION ALL SELECT 'fact_economics.scenario_key', f.scenario_key FROM fact_economics f LEFT JOIN dim_scenario d USING (scenario_key) WHERE d.scenario_key IS NULL
UNION ALL SELECT 'fact_benchmark.register_key', f.register_key FROM fact_benchmark f LEFT JOIN dim_register d USING (register_key) WHERE d.register_key IS NULL
UNION ALL SELECT 'fact_benchmark.gwp_set_key', f.gwp_set_key FROM fact_benchmark f LEFT JOIN dim_gwp_set d USING (gwp_set_key) WHERE d.gwp_set_key IS NULL
UNION ALL SELECT 'fact_emissions_cap.scenario_key', f.scenario_key FROM fact_emissions_cap f LEFT JOIN dim_scenario d USING (scenario_key) WHERE d.scenario_key IS NULL
UNION ALL SELECT 'fact_emissions_cap.gwp_set_key', f.gwp_set_key FROM fact_emissions_cap f LEFT JOIN dim_gwp_set d USING (gwp_set_key) WHERE d.gwp_set_key IS NULL
UNION ALL SELECT 'fact_dynamic_appraisal.scenario_key', f.scenario_key FROM fact_dynamic_appraisal f LEFT JOIN dim_scenario d USING (scenario_key) WHERE d.scenario_key IS NULL
UNION ALL SELECT 'bridge_intervention_register.intervention_key', f.intervention_key FROM bridge_intervention_register f LEFT JOIN dim_intervention d USING (intervention_key) WHERE d.intervention_key IS NULL;

-- check: no NULLs in key columns
SELECT 'fact_scenario_result' AS tbl, count(*) AS n FROM fact_scenario_result WHERE scenario_key IS NULL HAVING n > 0
UNION ALL SELECT 'fact_herd_class', count(*) FROM fact_herd_class WHERE scenario_key IS NULL OR class_key IS NULL HAVING count(*) > 0
UNION ALL SELECT 'fact_emissions', count(*) FROM fact_emissions WHERE scenario_key IS NULL OR gwp_set_key IS NULL OR source_key IS NULL HAVING count(*) > 0
UNION ALL SELECT 'fact_projection (no year or neither key)', count(*) FROM fact_projection
       WHERE year_key IS NULL OR (scenario_key IS NULL AND intervention_key IS NULL) HAVING count(*) > 0
UNION ALL SELECT 'fact_projection (both keys set)', count(*) FROM fact_projection
       WHERE scenario_key IS NOT NULL AND intervention_key IS NOT NULL HAVING count(*) > 0
UNION ALL SELECT 'fact_intervention', count(*) FROM fact_intervention WHERE intervention_key IS NULL HAVING count(*) > 0
UNION ALL SELECT 'fact_macc', count(*) FROM fact_macc WHERE intervention_key IS NULL HAVING count(*) > 0
UNION ALL SELECT 'fact_economics', count(*) FROM fact_economics WHERE scenario_key IS NULL HAVING count(*) > 0
UNION ALL SELECT 'fact_benchmark', count(*) FROM fact_benchmark WHERE register_key IS NULL OR gwp_set_key IS NULL OR region IS NULL HAVING count(*) > 0
UNION ALL SELECT 'fact_emissions_cap', count(*) FROM fact_emissions_cap WHERE scenario_key IS NULL OR gwp_set_key IS NULL HAVING count(*) > 0
UNION ALL SELECT 'fact_dynamic_appraisal', count(*) FROM fact_dynamic_appraisal WHERE scenario_key IS NULL HAVING count(*) > 0
UNION ALL SELECT 'dim names and codes', count(*) FROM (
       SELECT scenario_name AS v FROM dim_scenario UNION ALL SELECT scenario_code FROM dim_scenario
       UNION ALL SELECT intervention_name FROM dim_intervention UNION ALL SELECT class_name FROM dim_class
       UNION ALL SELECT source_name FROM dim_emission_source UNION ALL SELECT gwp_set_name FROM dim_gwp_set
       UNION ALL SELECT register_id FROM dim_register) WHERE v IS NULL OR trim(v) = '' HAVING count(*) > 0;

-- check: scenario and intervention names in every fact resolve (no NULL name in the reporting views)
SELECT 'v_fact_scenario' AS vw, count(*) AS n FROM v_fact_scenario WHERE scenario IS NULL HAVING n > 0
UNION ALL SELECT 'v_fact_herd_class', count(*) FROM v_fact_herd_class WHERE scenario IS NULL OR "class" IS NULL HAVING count(*) > 0
UNION ALL SELECT 'v_fact_emissions_scope', count(*) FROM v_fact_emissions_scope WHERE scenario IS NULL OR gwp_set IS NULL OR source IS NULL HAVING count(*) > 0
UNION ALL SELECT 'v_fact_dynamic_path', count(*) FROM v_fact_dynamic_path WHERE scenario IS NULL HAVING count(*) > 0
UNION ALL SELECT 'v_fact_dynamic_appraisal', count(*) FROM v_fact_dynamic_appraisal WHERE scenario IS NULL HAVING count(*) > 0
UNION ALL SELECT 'v_fact_emissions_cap', count(*) FROM v_fact_emissions_cap WHERE scenario IS NULL OR gwp IS NULL HAVING count(*) > 0
UNION ALL SELECT 'v_fact_interventions', count(*) FROM v_fact_interventions WHERE intervention IS NULL HAVING count(*) > 0
UNION ALL SELECT 'v_fact_macc', count(*) FROM v_fact_macc WHERE intervention IS NULL HAVING count(*) > 0
UNION ALL SELECT 'v_fact_intervention_years', count(*) FROM v_fact_intervention_years WHERE intervention IS NULL HAVING count(*) > 0
UNION ALL SELECT 'v_fact_benchmark', count(*) FROM v_fact_benchmark WHERE id IS NULL OR gwp_set IS NULL HAVING count(*) > 0
UNION ALL SELECT 'v_intervention_quadrant', count(*) FROM v_intervention_quadrant WHERE intervention IS NULL HAVING count(*) > 0;

-- check: every register ID cited in dim_intervention.register_ids exists in dim_register
SELECT i.intervention_name, trim(cited.id) AS cited_id
FROM dim_intervention i, unnest(string_split(i.register_ids, ',')) AS cited(id)
LEFT JOIN dim_register r ON r.register_id = trim(cited.id)
WHERE r.register_id IS NULL;

-- check: the bridge table resolves every cited ID and matches dim_intervention.register_ids
SELECT intervention_key, register_id FROM bridge_intervention_register WHERE register_key IS NULL
UNION ALL
SELECT i.intervention_key, 'bridge count differs from the list' FROM dim_intervention i
WHERE len(string_split(i.register_ids, ',')) <>
      (SELECT count(*) FROM bridge_intervention_register b WHERE b.intervention_key = i.intervention_key);

-- check: every fact_benchmark ID is a validation benchmark (V) row in the register
SELECT f.benchmark_key, r.register_id FROM fact_benchmark f JOIN dim_register r USING (register_key)
WHERE r.register_id NOT LIKE 'V%';

-- check: register status is classified for every row, and mixed rows really name more than one status
SELECT register_id, status_text, status_simple FROM dim_register
WHERE (status_text IS NULL) <> (status_simple = 'not_applicable')
   OR (status_simple = 'mixed' AND NOT (regexp_matches(split_part(status_text, ':', 1), '(?i)sourced')::INT
        + regexp_matches(split_part(status_text, ':', 1), '(?i)derived')::INT
        + regexp_matches(split_part(status_text, ':', 1), '(?i)assumption')::INT >= 2));

-- check: dim_year runs 1 to N with no gaps
SELECT min(year) AS first_year, max(year) AS last_year, count(*) AS n FROM dim_year
HAVING min(year) <> 1 OR max(year) <> count(*);

-- check: every intervention has exactly one quadrant label from the allowed set
SELECT intervention, quadrant FROM v_intervention_quadrant
WHERE quadrant IS NULL OR quadrant NOT IN ('pays and cuts emissions', 'pays, raises emissions',
      'costs, cuts emissions', 'costs and raises emissions', 'no emissions change');

-- ------------------------------------------------------------------ survey and CPI checks
-- The ranges below are data quality settings for catching bad loads, not model parameters (register P12).

-- check: survey and CPI keys are unique
SELECT 'dim_abares_region' AS tbl, region_key AS pk, count(*) AS n FROM dim_abares_region GROUP BY 2 HAVING n > 1
UNION ALL SELECT 'dim_abares_variable', variable_key, count(*) FROM dim_abares_variable GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_abares_region_year', abares_key, count(*) FROM fact_abares_region_year GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_abares_region_year (region, variable, year)', region_key || '/' || variable_key || '/' || year, count(*)
       FROM fact_abares_region_year GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_cpi_annual', year, count(*) FROM fact_cpi_annual GROUP BY 2 HAVING count(*) > 1;

-- check: no orphan foreign keys in the survey fact
SELECT 'fact_abares_region_year.region_key' AS fk, f.region_key AS val FROM fact_abares_region_year f
       LEFT JOIN dim_abares_region d USING (region_key) WHERE d.region_key IS NULL
UNION ALL SELECT 'fact_abares_region_year.variable_key', f.variable_key FROM fact_abares_region_year f
       LEFT JOIN dim_abares_variable d USING (variable_key) WHERE d.variable_key IS NULL;

-- check: survey values are in a plausible range (units from the variable name)
SELECT r.region_name, v.variable_name, f.year, f.value, f.rse
FROM fact_abares_region_year f JOIN dim_abares_region r USING (region_key) JOIN dim_abares_variable v USING (variable_key)
WHERE f.year NOT BETWEEN 1990 AND 2100
   -- RSE has the sign of the estimate in the ABARES file and can be very large near zero: no range test on it
   OR (v.unit = 'no.' AND f.value < 0) OR (v.unit = 'ha' AND f.value <= 0)
   OR (v.unit = '%' AND f.value NOT BETWEEN -100 AND 100)
   OR (v.variable_name IN ('Beef cattle receipts ($)', 'Total cash costs ($)', 'Total cash receipts ($)') AND f.value < 0)
   OR f.sample_size < 0;

-- check: the Barkly has an estimate for every required variable in every year from 2016, and no gaps in the years
SELECT y.year, v.variable_name
FROM (SELECT unnest(range((SELECT min(year) FROM fact_abares_region_year WHERE year >= 2016),
                          (SELECT max(year) FROM fact_abares_region_year) + 1)) AS year) y
CROSS JOIN (SELECT variable_name FROM dim_abares_variable WHERE variable_name IN
            ('Beef cattle receipts ($)', 'Beef cattle sold (no.)', 'Beef cattle transferred off farm (no.)',
             'Beef herd at 30 June (no.)', 'Total cash costs ($)')) v
LEFT JOIN (SELECT f.year, f.variable_key FROM fact_abares_region_year f JOIN dim_abares_region r USING (region_key)
           WHERE r.region_name = 'NT Barkly Tablelands' AND f.value IS NOT NULL) have
       ON have.year = y.year AND have.variable_key = (SELECT variable_key FROM dim_abares_variable WHERE variable_name = v.variable_name)
WHERE have.year IS NULL;

-- check: CPI has four quarters in every year except the latest, and the index is in a plausible range
SELECT year, quarters FROM fact_cpi_annual WHERE quarters NOT BETWEEN 1 AND 4 OR (NOT full_year AND year < (SELECT max(year) FROM fact_cpi_annual))
UNION ALL SELECT year, cpi_mean FROM fact_cpi_annual WHERE cpi_mean NOT BETWEEN 10 AND 500;

-- check: the benchmark view has four measures per year and a flag for each row
SELECT year, count(*) AS n FROM v_barkly_benchmark GROUP BY year HAVING count(*) <> 4
UNION ALL SELECT year, 0 FROM v_barkly_benchmark WHERE rse_flag IS NULL OR model_s0 IS NULL OR model_s3 IS NULL
UNION ALL SELECT year, 0 FROM v_barkly_benchmark WHERE rse_flag <> 'no estimate' AND survey_value IS NULL;

-- check: the latest survey year is reported (returns a row only when the survey has no 2024 or later data)
SELECT max(year) AS latest_survey_year FROM fact_abares_region_year HAVING max(year) < 2024;
