-- Local MLA views. Not committed (see schema_mla.sql). National saleyard indicators are mostly eastern
-- saleyards and differ from Barkly live export prices.
--
-- Two annual means are reported side by side. The plain mean averages the daily values. The head-count-weighted
-- mean weights each day by head_count, so thin days (a few head) count for little. The weighted mean is the
-- headline and feeds the stress test (register P04). A low-volume day is one with fewer than 100 head
-- (a data quality setting, not a model parameter). A full year ends on or before the latest published date.

CREATE VIEW v_price_annual AS
WITH last AS (SELECT max(d.date) AS last_date FROM fact_price_daily f JOIN dim_date d USING (date_key)),
daily AS (
    SELECT d.year, i.indicator_id, f.head_count, f.indicator_value
    FROM fact_price_daily f JOIN dim_date d USING (date_key) JOIN dim_price_indicator i USING (indicator_key)
), annual AS (
    SELECT year,
        avg(indicator_value) FILTER (WHERE indicator_id = 2)  AS steer_plain,
        avg(indicator_value) FILTER (WHERE indicator_id = 12) AS heifer_plain,
        avg(indicator_value) FILTER (WHERE indicator_id = 13) AS cow_plain,
        sum(indicator_value * head_count) FILTER (WHERE indicator_id = 2 AND head_count > 0)
            / nullif(sum(head_count) FILTER (WHERE indicator_id = 2 AND head_count > 0), 0)  AS steer_weighted,
        sum(indicator_value * head_count) FILTER (WHERE indicator_id = 12 AND head_count > 0)
            / nullif(sum(head_count) FILTER (WHERE indicator_id = 12 AND head_count > 0), 0) AS heifer_weighted,
        sum(indicator_value * head_count) FILTER (WHERE indicator_id = 13 AND head_count > 0)
            / nullif(sum(head_count) FILTER (WHERE indicator_id = 13 AND head_count > 0), 0) AS cow_weighted,
        count(*) FILTER (WHERE indicator_id = 2)  AS steer_days,
        count(*) FILTER (WHERE indicator_id = 12) AS heifer_days,
        count(*) FILTER (WHERE indicator_id = 13) AS cow_days,
        count(*) FILTER (WHERE indicator_id IN (2, 12, 13) AND coalesce(head_count, 0) < 100) AS low_volume_days
    FROM daily GROUP BY year
), model AS (
    SELECT heifer_ratio AS f02, cull_ratio AS f03 FROM dim_scenario WHERE scenario_code = 'S0'
)
SELECT a.year,
       (a.year < year(l.last_date) OR l.last_date = make_date(a.year, 12, 31)) AS full_year,
       a.steer_days, a.heifer_days, a.cow_days, a.low_volume_days,
       a.steer_plain, a.heifer_plain, a.cow_plain, a.steer_weighted, a.heifer_weighted, a.cow_weighted,
       a.heifer_plain / a.steer_plain AS heifer_over_steer_plain,
       a.heifer_weighted / a.steer_weighted AS heifer_over_steer_weighted,
       a.cow_plain / a.steer_plain AS cow_over_steer_plain,
       a.cow_weighted / a.steer_weighted AS cow_over_steer_weighted,
       m.f02, m.f03,
       a.heifer_weighted / a.steer_weighted - m.f02 AS heifer_weighted_minus_f02,
       a.cow_weighted / a.steer_weighted - m.f03 AS cow_weighted_minus_f03,
       c.cpi_mean
FROM annual a CROSS JOIN last l CROSS JOIN model m LEFT JOIN fact_cpi_annual c USING (year)
ORDER BY a.year;

CREATE VIEW v_price_stress AS
SELECT s.price_year, s.steer_weighted_c_per_kg, s.cpi_mean, s.real_price_index, s.price_factor,
       s.p_steer_model, s.bull_price_model, s.s3_annualised_npv, s.s3_npv, s.s3_break_even_per_breeder_yr,
       s.s3_annualised_npv_vs_reference, s.gain_positive
FROM fact_price_stress s ORDER BY s.price_year;
