
WITH raw_transactions AS (

    SELECT source_row_id

    FROM {{ source('raw', 'transactions') }}

),

incremental_transactions AS (

    SELECT source_row_id

    FROM {{ ref('int_transactions_incremental') }}

)

SELECT r.source_row_id

FROM raw_transactions r

LEFT JOIN incremental_transactions i

    ON r.source_row_id = i.source_row_id

WHERE i.source_row_id IS NULL

UNION ALL

SELECT i.source_row_id

FROM incremental_transactions i

LEFT JOIN raw_transactions r

    ON i.source_row_id = r.source_row_id

WHERE r.source_row_id IS NULL
