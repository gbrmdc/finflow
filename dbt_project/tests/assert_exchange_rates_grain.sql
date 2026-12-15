SELECT

    rate_date,
    base_currency,
    quote_currency,
    provider,

    COUNT(*) AS total_records

FROM {{ ref('stg_exchange_rates') }}

GROUP BY
    rate_date,
    base_currency,
    quote_currency,
    provider

HAVING COUNT(*) > 1