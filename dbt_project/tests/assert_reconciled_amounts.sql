
SELECT

    transaction_id,
    settlement_difference,
    fee_difference

FROM {{ ref('fct_transactions') }}

WHERE reconciliation_status = 'RECONCILED'

AND (

    settlement_difference IS NULL

    OR fee_difference IS NULL

    OR ABS(settlement_difference) > 0.01

    OR ABS(fee_difference) > 0.01

)
