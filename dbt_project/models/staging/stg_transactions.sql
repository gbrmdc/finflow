
WITH source_data AS (

    SELECT

        TRIM(transaction_id) AS transaction_id,

        CAST(customer_id AS INTEGER) AS customer_id,

        CAST(merchant_id AS INTEGER) AS merchant_id,

        CAST(amount AS NUMBER(18, 2)) AS amount,

        UPPER(TRIM(currency)) AS currency,

        LOWER(TRIM(status)) AS status,

        LOWER(TRIM(payment_method)) AS payment_method,

        created_at,

        ingested_at

    FROM {{ source('raw', 'transactions') }}

),

deduplicated AS (

    SELECT *

    FROM source_data

    QUALIFY ROW_NUMBER() OVER (

        PARTITION BY transaction_id

        ORDER BY

            CASE
                WHEN status IN (
                    'approved',
                    'declined',
                    'pending'
                ) THEN 0
                ELSE 1
            END,

            CASE
                WHEN merchant_id BETWEEN 1 AND 100
                    THEN 0
                ELSE 1
            END,

            ingested_at DESC,

            HASH(
                customer_id,
                merchant_id,
                amount,
                currency,
                status,
                payment_method,
                created_at
            )

    ) = 1

)

SELECT *
FROM deduplicated
