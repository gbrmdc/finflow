
SELECT

    TRIM(settlement_id) AS settlement_id,

    TRIM(transaction_id) AS transaction_id,

    UPPER(TRIM(currency)) AS currency,

    CAST(fee_amount AS NUMBER(18, 2))
        AS fee_amount,

    CAST(settlement_amount AS NUMBER(18, 2))
        AS settlement_amount,

    settled_at,

    ingested_at

FROM {{ source('raw', 'settlements') }}
