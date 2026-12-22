-- Data checks for the local MLA tables, run only when they are built. Each query returns the rows that FAIL.
-- The ranges and the gap limit are data quality settings for catching bad loads, not model parameters
-- (register P12).

-- check: mla keys are unique
SELECT 'dim_date' AS tbl, date_key AS pk, count(*) AS n FROM dim_date GROUP BY 2 HAVING n > 1
UNION ALL SELECT 'dim_price_indicator', indicator_key, count(*) FROM dim_price_indicator GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_price_daily', price_key, count(*) FROM fact_price_daily GROUP BY 2 HAVING count(*) > 1
UNION ALL SELECT 'fact_price_daily (date, indicator)', date_key || '/' || indicator_key, count(*)
       FROM fact_price_daily GROUP BY 2 HAVING count(*) > 1;

-- check: no orphan foreign keys in fact_price_daily
SELECT 'date_key' AS fk, f.date_key AS val FROM fact_price_daily f LEFT JOIN dim_date d USING (date_key) WHERE d.date_key IS NULL
UNION ALL SELECT 'indicator_key', f.indicator_key FROM fact_price_daily f
       LEFT JOIN dim_price_indicator d USING (indicator_key) WHERE d.indicator_key IS NULL;

-- check: values are in a plausible range (c/kg; 20 to 3000) and head counts are not negative
SELECT d.date, i.indicator_id, f.indicator_value, f.head_count
FROM fact_price_daily f JOIN dim_date d USING (date_key) JOIN dim_price_indicator i USING (indicator_key)
WHERE f.indicator_value NOT BETWEEN 20 AND 3000 OR f.head_count < 0;

-- check: no gap of more than 14 days between consecutive dates for any indicator (the Christmas to New Year
-- close is up to 12 days)
SELECT indicator_id, prev_date, date, date - prev_date AS gap_days
FROM (SELECT i.indicator_id, d.date, lag(d.date) OVER (PARTITION BY i.indicator_id ORDER BY d.date) AS prev_date
      FROM fact_price_daily f JOIN dim_date d USING (date_key) JOIN dim_price_indicator i USING (indicator_key))
WHERE date - prev_date > 14;

-- check: every indicator reaches the same latest date as indicator 2 within 7 days
SELECT i.indicator_id, max(d.date) AS latest
FROM fact_price_daily f JOIN dim_date d USING (date_key) JOIN dim_price_indicator i USING (indicator_key)
GROUP BY 1
HAVING max(d.date) < (SELECT max(d2.date) FROM fact_price_daily f2 JOIN dim_date d2 USING (date_key)
                      JOIN dim_price_indicator i2 USING (indicator_key) WHERE i2.indicator_id = 2) - 7;

-- check: the stress table has one row per full price year in v_price_annual
SELECT a.year FROM v_price_annual a LEFT JOIN fact_price_stress s ON s.price_year = a.year
WHERE a.full_year AND s.price_year IS NULL
UNION ALL SELECT s.price_year FROM fact_price_stress s LEFT JOIN v_price_annual a ON a.year = s.price_year
WHERE a.year IS NULL OR NOT a.full_year;
