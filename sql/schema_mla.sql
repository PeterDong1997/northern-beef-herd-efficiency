-- MLA price tables (DuckDB). LOCAL ONLY: built by warehouse.py when raw MLA data is present in data/raw/mla.
-- MLA's Market Reports, Data and Information Terms of Use limit the data to personal use, so these tables, the
-- views over them and their CSV exports are gitignored and no MLA data or MLA-derived figure is committed.
-- Reproduced courtesy of Meat & Livestock Australia Limited - www.mla.com.au

CREATE TABLE dim_date (
    date_key    INTEGER PRIMARY KEY,           -- yyyymmdd
    date        DATE NOT NULL UNIQUE,
    year        INTEGER NOT NULL,
    month       INTEGER NOT NULL,
    day_name    VARCHAR NOT NULL,
    is_weekend  BOOLEAN NOT NULL
);

CREATE TABLE dim_price_indicator (
    indicator_key  INTEGER PRIMARY KEY,
    indicator_id   INTEGER NOT NULL UNIQUE,    -- the MLA indicator ID (register P01)
    indicator_desc VARCHAR NOT NULL,
    species        VARCHAR NOT NULL,
    units          VARCHAR NOT NULL            -- c/kg lwt or c/kg cwt
);

CREATE TABLE fact_price_daily (
    price_key       INTEGER PRIMARY KEY,
    date_key        INTEGER NOT NULL REFERENCES dim_date (date_key),
    indicator_key   INTEGER NOT NULL REFERENCES dim_price_indicator (indicator_key),
    head_count      DOUBLE,
    indicator_value DOUBLE NOT NULL,
    retrieved_at    VARCHAR NOT NULL,
    UNIQUE (date_key, indicator_key)
);

CREATE TABLE fact_price_stress (               -- written by herd.market.price_stress, one row per full price year
    price_year                  INTEGER PRIMARY KEY,
    steer_weighted_c_per_kg     DOUBLE NOT NULL,
    cpi_mean                    DOUBLE NOT NULL,
    real_price_index            DOUBLE NOT NULL,   -- real weighted steer price relative to the reference year
    price_factor                DOUBLE NOT NULL,   -- equals real_price_index
    p_steer_model               DOUBLE NOT NULL,   -- F01 scaled
    bull_price_model            DOUBLE NOT NULL,   -- F04 scaled
    s3_annualised_npv           DOUBLE NOT NULL,
    s3_npv                      DOUBLE NOT NULL,
    s3_break_even_per_breeder_yr DOUBLE NOT NULL,
    s3_annualised_npv_vs_reference DOUBLE NOT NULL,  -- change from the reference year's S3 annualised NPV
    gain_positive               BOOLEAN NOT NULL
);
