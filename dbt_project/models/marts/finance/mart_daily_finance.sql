
WITH transactions AS (

    SELECT *
    FROM {{ ref('fct_transactions') }}

),

aggregated AS (

    SELECT

        transaction_date,

        currency,

        COUNT(*) AS total_transactions,

        COUNT_IF(status = 'approved')
            AS approved_transactions,

        COUNT_IF(status = 'declined')
            AS declined_transactions,

        COUNT_IF(status = 'pending')
            AS pending_transactions,

        SUM(approved_amount)
            AS total_payment_volume,

        SUM(
            CASE
                WHEN is_approved
                    THEN expected_fee_amount
                ELSE 0
            END
        ) AS expected_processing_fees,

        SUM(reconciled_fee_amount)
            AS reconciled_processing_fees,

        COUNT_IF(is_reconciled)
            AS reconciled_transactions,

        COUNT_IF(
            is_approved AND NOT is_reconciled
        ) AS unreconciled_transactions,

        COUNT_IF(
            reconciliation_status = 'AMOUNT_MISMATCH'
        ) AS amount_mismatches,

        COUNT_IF(
            reconciliation_status = 'MISSING_SETTLEMENT'
        ) AS missing_settlements,

        SUM(
            CASE
                WHEN reconciliation_status
                    = 'AMOUNT_MISMATCH'
                    THEN ABS(settlement_difference)
                ELSE 0
            END
        ) AS absolute_settlement_difference,

        COUNT_IF(has_chargeback)
            AS chargeback_transactions,

        SUM(chargeback_amount)
            AS total_chargeback_amount

    FROM transactions

    GROUP BY
        transaction_date,
        currency

)

SELECT

    *,

    ROUND(
        100.0 * approved_transactions
        / NULLIF(total_transactions, 0),
        2
    ) AS approval_rate_pct,

    ROUND(
        100.0 * reconciled_transactions
        / NULLIF(approved_transactions, 0),
        2
    ) AS reconciliation_rate_pct,

    ROUND(
        100.0 * chargeback_transactions
        / NULLIF(approved_transactions, 0),
        2
    ) AS chargeback_rate_pct

FROM aggregated
