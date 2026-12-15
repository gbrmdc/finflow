
SELECT

    CAST(customer_id AS INTEGER) AS customer_id,

    TRIM(customer_name) AS customer_name,

    UPPER(TRIM(country)) AS country,

    CAST(created_at AS DATE) AS created_at,

    ingested_at

FROM {{ source('raw', 'customers') }}
