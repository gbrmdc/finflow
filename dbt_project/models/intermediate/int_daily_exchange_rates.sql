
WITH transaction_dates AS (

    SELECT DISTINCT

        CAST(created_at AS DATE)
            AS transaction_date,

        currency

    FROM {{ ref('int_transactions_validated') }}

    WHERE is_valid

),

exchange_rates AS (

    SELECT *

    FROM {{ ref('stg_exchange_rates') }}

    WHERE base_currency = 'EUR'

    AND provider = 'ECB'

),

matched_rates AS (

    SELECT

        t.transaction_date,

        t.currency,

        e.rate_date AS fx_rate_date,

        e.exchange_rate,

        e.provider

    FROM transaction_dates t

    LEFT JOIN exchange_rates e

        ON t.currency = e.quote_currency

        AND e.rate_date <= t.transaction_date

    WHERE t.currency <> 'EUR'

    QUALIFY ROW_NUMBER() OVER (

        PARTITION BY

            t.transaction_date,

            t.currency

        ORDER BY

            e.rate_date DESC NULLS LAST

    ) = 1

),

eur_rates AS (

    SELECT

        transaction_date,

        currency,

        transaction_date AS fx_rate_date,

        CAST(1 AS NUMBER(24, 12))
            AS exchange_rate,

        'IDENTITY' AS provider

    FROM transaction_dates

    WHERE currency = 'EUR'

),

combined AS (

    SELECT *
    FROM matched_rates

    UNION ALL

    SELECT *
    FROM eur_rates

)

SELECT

    *,

    DATEDIFF(

        'day',

        fx_rate_date,

        transaction_date

    ) AS rate_age_days,

    fx_rate_date < transaction_date
        AS is_forward_filled

FROM combined
