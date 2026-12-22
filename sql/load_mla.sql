-- Loads the local MLA tables from src_mla_daily (staged by warehouse.py from data/raw/mla, with a _row column).
INSERT INTO dim_date BY NAME
SELECT strftime(d, '%Y%m%d')::INTEGER AS date_key, d AS date, year(d) AS year, month(d) AS month,
       dayname(d) AS day_name, isodow(d) IN (6, 7) AS is_weekend
FROM (SELECT unnest(generate_series(min(calendar_date::DATE), max(calendar_date::DATE), INTERVAL 1 DAY))::DATE AS d
      FROM src_mla_daily);

INSERT INTO dim_price_indicator BY NAME
SELECT row_number() OVER (ORDER BY indicator_id) AS indicator_key, indicator_id, indicator_desc,
       species_id AS species, indicator_units AS units
FROM (SELECT DISTINCT indicator_id, indicator_desc, species_id, indicator_units FROM src_mla_daily);

INSERT INTO fact_price_daily BY NAME
SELECT row_number() OVER (ORDER BY s.indicator_id, s.calendar_date) AS price_key,
       strftime(s.calendar_date::DATE, '%Y%m%d')::INTEGER AS date_key, i.indicator_key,
       s.head_count, s.indicator_value, s.retrieved_at
FROM src_mla_daily s JOIN dim_price_indicator i ON i.indicator_id = s.indicator_id;
