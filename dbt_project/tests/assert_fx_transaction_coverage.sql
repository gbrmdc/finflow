WITH original AS (

    SELECT transaction_id

    FROM {{ ref('fct_transactions') }}

),

converted AS (

    SELECT transaction_id

    FROM {{ ref('fct_transactions_eur') }}

)

SELECT o.transaction_id

FROM original o

LEFT JOIN converted c

    ON o.transaction_id = c.transaction_id

WHERE c.transaction_id IS NULL

UNION ALL

SELECT c.transaction_id

FROM converted c

LEFT JOIN original o

    ON c.transaction_id = o.transaction_id

WHERE o.transaction_id IS NULL