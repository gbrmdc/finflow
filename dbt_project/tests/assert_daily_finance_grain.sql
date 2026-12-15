
SELECT

    transaction_date,

    currency,

    COUNT(*) AS total_records

FROM {{ ref('mart_daily_finance') }}

GROUP BY
    transaction_date,
    currency

HAVING COUNT(*) > 1
