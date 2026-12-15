
{{ config(

    materialized='incremental',

    unique_key='source_row_id',

    incremental_strategy='merge',

    on_schema_change='fail'

) }}


SELECT

    source_row_id,

    transaction_id,

    customer_id,

    merchant_id,

    amount,

    currency,

    status,

    payment_method,

    created_at,

    updated_at,

    ingested_at

FROM {{ source('raw', 'transactions') }}

{% if is_incremental() %}

WHERE ingested_at >= (

    SELECT

        COALESCE(

            DATEADD(

                'minute',

                -5,

                MAX(ingested_at)

            ),

            '1970-01-01'::TIMESTAMP_TZ

        )

    FROM {{ this }}

)

{% endif %}
