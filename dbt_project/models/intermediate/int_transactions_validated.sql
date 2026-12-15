
WITH transactions AS (

    SELECT *
    FROM {{ ref('stg_transactions') }}

),

customers AS (

    SELECT customer_id
    FROM {{ ref('stg_customers') }}

),

merchants AS (

    SELECT merchant_id
    FROM {{ ref('stg_merchants') }}

),

validated AS (

    SELECT

        t.*,

        CASE
            WHEN t.status IS NULL
                OR t.status NOT IN (
                    'approved',
                    'declined',
                    'pending'
                )
                THEN TRUE
            ELSE FALSE
        END AS is_invalid_status,

        CASE
            WHEN c.customer_id IS NULL
                THEN TRUE
            ELSE FALSE
        END AS is_invalid_customer,

        CASE
            WHEN m.merchant_id IS NULL
                THEN TRUE
            ELSE FALSE
        END AS is_invalid_merchant,

        CASE
            WHEN t.amount IS NULL
                OR t.amount <= 0
                THEN TRUE
            ELSE FALSE
        END AS is_invalid_amount,

        CASE
            WHEN t.currency IS NULL
                OR t.currency NOT IN ('EUR', 'USD', 'GBP')
                THEN TRUE
            ELSE FALSE
        END AS is_invalid_currency

    FROM transactions t

    LEFT JOIN customers c
        ON t.customer_id = c.customer_id

    LEFT JOIN merchants m
        ON t.merchant_id = m.merchant_id

)

SELECT

    *,

    NOT (
        is_invalid_status
        OR is_invalid_customer
        OR is_invalid_merchant
        OR is_invalid_amount
        OR is_invalid_currency
    ) AS is_valid

FROM validated
