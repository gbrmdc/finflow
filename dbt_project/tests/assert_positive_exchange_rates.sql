SELECT *

FROM {{ ref('stg_exchange_rates') }}

WHERE exchange_rate <= 0

OR exchange_rate IS NULL