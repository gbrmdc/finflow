SELECT

    transaction_id,
    amount,
    amount_eur,
    fx_rate

FROM {{ ref('fct_transactions_eur') }}

WHERE currency = 'EUR'

AND (

    fx_rate <> 1

    OR amount <> amount_eur

    OR amount_eur IS NULL

)