
WITH reconciliation AS (

    SELECT *
    FROM {{ ref('int_payment_reconciliation') }}

),

chargebacks AS (

    SELECT

        transaction_id,

        COUNT(*) AS chargeback_count,

        SUM(amount) AS chargeback_amount,

        MIN(chargeback_at) AS first_chargeback_at

    FROM {{ ref('stg_chargebacks') }}

    GROUP BY transaction_id

)

SELECT

    r.transaction_id,
    r.customer_id,
    r.merchant_id,

    CAST(r.created_at AS DATE)
        AS transaction_date,

    r.created_at,
    r.amount,
    r.currency,
    r.status,
    r.payment_method,

    r.fee_rate,
    r.expected_fee_amount,
    r.actual_fee_amount,
    r.expected_settlement,
    r.actual_settlement,
    r.settlement_count,
    r.settlement_difference,
    r.fee_difference,
    r.reconciliation_status,
    r.settled_at,

    COALESCE(c.chargeback_count, 0)
        AS chargeback_count,

    COALESCE(c.chargeback_amount, 0)
        AS chargeback_amount,

    c.first_chargeback_at,

    COALESCE(c.chargeback_count, 0) > 0
        AS has_chargeback,

    r.status = 'approved'
        AS is_approved,

    r.reconciliation_status = 'RECONCILED'
        AS is_reconciled,

    CASE
        WHEN r.status = 'approved'
            THEN r.amount
        ELSE 0
    END AS approved_amount,

    CASE
        WHEN r.reconciliation_status = 'RECONCILED'
            THEN r.actual_fee_amount
        ELSE 0
    END AS reconciled_fee_amount,

    r.ingested_at

FROM reconciliation r

LEFT JOIN chargebacks c
    ON r.transaction_id = c.transaction_id
