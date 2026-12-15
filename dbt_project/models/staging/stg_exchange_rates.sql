
SELECT

    CAST(rate_date AS DATE) AS rate_date,

    UPPER(TRIM(base_currency))
        AS base_currency,

    UPPER(TRIM(quote_currency))
        AS quote_currency,

    CAST(exchange_rate AS NUMBER(24, 12))
        AS exchange_rate,

    UPPER(TRIM(provider)) AS provider,

    ingested_at

FROM {{ source('raw', 'exchange_rates') }}
