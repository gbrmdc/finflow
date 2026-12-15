SELECT

    transaction_id,
    transaction_date,
    fx_rate_date,
    rate_age_days

FROM {{ ref('fct_transactions_eur') }}

WHERE rate_age_days > 7

OR rate_age_days IS NULL