
SELECT

    CAST(merchant_id AS INTEGER) AS merchant_id,

    TRIM(merchant_name) AS merchant_name,

    LOWER(TRIM(category)) AS category,

    UPPER(TRIM(country)) AS country,

    CAST(fee_rate AS NUMBER(8, 4)) AS fee_rate,

    ingested_at

FROM {{ source('raw', 'merchants') }}
