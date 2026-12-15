SELECT

    transaction_id,
    transaction_date,
    currency,
    fx_rate

FROM {{ ref('fct_transactions_eur') }}

WHERE fx_rate IS NULL

OR fx_rate <= 0