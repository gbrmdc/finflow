WITH transactions AS (

    SELECT *

    FROM {{ ref('fct_transactions') }}

),

exchange_rates AS (

    SELECT *

    FROM {{ ref('int_daily_exchange_rates') }}

)

SELECT

    t.*,

    e.fx_rate_date,

    e.exchange_rate AS fx_rate,

    e.provider AS fx_provider,

    e.rate_age_days,

    e.is_forward_filled,

    ROUND(
        t.amount / NULLIF(e.exchange_rate, 0),
        2
    ) AS amount_eur,

    ROUND(
        t.approved_amount
        / NULLIF(e.exchange_rate, 0),
        2
    ) AS approved_amount_eur,

    ROUND(
        t.expected_fee_amount
        / NULLIF(e.exchange_rate, 0),
        2
    ) AS expected_fee_amount_eur,

    ROUND(
        t.actual_fee_amount
        / NULLIF(e.exchange_rate, 0),
        2
    ) AS actual_fee_amount_eur,

    ROUND(
        t.reconciled_fee_amount
        / NULLIF(e.exchange_rate, 0),
        2
    ) AS reconciled_fee_amount_eur,

    ROUND(
        t.expected_settlement
        / NULLIF(e.exchange_rate, 0),
        2
    ) AS expected_settlement_eur,

    ROUND(
        t.actual_settlement
        / NULLIF(e.exchange_rate, 0),
        2
    ) AS actual_settlement_eur,

    ROUND(
        t.settlement_difference
        / NULLIF(e.exchange_rate, 0),
        2
    ) AS settlement_difference_eur,

    ROUND(
        t.chargeback_amount
        / NULLIF(e.exchange_rate, 0),
        2
    ) AS chargeback_amount_eur

FROM transactions t

LEFT JOIN exchange_rates e

    ON t.transaction_date = e.transaction_date

    AND t.currency = e.currency
