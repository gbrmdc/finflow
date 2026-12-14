
import logging
from pathlib import Path

import pandas as pd

from sqlalchemy import text
from snowflake.connector.pandas_tools import write_pandas

from utils.connections import (
    get_postgres_engine,
    get_snowflake_connection
)


ROOT_DIR = Path(__file__).resolve().parents[1]

TABLES = [
    "customers",
    "merchants",
    "transactions",
    "settlements",
    "chargebacks"
]


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def create_raw_tables(connection):

    sql_path = ROOT_DIR / "infra" / "snowflake_raw_tables.sql"

    statements = sql_path.read_text().split(";")

    with connection.cursor() as cursor:

        for statement in statements:

            if statement.strip():
                cursor.execute(statement)


def extract_table(engine, table_name):

    query = text(
        f"SELECT * FROM public.{table_name}"
    )

    df = pd.read_sql(
        query,
        engine,
        coerce_float=False
    )

    df.columns = df.columns.str.upper()

    df["INGESTED_AT"] = pd.Timestamp.now(tz="UTC")

    logger.info(
        "Extracted %s rows from %s",
        len(df),
        table_name
    )

    return df


def load_temporary_table(connection, df, table_name):

    target_table = table_name.upper()
    temp_table = f"TMP_{target_table}"

    with connection.cursor() as cursor:

        cursor.execute(f"""
            CREATE OR REPLACE TEMPORARY TABLE
                FINFLOW.RAW.{temp_table}
            LIKE FINFLOW.RAW.{target_table}
        """)

    success, chunks, rows, _ = write_pandas(
        conn=connection,
        df=df,
        table_name=temp_table,
        database="FINFLOW",
        schema="RAW",
        chunk_size=10_000,
        auto_create_table=False,
        use_logical_type=True
    )

    if not success or rows != len(df):

        raise RuntimeError(
            f"Load validation failed for {target_table}"
        )

    logger.info(
        "Loaded %s rows into %s",
        rows,
        temp_table
    )


def publish_tables(connection):

    with connection.cursor() as cursor:

        cursor.execute("BEGIN")

        try:

            for table_name in TABLES:

                target = table_name.upper()

                cursor.execute(f"""
                    DELETE FROM FINFLOW.RAW.{target}
                """)

                cursor.execute(f"""
                    INSERT INTO FINFLOW.RAW.{target}
                    SELECT *
                    FROM FINFLOW.RAW.TMP_{target}
                """)

            cursor.execute("COMMIT")

        except Exception:

            cursor.execute("ROLLBACK")

            raise


def main():

    engine = get_postgres_engine()

    try:

        with get_snowflake_connection() as connection:

            create_raw_tables(connection)

            for table_name in TABLES:

                df = extract_table(
                    engine,
                    table_name
                )

                load_temporary_table(
                    connection,
                    df,
                    table_name
                )

            publish_tables(connection)

        logger.info(
            "Full load completed successfully."
        )

    except Exception:

        logger.exception("Pipeline execution failed.")

        raise

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()
