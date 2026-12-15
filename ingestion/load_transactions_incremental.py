
import logging

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pandas as pd

from sqlalchemy import text
from snowflake.connector.pandas_tools import write_pandas

from utils.connections import (
    get_postgres_engine,
    get_snowflake_connection
)


ROOT_DIR = Path(__file__).resolve().parents[1]

PIPELINE_NAME = "transactions_incremental"

LOOKBACK_MINUTES = 5

INITIAL_WATERMARK = datetime(
    1970, 1, 1, tzinfo=timezone.utc
)


COLUMNS = [

    "TRANSACTION_ID",
    "CUSTOMER_ID",
    "MERCHANT_ID",
    "AMOUNT",
    "CURRENCY",
    "STATUS",
    "PAYMENT_METHOD",
    "CREATED_AT",
    "INGESTED_AT",
    "SOURCE_ROW_ID",
    "UPDATED_AT"

]


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def setup_infrastructure(connection):

    sql_path = (
        ROOT_DIR
        / "infra"
        / "snowflake_incremental_setup.sql"
    )

    statements = sql_path.read_text().split(";")

    with connection.cursor() as cursor:

        for statement in statements:

            if statement.strip():

                cursor.execute(statement)


def get_watermark(connection):

    with connection.cursor() as cursor:

        cursor.execute("""

            SELECT LAST_WATERMARK

            FROM FINFLOW.RAW.PIPELINE_STATE

            WHERE PIPELINE_NAME = %s

        """, (PIPELINE_NAME,))

        result = cursor.fetchone()

    if result is None:

        return INITIAL_WATERMARK, True

    return result[0], False


def get_source_cutoff(engine):

    with engine.connect() as connection:

        return connection.execute(

            text("SELECT clock_timestamp()")

        ).scalar_one()


def extract_transactions(engine, watermark, cutoff):

    lower_bound = watermark - timedelta(
        minutes=LOOKBACK_MINUTES
    )

    query = text("""

        SELECT

            transaction_id,
            customer_id,
            merchant_id,
            amount,
            currency,
            status,
            payment_method,
            created_at,
            source_row_id,
            updated_at

        FROM public.transactions

        WHERE updated_at >= :lower_bound

        AND updated_at <= :cutoff

        ORDER BY updated_at, source_row_id

    """)

    df = pd.read_sql(

        query,

        engine,

        params={

            "lower_bound": lower_bound,

            "cutoff": cutoff

        },

        coerce_float=False

    )

    df.columns = df.columns.str.upper()

    df["INGESTED_AT"] = pd.Timestamp.now(
        tz="UTC"
    )

    df = df[COLUMNS]

    logger.info(
        "Extracted %s transaction rows",
        len(df)
    )

    return df


def load_temporary_table(connection, df):

    if df["SOURCE_ROW_ID"].isnull().any():

        raise ValueError(
            "Null source row identifiers."
        )

    if df["SOURCE_ROW_ID"].duplicated().any():

        raise ValueError(
            "Duplicate source row identifiers."
        )

    with connection.cursor() as cursor:

        cursor.execute("""

            CREATE OR REPLACE TEMPORARY TABLE
                FINFLOW.RAW.TMP_INCREMENTAL_TRANSACTIONS

            LIKE FINFLOW.RAW.TRANSACTIONS

        """)

    success, chunks, rows, _ = write_pandas(

        conn=connection,

        df=df,

        table_name="TMP_INCREMENTAL_TRANSACTIONS",

        database="FINFLOW",

        schema="RAW",

        chunk_size=10_000,

        auto_create_table=False,

        use_logical_type=True

    )

    if not success or rows != len(df):

        raise RuntimeError(
            "Temporary table loading failed."
        )


def merge_transactions(
    cursor,
    is_initial_load,
    rows_extracted
):

    column_list = ", ".join(COLUMNS)

    source_values = ", ".join(

        f"source.{column}"

        for column in COLUMNS

    )

    update_columns = [

        column

        for column in COLUMNS

        if column != "SOURCE_ROW_ID"

    ]

    update_statement = ", ".join(

        f"target.{column} = source.{column}"

        for column in update_columns

    )

    if is_initial_load:

        if rows_extracted == 0:

            raise RuntimeError(
                "Initial load cannot be empty."
            )

        cursor.execute("""

            DELETE FROM FINFLOW.RAW.TRANSACTIONS

        """)

    if rows_extracted == 0:

        return

    cursor.execute(f"""

        MERGE INTO FINFLOW.RAW.TRANSACTIONS AS target

        USING FINFLOW.RAW.TMP_INCREMENTAL_TRANSACTIONS
            AS source

        ON target.SOURCE_ROW_ID
            = source.SOURCE_ROW_ID

        WHEN MATCHED

            AND (

                target.UPDATED_AT IS NULL

                OR source.UPDATED_AT
                    > target.UPDATED_AT

            )

        THEN UPDATE SET

            {update_statement}

        WHEN NOT MATCHED

        THEN INSERT (

            {column_list}

        )

        VALUES (

            {source_values}

        )

    """)


def update_watermark(cursor, cutoff, rows):

    cursor.execute("""

        MERGE INTO FINFLOW.RAW.PIPELINE_STATE
            AS target

        USING (

            SELECT

                %s AS PIPELINE_NAME,

                %s AS LAST_WATERMARK,

                %s AS LAST_ROWS_LOADED

        ) AS source

        ON target.PIPELINE_NAME
            = source.PIPELINE_NAME

        WHEN MATCHED THEN UPDATE SET

            LAST_WATERMARK = source.LAST_WATERMARK,

            LAST_SUCCESS_AT = CURRENT_TIMESTAMP(),

            LAST_ROWS_LOADED = source.LAST_ROWS_LOADED

        WHEN NOT MATCHED THEN INSERT (

            PIPELINE_NAME,

            LAST_WATERMARK,

            LAST_SUCCESS_AT,

            LAST_ROWS_LOADED

        )

        VALUES (

            source.PIPELINE_NAME,

            source.LAST_WATERMARK,

            CURRENT_TIMESTAMP(),

            source.LAST_ROWS_LOADED

        )

    """, (PIPELINE_NAME, cutoff, rows))


def log_run_start(connection, run_id, watermark):

    with connection.cursor() as cursor:

        cursor.execute("""

            INSERT INTO FINFLOW.RAW.PIPELINE_RUNS (

                RUN_ID,

                PIPELINE_NAME,

                STARTED_AT,

                STATUS,

                WATERMARK_BEFORE

            )

            VALUES (

                %s,

                %s,

                CURRENT_TIMESTAMP(),

                'RUNNING',

                %s

            )

        """, (

            run_id,

            PIPELINE_NAME,

            watermark

        ))


def log_run_failure(
    connection,
    run_id,
    rows,
    error_message
):

    with connection.cursor() as cursor:

        cursor.execute("""

            UPDATE FINFLOW.RAW.PIPELINE_RUNS

            SET

                FINISHED_AT = CURRENT_TIMESTAMP(),

                STATUS = 'FAILED',

                ROWS_EXTRACTED = %s,

                ERROR_MESSAGE = %s

            WHERE RUN_ID = %s

        """, (

            rows,

            error_message[:2000],

            run_id

        ))


def main():

    run_id = str(uuid4())

    rows = 0

    engine = get_postgres_engine()

    try:

        with get_snowflake_connection() as connection:

            connection.autocommit(True)

            setup_infrastructure(connection)

            watermark, is_initial_load = (
                get_watermark(connection)
            )

            logger.info(
                "Current watermark: %s",
                watermark
            )

            logger.info(
                "Initial load: %s",
                is_initial_load
            )

            log_run_start(
                connection,
                run_id,
                watermark
            )

            try:

                cutoff = get_source_cutoff(engine)

                if cutoff < watermark:

                    raise RuntimeError(
                        "Source clock is behind watermark."
                    )

                df = extract_transactions(
                    engine,
                    watermark,
                    cutoff
                )

                rows = len(df)

                if rows > 0:

                    load_temporary_table(
                        connection,
                        df
                    )

                with connection.cursor() as cursor:

                    cursor.execute("BEGIN")

                    try:

                        merge_transactions(

                            cursor,

                            is_initial_load,

                            rows

                        )

                        update_watermark(

                            cursor,

                            cutoff,

                            rows

                        )

                        cursor.execute("""

                            UPDATE FINFLOW.RAW.PIPELINE_RUNS

                            SET

                                FINISHED_AT =
                                    CURRENT_TIMESTAMP(),

                                STATUS = 'SUCCESS',

                                ROWS_EXTRACTED = %s,

                                WATERMARK_AFTER = %s

                            WHERE RUN_ID = %s

                        """, (

                            rows,

                            cutoff,

                            run_id

                        ))

                        cursor.execute("COMMIT")

                    except Exception:

                        cursor.execute("ROLLBACK")

                        raise

            except Exception as error:

                log_run_failure(

                    connection,

                    run_id,

                    rows,

                    str(error)

                )

                raise

        logger.info(
            "Incremental load completed. Rows: %s",
            rows
        )

    finally:

        engine.dispose()


if __name__ == "__main__":

    main()
