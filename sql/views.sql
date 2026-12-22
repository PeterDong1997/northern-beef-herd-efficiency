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

-- ------------------------------------------------------------------ survey comparison (committed mart)
-- Data quality setting, not a model parameter (register P11): the relative standard error bands used to flag a
-- survey figure, on the absolute RSE (the file gives a negative RSE for a negative estimate). 25% or less is reliable, above 25% to 50% use with caution, above 50% unreliable.
CREATE MACRO rse_flag(r) AS
    CASE WHEN r IS NULL THEN 'no estimate' WHEN abs(r) <= 25 THEN 'reliable'
         WHEN abs(r) <= 50 THEN 'use with caution' ELSE 'unreliable' END;

-- NT Barkly Tablelands survey figures beside the model's S0 and S3, one row per year and measure.
-- Each derived figure takes the worst RSE of its components: the survey publishes no covariance between them,
-- so this is conservative (register P10). Survey values are per-farm means over a small sample of farms.
-- Cost scopes differ: ABARES total cash costs include labour, fuel, repairs and interest; the model's direct
-- costs do not. Gross margin is not farm profit. The model columns are modelled data for a representative
-- station at 2026 prices; survey values are nominal, and survey_value_real is in dollars of the latest full CPI year.
CREATE VIEW v_barkly_benchmark AS
WITH survey AS (
    SELECT f.year, max(f.sample_size) AS sample_size,
           max(f.value) FILTER (WHERE v.variable_name = 'Beef cattle sold (no.)') AS sold,
           max(f.rse)   FILTER (WHERE v.variable_name = 'Beef cattle sold (no.)') AS sold_rse,
           max(f.value) FILTER (WHERE v.variable_name = 'Beef cattle transferred off farm (no.)') AS moved,
           max(f.rse)   FILTER (WHERE v.variable_name = 'Beef cattle transferred off farm (no.)') AS moved_rse,
           max(f.value) FILTER (WHERE v.variable_name = 'Beef herd at 30 June (no.)') AS herd,
           max(f.rse)   FILTER (WHERE v.variable_name = 'Beef herd at 30 June (no.)') AS herd_rse,
           max(f.value) FILTER (WHERE v.variable_name = 'Beef cattle receipts ($)') AS receipts,
           max(f.rse)   FILTER (WHERE v.variable_name = 'Beef cattle receipts ($)') AS receipts_rse,
           max(f.value) FILTER (WHERE v.variable_name = 'Total cash costs ($)') AS costs,
           max(f.rse)   FILTER (WHERE v.variable_name = 'Total cash costs ($)') AS costs_rse
    FROM fact_abares_region_year f
    JOIN dim_abares_region r USING (region_key) JOIN dim_abares_variable v USING (variable_key)
    WHERE r.region_name = 'NT Barkly Tablelands' AND f.year >= 2016   -- P03: comparison starts in 2016
    GROUP BY f.year
), model AS (
    SELECT d.scenario_code,
           (f.steers_sold + f.surplus_heifers_sold + f.cull_cows_sold) AS head_sold,
           f.total_head, f.revenue, f.direct_costs
    FROM fact_scenario_result f JOIN dim_scenario d USING (scenario_key) WHERE d.scenario_code IN ('S0', 'S3')
), m AS (
    SELECT max(head_sold / total_head) FILTER (WHERE scenario_code = 'S0') AS turnoff_s0,
           max(head_sold / total_head) FILTER (WHERE scenario_code = 'S3') AS turnoff_s3,
           max(revenue / head_sold)    FILTER (WHERE scenario_code = 'S0') AS receipts_s0,
           max(revenue / head_sold)    FILTER (WHERE scenario_code = 'S3') AS receipts_s3,
           max(direct_costs / total_head) FILTER (WHERE scenario_code = 'S0') AS costs_s0,
           max(direct_costs / total_head) FILTER (WHERE scenario_code = 'S3') AS costs_s3
    FROM model
), cpi AS (
    SELECT c.year, (SELECT cpi_mean FROM fact_cpi_annual WHERE year = (SELECT max(year) FROM fact_cpi_annual WHERE full_year))
                   / c.cpi_mean AS to_latest
    FROM fact_cpi_annual c
), measures AS (
    SELECT s.year, 1 AS measure_order, 'Turnoff: sold plus transferred off farm, share of herd at 30 June' AS measure,
           'share' AS unit, (s.sold + s.moved) / s.herd AS survey_value, greatest(s.sold_rse, s.moved_rse, s.herd_rse) AS rse_pct,
           s.sample_size, m.turnoff_s0 AS model_s0, m.turnoff_s3 AS model_s3, FALSE AS dollars
    FROM survey s, m
    UNION ALL
    SELECT s.year, 2, 'Turnoff: sold only, share of herd at 30 June', 'share', s.sold / s.herd,
           greatest(s.sold_rse, s.herd_rse), s.sample_size, m.turnoff_s0, m.turnoff_s3, FALSE FROM survey s, m
    UNION ALL
    SELECT s.year, 3, 'Beef cattle receipts per head sold', '$ per head', s.receipts / s.sold,
           greatest(s.receipts_rse, s.sold_rse), s.sample_size, m.receipts_s0, m.receipts_s3, TRUE FROM survey s, m
    UNION ALL
    SELECT s.year, 4, 'Total cash costs per head of herd (model: direct costs only)', '$ per head', s.costs / s.herd,
           greatest(s.costs_rse, s.herd_rse), s.sample_size, m.costs_s0, m.costs_s3, TRUE FROM survey s, m
)
SELECT me.year, me.measure_order, me.measure, me.unit, me.survey_value,
       CASE WHEN me.dollars THEN me.survey_value * c.to_latest ELSE me.survey_value END AS survey_value_real,
       me.rse_pct, rse_flag(me.rse_pct) AS rse_flag, me.sample_size,
       me.model_s0, me.model_s3, me.model_s3 - me.model_s0 AS model_s3_minus_s0,
       'Survey: NT Barkly Tablelands mean per farm (ABARES, CC BY 4.0). Model: modelled data for a representative station.' AS note
FROM measures me JOIN cpi c USING (year)
ORDER BY me.year, me.measure_order;
