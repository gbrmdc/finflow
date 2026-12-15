
SELECT

    merchant_id,

    merchant_name,

    category,

    country,

    fee_rate

FROM {{ ref('stg_merchants') }}
