WITH source_data AS (

    SELECT

        source_row_id,

        TRIM(transaction_id)
            AS transaction_id,

        CAST(customer_id AS INTEGER)
            AS customer_id,

        CAST(merchant_id AS INTEGER)
            AS merchant_id,

        CAST(amount AS NUMBER(18, 2))
            AS amount,

        UPPER(TRIM(currency))
            AS currency,

        LOWER(TRIM(status))
            AS status,

        LOWER(TRIM(payment_method))
            AS payment_method,

        created_at,

        updated_at,

        ingested_at

    FROM {{ ref('int_transactions_incremental') }}

),

merchants AS (

    SELECT merchant_id

    FROM {{ ref('stg_merchants') }}

),

deduplicated AS (

    SELECT s.*

    FROM source_data s

    LEFT JOIN merchants m

        ON s.merchant_id = m.merchant_id

    QUALIFY ROW_NUMBER() OVER (

        PARTITION BY s.transaction_id

        ORDER BY

            CASE

                WHEN s.status IN (

                    'approved',

                    'declined',

                    'pending'

                )

                THEN 0

                ELSE 1

            END,

            CASE

                WHEN m.merchant_id IS NOT NULL

                THEN 0

                ELSE 1

            END,

            s.updated_at DESC NULLS LAST,

            s.ingested_at DESC,

            s.source_row_id

    ) = 1

)

SELECT *

FROM deduplicated
