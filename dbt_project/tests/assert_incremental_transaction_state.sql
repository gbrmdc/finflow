
SELECT

    r.source_row_id,

    r.updated_at AS raw_updated_at,

    i.updated_at AS incremental_updated_at

FROM {{ source('raw', 'transactions') }} r

JOIN {{ ref('int_transactions_incremental') }} i

    ON r.source_row_id = i.source_row_id

WHERE

    r.updated_at IS DISTINCT FROM i.updated_at

    OR r.status IS DISTINCT FROM i.status

    OR r.amount IS DISTINCT FROM i.amount

    OR r.currency IS DISTINCT FROM i.currency

    OR r.customer_id IS DISTINCT FROM i.customer_id

    OR r.merchant_id IS DISTINCT FROM i.merchant_id

    OR r.transaction_id IS DISTINCT FROM i.transaction_id

    OR r.payment_method IS DISTINCT FROM i.payment_method

    OR r.created_at IS DISTINCT FROM i.created_at
