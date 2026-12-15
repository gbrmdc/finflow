
WITH transactions AS (

    SELECT *

    FROM {{ ref('int_transactions_validated') }}

    WHERE is_valid

),

merchants AS (

    SELECT *
    FROM {{ ref('stg_merchants') }}

),

settlements AS (

    SELECT

        transaction_id,

        COUNT(*) AS settlement_count,

        MIN(currency) AS settlement_currency,

        SUM(fee_amount) AS actual_fee_amount,

        SUM(settlement_amount) AS actual_settlement,

        MAX(settled_at) AS settled_at

    FROM {{ ref('stg_settlements') }}

    GROUP BY transaction_id

),

calculated AS (

    SELECT

        t.transaction_id,
        t.customer_id,
        t.merchant_id,
        t.amount,
        t.currency,
        t.status,
        t.payment_method,
        t.created_at,
        t.ingested_at,

        m.fee_rate,

        ROUND(
            t.amount * m.fee_rate, 2
        ) AS expected_fee_amount,

        ROUND(
            t.amount - expected_fee_amount, 2
        ) AS expected_settlement,

        COALESCE(s.settlement_count, 0)
            AS settlement_count,

        s.settlement_currency,
        s.actual_fee_amount,
        s.actual_settlement,
        s.settled_at,

        s.actual_settlement - expected_settlement
            AS settlement_difference,

        s.actual_fee_amount - expected_fee_amount
            AS fee_difference

    FROM transactions t

    LEFT JOIN merchants m
        ON t.merchant_id = m.merchant_id

    LEFT JOIN settlements s
        ON t.transaction_id = s.transaction_id

)

SELECT

    *,

    CASE

        WHEN status <> 'approved'
            AND settlement_count > 0
            THEN 'UNEXPECTED_SETTLEMENT'

        WHEN status <> 'approved'
            THEN 'NOT_APPLICABLE'

        WHEN settlement_count = 0
            THEN 'MISSING_SETTLEMENT'

        WHEN settlement_count > 1
            THEN 'MULTIPLE_SETTLEMENTS'

        WHEN settlement_currency IS NULL
            OR settlement_currency <> currency
            THEN 'CURRENCY_MISMATCH'

        WHEN actual_fee_amount IS NULL
            OR actual_settlement IS NULL
            THEN 'MISSING_SETTLEMENT_VALUES'

        WHEN ABS(fee_difference) > 0.01
            THEN 'FEE_MISMATCH'

        WHEN ABS(settlement_difference) > 0.01
            THEN 'AMOUNT_MISMATCH'

        ELSE 'RECONCILED'

    END AS reconciliation_status

FROM calculated
