{% macro validate_pipeline() %}

    {% set validation_query %}

        WITH raw_data AS (

            SELECT

                COUNT(*) AS raw_count,

                COUNT(DISTINCT source_row_id)
                    AS unique_source_rows,

                COUNT(DISTINCT transaction_id)
                    AS unique_transactions

            FROM {{ source('raw', 'transactions') }}

        ),

        incremental AS (

            SELECT

                COUNT(*) AS incremental_count

            FROM {{ ref('int_transactions_incremental') }}

        ),

        staging AS (

            SELECT

                COUNT(*) AS staging_count

            FROM {{ ref('stg_transactions') }}

        ),

        rejected AS (

            SELECT

                COUNT(*) AS rejected_count

            FROM {{ ref('int_rejected_transactions') }}

        ),

        fact AS (

            SELECT

                COUNT(*) AS fact_count

            FROM {{ ref('fct_transactions') }}

        ),

        fact_eur AS (

            SELECT

                COUNT(*) AS fact_eur_count,

                COUNT(
                    CASE
                        WHEN fx_rate IS NULL
                            OR fx_rate <= 0
                        THEN 1
                    END
                ) AS missing_fx_rates,

                COALESCE(
                    SUM(approved_amount_eur), 0
                ) AS fact_tpv_eur

            FROM {{ ref('fct_transactions_eur') }}

        ),

        daily_mart AS (

            SELECT

                COALESCE(
                    SUM(total_transactions), 0
                ) AS mart_transaction_count,

                COALESCE(
                    SUM(total_payment_volume_eur), 0
                ) AS mart_tpv_eur

            FROM {{ ref('mart_daily_finance_eur') }}

        )

        SELECT

            raw_count,

            unique_source_rows,

            unique_transactions,

            incremental_count,

            staging_count,

            rejected_count,

            fact_count,

            fact_eur_count,

            missing_fx_rates,

            mart_transaction_count,

            fact_tpv_eur,

            mart_tpv_eur

        FROM raw_data

        CROSS JOIN incremental

        CROSS JOIN staging

        CROSS JOIN rejected

        CROSS JOIN fact

        CROSS JOIN fact_eur

        CROSS JOIN daily_mart

    {% endset %}


    {% if execute %}

        {% set results = run_query(validation_query) %}

        {% set row = results.rows[0] %}

        {% set raw_count = row[0] %}
        {% set unique_source_rows = row[1] %}
        {% set unique_transactions = row[2] %}
        {% set incremental_count = row[3] %}
        {% set staging_count = row[4] %}
        {% set rejected_count = row[5] %}
        {% set fact_count = row[6] %}
        {% set fact_eur_count = row[7] %}
        {% set missing_fx_rates = row[8] %}
        {% set mart_transaction_count = row[9] %}
        {% set fact_tpv_eur = row[10] %}
        {% set mart_tpv_eur = row[11] %}


        {{ log("RAW rows: " ~ raw_count, info=True) }}

        {{ log("Incremental rows: " ~ incremental_count, info=True) }}

        {{ log("Staging rows: " ~ staging_count, info=True) }}

        {{ log("Rejected rows: " ~ rejected_count, info=True) }}

        {{ log("Fact rows: " ~ fact_count, info=True) }}

        {{ log("Missing FX rates: " ~ missing_fx_rates, info=True) }}

        {{ log("Total TPV EUR: " ~ mart_tpv_eur, info=True) }}


        {% if raw_count == 0 %}

            {{ exceptions.raise_compiler_error(
                "RAW transactions table is empty."
            ) }}

        {% endif %}


        {% if raw_count != unique_source_rows %}

            {{ exceptions.raise_compiler_error(
                "Duplicate or missing physical source row IDs."
            ) }}

        {% endif %}


        {% if raw_count != incremental_count %}

            {{ exceptions.raise_compiler_error(
                "RAW and incremental row counts do not match."
            ) }}

        {% endif %}


        {% if unique_transactions != staging_count %}

            {{ exceptions.raise_compiler_error(
                "Staging transaction count mismatch."
            ) }}

        {% endif %}


        {% if staging_count != rejected_count + fact_count %}

            {{ exceptions.raise_compiler_error(
                "Transactions lost during transformation."
            ) }}

        {% endif %}


        {% if fact_count != fact_eur_count %}

            {{ exceptions.raise_compiler_error(
                "Transaction count mismatch after FX conversion."
            ) }}

        {% endif %}


        {% if missing_fx_rates != 0 %}

            {{ exceptions.raise_compiler_error(
                "Missing or invalid exchange rates."
            ) }}

        {% endif %}


        {% if mart_transaction_count != fact_count %}

            {{ exceptions.raise_compiler_error(
                "Daily mart transaction count mismatch."
            ) }}

        {% endif %}


        {% if fact_tpv_eur != mart_tpv_eur %}

            {{ exceptions.raise_compiler_error(
                "Financial aggregation mismatch."
            ) }}

        {% endif %}


        {{ log(
            "All pipeline validations passed.",
            info=True
        ) }}

    {% endif %}

{% endmacro %}
