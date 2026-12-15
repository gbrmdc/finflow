
SELECT *

FROM {{ ref('mart_daily_finance') }}

WHERE total_transactions <> (

    COALESCE(approved_transactions, 0)
    + COALESCE(declined_transactions, 0)
    + COALESCE(pending_transactions, 0)

)
