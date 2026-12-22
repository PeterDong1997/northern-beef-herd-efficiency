-- Star schema for the herd model warehouse (DuckDB).
-- All data is modelled for a representative enterprise, not observed from any real business.
-- Dimensions carry integer surrogate keys. Facts hold the keys, not repeated names.
-- row_order keeps the row order of the source CSV, so the reporting views can reproduce it.

-- ------------------------------------------------------------------ dimensions
CREATE TABLE dim_scenario (
    scenario_key    INTEGER PRIMARY KEY,
    scenario_code   VARCHAR NOT NULL UNIQUE,   -- S0, S1, S2, S3, NF (first two characters of the name)
    scenario_name   VARCHAR NOT NULL UNIQUE,
    sort_order      INTEGER NOT NULL,
    -- scenario parameters (dim_scenario_parameters.csv; register IDs H, M, F and C)
    preg_heifer DOUBLE, preg_first DOUBLE, preg_mature DOUBLE,
    loss_first DOUBLE, loss_second DOUBLE, loss_mature DOUBLE,
    mort_young_cow DOUBLE, mort_mature DOUBLE, mort_youngstock DOUBLE,
    cull_empty DOUBLE, cull_age BIGINT, bull_ratio DOUBLE, bull_replace DOUBLE,
    total_ae BIGINT, w_steer BIGINT, w_heifer BIGINT, w_cull BIGINT, w_bull_buy BIGINT,
    p_steer DOUBLE, heifer_ratio DOUBLE, cull_ratio DOUBLE, bull_price BIGINT,
    cost_per_head BIGINT, accu_price DOUBLE
);

CREATE TABLE dim_intervention (
    intervention_key  INTEGER PRIMARY KEY,
    intervention_name VARCHAR NOT NULL UNIQUE,
    case_type         VARCHAR NOT NULL,        -- base, sensitivity or reference cost
    register_ids      VARCHAR NOT NULL         -- comma-separated register IDs, as in the CSV
);

CREATE TABLE dim_class (
    class_key                INTEGER PRIMARY KEY,
    class_name               VARCHAR NOT NULL UNIQUE,
    mean_lw_kg               DOUBLE,
    ae_per_head              DOUBLE,
    kg_ch4_per_head_yr_lc0_7 DOUBLE
);

CREATE TABLE dim_emission_source (
    source_key  INTEGER PRIMARY KEY,
    source_name VARCHAR NOT NULL UNIQUE        -- enteric, manure_ch4, n2o, diesel
);

CREATE TABLE dim_gwp_set (
    gwp_set_key  INTEGER PRIMARY KEY,
    gwp_set_name VARCHAR NOT NULL UNIQUE       -- AR2, AR4, AR5 (names only; the factors live in the register)
);

CREATE TABLE dim_year (
    year_key INTEGER PRIMARY KEY,              -- equals the model year, 1 to the evaluation period (R02)
    year     INTEGER NOT NULL UNIQUE
);

CREATE TABLE dim_register (
    register_key   INTEGER PRIMARY KEY,
    register_id    VARCHAR NOT NULL UNIQUE,
    section        VARCHAR NOT NULL,
    code_field     VARCHAR,
    parameter_name VARCHAR NOT NULL,
    value_text     VARCHAR,
    source_text    VARCHAR,
    status_text    VARCHAR,                    -- the register's own words, NULL where it has no Status column
    status_simple  VARCHAR NOT NULL CHECK (status_simple IN
        ('sourced', 'derived', 'assumption', 'mixed', 'not_applicable', 'test_anchor'))
);

CREATE TABLE bridge_intervention_register (
    intervention_key INTEGER NOT NULL REFERENCES dim_intervention (intervention_key),
    register_id      VARCHAR NOT NULL,
    register_key     INTEGER REFERENCES dim_register (register_key),  -- NULL would mean the ID is not in the register
    PRIMARY KEY (intervention_key, register_id)
);

-- ------------------------------------------------------------------ facts
CREATE TABLE fact_scenario_result (
    scenario_result_key INTEGER PRIMARY KEY,
    scenario_key INTEGER NOT NULL UNIQUE REFERENCES dim_scenario (scenario_key),
    self_replacing BOOLEAN, breeders_joined BIGINT, total_head BIGINT, weaners BIGINT, weaning_rate DOUBLE,
    breeder_deaths BIGINT, youngstock_deaths BIGINT, steers_sold BIGINT, surplus_heifers_sold BIGINT,
    cull_cows_sold BIGINT, lw_produced_t DOUBLE, kg_lw_per_ae DOUBLE, t_ch4 DOUBLE, t_co2e DOUBLE,
    intensity_kgco2e_per_kglw DOUBLE, revenue DOUBLE, direct_costs DOUBLE, gross_margin DOUBLE, gm_per_ae DOUBLE,
    empty_cows_tested BIGINT, empty_cows_culled BIGINT, t_co2e_enteric DOUBLE,
    intensity_enteric_kgco2e_per_kglw DOUBLE,
    row_order INTEGER NOT NULL
);

CREATE TABLE fact_herd_class (
    herd_class_key INTEGER PRIMARY KEY,
    scenario_key INTEGER NOT NULL REFERENCES dim_scenario (scenario_key),
    class_key    INTEGER NOT NULL REFERENCES dim_class (class_key),
    head BIGINT, t_ch4 DOUBLE, t_co2e DOUBLE,
    row_order INTEGER NOT NULL,
    UNIQUE (scenario_key, class_key)
);

CREATE TABLE fact_emissions (          -- from fact_emissions_scope
    emissions_key INTEGER PRIMARY KEY,
    scenario_key INTEGER NOT NULL REFERENCES dim_scenario (scenario_key),
    gwp_set_key  INTEGER NOT NULL REFERENCES dim_gwp_set (gwp_set_key),
    source_key   INTEGER NOT NULL REFERENCES dim_emission_source (source_key),
    t_co2e DOUBLE, share_of_total DOUBLE, intensity_total DOUBLE, intensity_total_excl_live_export DOUBLE,
    row_order INTEGER NOT NULL,
    UNIQUE (scenario_key, gwp_set_key, source_key)
);

CREATE TABLE fact_projection (         -- fact_dynamic_path and fact_intervention_years in one table
    projection_key INTEGER PRIMARY KEY,
    case_type VARCHAR NOT NULL CHECK (case_type IN ('scenario path', 'intervention')),
    scenario_key     INTEGER REFERENCES dim_scenario (scenario_key),         -- set when case_type = 'scenario path'
    intervention_key INTEGER REFERENCES dim_intervention (intervention_key),  -- set when case_type = 'intervention'
    year_key INTEGER NOT NULL REFERENCES dim_year (year_key),
    ae DOUBLE, ae_s0 DOUBLE, breeders_joined DOUBLE, breeders_joined_s0 DOUBLE,
    weaners DOUBLE, weaners_s0 DOUBLE, heifer_shortfall DOUBLE, weaning_rate DOUBLE,
    delta_net_cash DOUBLE, cumulative_with_interest DOUBLE, avoided_t_co2e DOUBLE, delta_total_t_co2e DOUBLE,
    row_order INTEGER NOT NULL,
    CHECK ((case_type = 'scenario path') = (scenario_key IS NOT NULL)),
    CHECK ((case_type = 'intervention') = (intervention_key IS NOT NULL))
);

CREATE TABLE fact_intervention (
    intervention_fact_key INTEGER PRIMARY KEY,
    intervention_key INTEGER NOT NULL UNIQUE REFERENCES dim_intervention (intervention_key),
    annualised_npv DOUBLE, npv DOUBLE, peak_deficit DOUBLE, peak_deficit_year VARCHAR, payback_year DOUBLE,
    irr DOUBLE, break_even_per_female_yr DOUBLE, weaning_rate_year30 DOUBLE, breeders_joined_year30 DOUBLE,
    annualised_avoided_t DOUBLE, avoided_t_year30 DOUBLE, delta_total_t_year30 DOUBLE,
    intensity_year30_kg_per_kg DOUBLE, base_intensity_kg_per_kg DOUBLE, cost_per_t DOUBLE,
    annualised_avoided_t_with_4pc_discount DOUBLE, cost_per_t_with_4pc_discount DOUBLE,
    reference_carbon_price DOUBLE, note VARCHAR,
    row_order INTEGER NOT NULL
);

CREATE TABLE fact_macc (
    macc_key INTEGER PRIMARY KEY,
    intervention_key INTEGER NOT NULL UNIQUE REFERENCES dim_intervention (intervention_key),
    cost_per_t DOUBLE, annualised_avoided_t DOUBLE, cumulative_avoided_t_start DOUBLE,
    cumulative_avoided_t_end DOUBLE, annualised_npv DOUBLE, cost_per_t_with_4pc_discount DOUBLE,
    reference_carbon_price DOUBLE,
    row_order INTEGER NOT NULL
);

CREATE TABLE fact_sensitivity (        -- plain: parameter and level are labels, not dimensions
    sensitivity_key INTEGER PRIMARY KEY,
    parameter VARCHAR NOT NULL, level VARCHAR NOT NULL, value DOUBLE, delta_gm DOUBLE,
    delta_gm_per_ae DOUBLE, delta_intensity_pct DOUBLE, baseline_gm_per_ae DOUBLE,
    row_order INTEGER NOT NULL,
    UNIQUE (parameter, level)
);

CREATE TABLE fact_economics (
    economics_key INTEGER PRIMARY KEY,
    scenario_key INTEGER NOT NULL REFERENCES dim_scenario (scenario_key),
    phase_in_case VARCHAR NOT NULL, price_case VARCHAR NOT NULL,
    first_year BIGINT, full_year BIGINT, price_factor DOUBLE, discount_rate DOUBLE NOT NULL, years BIGINT,
    delta_gm_full DOUBLE, delta_gm_per_ae_full DOUBLE, npv DOUBLE, annualised_npv DOUBLE, breeders_s0 BIGINT,
    break_even_per_breeder_yr DOUBLE, break_even_upfront DOUBLE, share_of_full_value DOUBLE,
    row_order INTEGER NOT NULL,
    UNIQUE (scenario_key, phase_in_case, price_case, discount_rate)
);

CREATE TABLE fact_benchmark (
    benchmark_key INTEGER PRIMARY KEY,
    register_key INTEGER NOT NULL REFERENCES dim_register (register_key),   -- the V entry (V04 to V06)
    gwp_set_key  INTEGER NOT NULL REFERENCES dim_gwp_set (gwp_set_key),
    study VARCHAR, region VARCHAR NOT NULL, published DOUBLE, unit VARCHAR, scope VARCHAR,
    live_export_excluded BOOLEAN, model_s0 DOUBLE, model_s3 DOUBLE, model_s0_minus_published DOUBLE,
    model_change_s0_to_s3_pct DOUBLE, published_change_pct DOUBLE, basis_note VARCHAR,
    row_order INTEGER NOT NULL,
    UNIQUE (register_key, region)      -- V06 has two regions, so the ID alone is not a key
);

CREATE TABLE fact_emissions_cap (
    emissions_cap_key INTEGER PRIMARY KEY,
    scenario_key INTEGER NOT NULL REFERENCES dim_scenario (scenario_key),
    gwp_set_key  INTEGER NOT NULL REFERENCES dim_gwp_set (gwp_set_key),
    scope VARCHAR NOT NULL, ae_cap DOUBLE, ae_change DOUBLE, emissions_s0_t DOUBLE, emissions_uncapped_t DOUBLE,
    emissions_capped_t DOUBLE, delta_gm_uncapped DOUBLE, delta_gm_capped DOUBLE, gain_kept_share DOUBLE,
    delta_lw_t_capped DOUBLE,
    row_order INTEGER NOT NULL,
    UNIQUE (scenario_key, scope)
);

CREATE TABLE fact_dynamic_appraisal (
    dynamic_appraisal_key INTEGER PRIMARY KEY,
    scenario_key INTEGER NOT NULL UNIQUE REFERENCES dim_scenario (scenario_key),
    dynamic_npv DOUBLE, dynamic_annualised_npv DOUBLE, dynamic_npv_excl_closing_herd DOUBLE,
    dynamic_annualised_excl_closing_herd DOUBLE, closing_herd_value_change DOUBLE, stage1_npv DOUBLE,
    stage1_annualised_npv DOUBLE, dynamic_share_of_stage1 DOUBLE, peak_deficit DOUBLE,
    peak_deficit_year VARCHAR, payback_year DOUBLE, min_ae DOUBLE, years_short_of_heifers BIGINT,
    row_order INTEGER NOT NULL
);

-- Validation and reference tables. Their cases are published case names, which do not match the
-- intervention names, so they keep the case as text and have no dimension keys.
CREATE TABLE fact_intervention_validation (
    intervention_validation_key INTEGER PRIMARY KEY,
    case_name VARCHAR NOT NULL UNIQUE, source VARCHAR, model_annualised_npv DOUBLE,
    published_annualised_npv BIGINT, same_sign BOOLEAN, gap DOUBLE, model_peak_deficit DOUBLE,
    model_payback_year DOUBLE, model_rank BIGINT, published_rank BIGINT,
    row_order INTEGER NOT NULL
);

CREATE TABLE fact_dynamic_reproduction (
    dynamic_reproduction_key INTEGER PRIMARY KEY,
    case_name VARCHAR NOT NULL UNIQUE, source VARCHAR, model_npv DOUBLE, model_annualised_npv DOUBLE,
    model_peak_deficit DOUBLE, model_peak_deficit_year VARCHAR, model_payback_year DOUBLE, model_irr DOUBLE,
    published_npv BIGINT, published_annualised_npv BIGINT, published_peak_deficit BIGINT,
    published_peak_deficit_year VARCHAR, published_payback_year DOUBLE, same_sign BOOLEAN, annualised_gap DOUBLE,
    row_order INTEGER NOT NULL
);

-- Plain tables: no scenario or intervention key in the source.
CREATE TABLE fact_carbon (
    carbon_key INTEGER PRIMARY KEY,
    accu_price DOUBLE NOT NULL UNIQUE, absolute_change_t DOUBLE, intensity_based_abatement_t DOUBLE,
    illustrative_value_intensity_basis DOUBLE, value_absolute_basis DOUBLE, emissions_scope VARCHAR,
    row_order INTEGER NOT NULL
);

CREATE TABLE fact_waterfall (
    waterfall_key INTEGER PRIMARY KEY,
    metric_key VARCHAR NOT NULL, metric VARCHAR, step_order BIGINT NOT NULL, step VARCHAR, change DOUBLE,
    row_order INTEGER NOT NULL,
    UNIQUE (metric_key, step_order)
);

-- ------------------------------------------------------------------ survey and CPI data (public, committed)
-- ABARES Farm Data Portal regional estimates (CC BY 4.0) and the ABS CPI (CC BY 4.0), loaded from data/external.
-- These are real published statistics, not modelled data. The MLA price tables are in schema_mla.sql and are
-- built only when raw MLA data is present locally (MLA terms: personal use).
CREATE TABLE dim_abares_region (
    region_key  INTEGER PRIMARY KEY,
    region_name VARCHAR NOT NULL UNIQUE,
    state       VARCHAR NOT NULL                -- NT or QLD
);

CREATE TABLE dim_abares_variable (
    variable_key  INTEGER PRIMARY KEY,
    variable_name VARCHAR NOT NULL UNIQUE,      -- exactly as in the ABARES file
    unit          VARCHAR NOT NULL              -- from the brackets in the name: $, no., ha or %
);

CREATE TABLE fact_abares_region_year (
    abares_key   INTEGER PRIMARY KEY,
    region_key   INTEGER NOT NULL REFERENCES dim_abares_region (region_key),
    variable_key INTEGER NOT NULL REFERENCES dim_abares_variable (variable_key),
    year         INTEGER NOT NULL,
    value        DOUBLE,                        -- NULL where ABARES gives no estimate
    rse          DOUBLE,                        -- relative standard error, %
    sample_size  INTEGER,                       -- 'Sample Contributing' for the same region and year
    retrieved    DATE NOT NULL,
    row_order    INTEGER NOT NULL,
    UNIQUE (region_key, variable_key, year)
);

CREATE TABLE fact_cpi_annual (                  -- ABS all groups CPI, mean of the quarterly index (P09)
    year      INTEGER PRIMARY KEY,
    cpi_mean  DOUBLE NOT NULL,
    quarters  INTEGER NOT NULL,
    full_year BOOLEAN NOT NULL                  -- four quarters present
);
