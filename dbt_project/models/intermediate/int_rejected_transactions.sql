
SELECT *

FROM {{ ref('int_transactions_validated') }}

WHERE NOT is_valid
