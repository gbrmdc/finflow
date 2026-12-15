WITH expected AS (

    SELECT transaction_id

    FROM {{ ref('int_transactions_validated') }}

    WHERE is_valid

),

actual AS (

    SELECT transaction_id

    FROM {{ ref('fct_transactions') }}

)

SELECT e.transaction_id

FROM expected e

LEFT JOIN actual a
    ON e.transaction_id = a.transaction_id

WHERE a.transaction_id IS NULL

UNION ALL

SELECT a.transaction_id

FROM actual a

LEFT JOIN expected e
    ON a.transaction_id = e.transaction_id

WHERE e.transaction_id IS NULL
