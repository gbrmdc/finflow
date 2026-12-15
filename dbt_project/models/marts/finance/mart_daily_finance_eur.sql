WITH transactions AS (

    SELECT *

    FROM {{ ref('fct_transactions_eur') }}

),

aggregated AS (

    SELECT

        transaction_date,

        'EUR' AS reporting_currency,

        COUNT(*) AS total_transactions,

        COUNT(
            CASE WHEN is_approved THEN 1 END
        ) AS approved_transactions,

        COUNT(
            CASE WHEN status = 'declined' THEN 1 END
        ) AS declined_transactions,

        COUNT(
            CASE WHEN status = 'pending' THEN 1 END
        ) AS pending_transactions,

        COUNT(
            CASE WHEN is_reconciled THEN 1 END
        ) AS reconciled_transactions,

        COUNT(
            CASE
                WHEN is_approved
                    AND NOT is_reconciled
                THEN 1
            END
        ) AS unreconciled_transactions,

        SUM(approved_amount_eur)
            AS total_payment_volume_eur,

        SUM(
            CASE
                WHEN is_approved
                    THEN expected_fee_amount_eur
                ELSE 0
            END
        ) AS expected_processing_fees_eur,

        SUM(reconciled_fee_amount_eur)
            AS reconciled_processing_fees_eur,

        COUNT(
            CASE WHEN has_chargeback THEN 1 END
        ) AS chargeback_transactions,

        SUM(chargeback_amount_eur)
            AS total_chargeback_amount_eur,

        SUM(
            CASE
                WHEN reconciliation_status
                    = 'AMOUNT_MISMATCH'
                    THEN ABS(settlement_difference_eur)
                ELSE 0
            END
        ) AS absolute_settlement_difference_eur,

        COUNT(
            CASE
                WHEN fx_rate IS NULL
                THEN 1
            END
        ) AS missing_fx_rate_transactions,

        COUNT(
            CASE
                WHEN is_forward_filled
                THEN 1
            END
        ) AS forward_filled_fx_transactions

    FROM transactions

    GROUP BY transaction_date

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
