
SELECT

    TRIM(chargeback_id) AS chargeback_id,

    TRIM(transaction_id) AS transaction_id,

    CAST(amount AS NUMBER(18, 2)) AS amount,

    UPPER(TRIM(currency)) AS currency,

    LOWER(TRIM(reason)) AS reason,

    chargeback_at,

    ingested_at

FROM {{ source('raw', 'chargebacks') }}
