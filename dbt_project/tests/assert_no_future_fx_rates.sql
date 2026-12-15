SELECT

    transaction_id,
    transaction_date,
    fx_rate_date

FROM {{ ref('fct_transactions_eur') }}

WHERE fx_rate_date > transaction_date