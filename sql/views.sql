-- Reporting views. Each v_fact_* view returns the same columns and rows, in the same order, as the CSV
-- in data/processed that the Power BI table used to read, joined back from the star schema.
-- All data is modelled for a representative enterprise, not observed from any real business.

CREATE VIEW v_fact_scenario AS
SELECT d.scenario_name AS scenario, f.* EXCLUDE (scenario_result_key, scenario_key, row_order)
FROM fact_scenario_result f JOIN dim_scenario d USING (scenario_key)
ORDER BY f.row_order;

CREATE VIEW v_fact_herd_class AS
SELECT d.scenario_name AS scenario, c.class_name AS "class", f.head, f.t_ch4, f.t_co2e
FROM fact_herd_class f JOIN dim_scenario d USING (scenario_key) JOIN dim_class c USING (class_key)
ORDER BY f.row_order;

CREATE VIEW v_fact_waterfall AS
SELECT metric_key, metric, step_order, step, change FROM fact_waterfall ORDER BY row_order;

CREATE VIEW v_fact_interventions AS
SELECT i.intervention_name AS intervention, i.case_type, i.register_ids,
       f.* EXCLUDE (intervention_fact_key, intervention_key, row_order)
FROM fact_intervention f JOIN dim_intervention i USING (intervention_key)
ORDER BY f.row_order;

CREATE VIEW v_fact_macc AS
SELECT i.intervention_name AS intervention, i.case_type,
       f.* EXCLUDE (macc_key, intervention_key, row_order)
FROM fact_macc f JOIN dim_intervention i USING (intervention_key)
ORDER BY f.row_order;

CREATE VIEW v_fact_dynamic_path AS
SELECT d.scenario_code AS scenario, f.year_key AS year, f.ae, f.ae_s0, f.breeders_joined, f.breeders_joined_s0,
       f.weaners, f.weaners_s0, f.heifer_shortfall, f.delta_net_cash, f.cumulative_with_interest
FROM fact_projection f JOIN dim_scenario d USING (scenario_key)
WHERE f.case_type = 'scenario path'
ORDER BY f.row_order;

CREATE VIEW v_fact_dynamic_appraisal AS
SELECT d.scenario_code AS scenario, f.* EXCLUDE (dynamic_appraisal_key, scenario_key, row_order)
FROM fact_dynamic_appraisal f JOIN dim_scenario d USING (scenario_key)
ORDER BY f.row_order;

CREATE VIEW v_fact_intervention_years AS
SELECT i.intervention_name AS intervention, f.year_key AS year, f.ae, f.breeders_joined, f.breeders_joined_s0,
       f.weaning_rate, f.delta_net_cash, f.cumulative_with_interest, f.avoided_t_co2e, f.delta_total_t_co2e
FROM fact_projection f JOIN dim_intervention i USING (intervention_key)
WHERE f.case_type = 'intervention'
ORDER BY f.row_order;

CREATE VIEW v_fact_emissions_scope AS
SELECT d.scenario_name AS scenario, g.gwp_set_name AS gwp_set, s.source_name AS source,
       f.t_co2e, f.share_of_total, f.intensity_total, f.intensity_total_excl_live_export
FROM fact_emissions f
JOIN dim_scenario d USING (scenario_key) JOIN dim_gwp_set g USING (gwp_set_key)
JOIN dim_emission_source s USING (source_key)
ORDER BY f.row_order;

CREATE VIEW v_fact_emissions_cap AS
SELECT d.scenario_code AS scenario, f.scope, g.gwp_set_name AS gwp, f.ae_cap, f.ae_change, f.emissions_s0_t,
       f.emissions_uncapped_t, f.emissions_capped_t, f.delta_gm_uncapped, f.delta_gm_capped,
       f.gain_kept_share, f.delta_lw_t_capped
FROM fact_emissions_cap f JOIN dim_scenario d USING (scenario_key) JOIN dim_gwp_set g USING (gwp_set_key)
ORDER BY f.row_order;

CREATE VIEW v_fact_benchmark AS
SELECT r.register_id AS id, f.study, f.region, f.published, f.unit, g.gwp_set_name AS gwp_set, f.scope,
       f.live_export_excluded, f.model_s0, f.model_s3, f.model_s0_minus_published,
       f.model_change_s0_to_s3_pct, f.published_change_pct, f.basis_note
FROM fact_benchmark f JOIN dim_register r USING (register_key) JOIN dim_gwp_set g USING (gwp_set_key)
ORDER BY f.row_order;

CREATE VIEW v_fact_intervention_validation AS
SELECT case_name AS "case", f.* EXCLUDE (intervention_validation_key, case_name, row_order)
FROM fact_intervention_validation f ORDER BY f.row_order;

CREATE VIEW v_fact_dynamic_reproduction AS
SELECT case_name AS "case", f.* EXCLUDE (dynamic_reproduction_key, case_name, row_order)
FROM fact_dynamic_reproduction f ORDER BY f.row_order;

CREATE VIEW v_fact_sensitivity AS
SELECT f.* EXCLUDE (sensitivity_key, row_order) FROM fact_sensitivity f ORDER BY f.row_order;

CREATE VIEW v_fact_carbon AS
SELECT f.* EXCLUDE (carbon_key, row_order) FROM fact_carbon f ORDER BY f.row_order;

-- ------------------------------------------------------------------ new reporting views
-- Register rows by section and simplified status.
CREATE VIEW v_register_status AS
SELECT section, status_simple, count(*) AS register_rows
FROM dim_register
GROUP BY section, status_simple
ORDER BY min(register_key), status_simple;

-- One row per intervention: annualised NPV against annualised avoided t CO2e. The quadrant uses the sign
-- of the two values only, with no threshold. Values within 1e-9 of zero count as zero, which only absorbs
-- floating-point noise (the phosphorus no-response case avoids -8.6e-13 t, not exactly 0).
CREATE VIEW v_intervention_quadrant AS
SELECT i.intervention_name AS intervention, i.case_type, f.annualised_npv,
       f.annualised_avoided_t, f.cost_per_t, f.payback_year,
       CASE WHEN abs(f.annualised_avoided_t) < 1e-9 THEN 'no emissions change'
            WHEN f.annualised_npv > 0 AND f.annualised_avoided_t > 0 THEN 'pays and cuts emissions'
            WHEN f.annualised_npv > 0 THEN 'pays, raises emissions'
            WHEN f.annualised_avoided_t > 0 THEN 'costs, cuts emissions'
            ELSE 'costs and raises emissions' END AS quadrant
FROM fact_intervention f JOIN dim_intervention i USING (intervention_key)
ORDER BY f.row_order;
