
import logging

from datetime import timedelta
from decimal import Decimal

import pandas as pd
import requests

from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from snowflake.connector.pandas_tools import write_pandas

from utils.connections import get_snowflake_connection
from ingestion.load_snowflake import create_raw_tables


API_URL = "https://api.frankfurter.dev/v2/rates"

BASE_CURRENCY = "EUR"

QUOTE_CURRENCIES = ["USD", "GBP"]

PROVIDER = "ECB"

LOOKBACK_DAYS = 14


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


def get_transaction_date_range(connection):

    with connection.cursor() as cursor:

        cursor.execute("""
            SELECT
                MIN(CAST(CREATED_AT AS DATE)),
                MAX(CAST(CREATED_AT AS DATE))
            FROM FINFLOW.RAW.TRANSACTIONS
        """)

        start_date, end_date = cursor.fetchone()

    if start_date is None or end_date is None:

        raise ValueError(
            "No transactions found in the RAW layer."
        )

    start_date -= timedelta(days=LOOKBACK_DAYS)

    return start_date, end_date


def create_http_session():

    retry = Retry(
        total=3,
        backoff_factor=2,
        status_forcelist=[
            429,
            500,
            502,
            503,
            504
        ],
        allowed_methods=["GET"],
        respect_retry_after_header=True
    )

    session = requests.Session()

    session.mount(
        "https://",
        HTTPAdapter(max_retries=retry)
    )

    return session


def extract_exchange_rates(start_date, end_date):

    params = {
        "base": BASE_CURRENCY,
        "quotes": ",".join(QUOTE_CURRENCIES),
        "from": start_date.isoformat(),
        "to": end_date.isoformat(),
        "providers": PROVIDER
    }

    logger.info(
        "Requesting exchange rates from %s to %s",
        start_date,
        end_date
    )

    with create_http_session() as session:

        response = session.get(
            API_URL,
            params=params,
            timeout=(10, 30)
        )

        response.raise_for_status()

        data = response.json(
            parse_float=Decimal
        )

    if not isinstance(data, list) or not data:

        raise ValueError(
            "Unexpected or empty API response."
        )

    df = pd.DataFrame(data)

    required_columns = {
        "date",
        "base",
        "quote",
        "rate"
    }

    if not required_columns.issubset(df.columns):

        raise ValueError(
            "Unexpected API response schema."
        )

    df = df.rename(
        columns={
            "date": "RATE_DATE",
            "base": "BASE_CURRENCY",
            "quote": "QUOTE_CURRENCY",
            "rate": "EXCHANGE_RATE"
        }
    )

    df["RATE_DATE"] = pd.to_datetime(
        df["RATE_DATE"]
    ).dt.date

    df["PROVIDER"] = PROVIDER

    df["INGESTED_AT"] = pd.Timestamp.now(
        tz="UTC"
    )

    df["BASE_CURRENCY"] = (
        df["BASE_CURRENCY"].str.upper()
    )

    df["QUOTE_CURRENCY"] = (
        df["QUOTE_CURRENCY"].str.upper()
    )

    df = df[[
        "RATE_DATE",
        "BASE_CURRENCY",
        "QUOTE_CURRENCY",
        "EXCHANGE_RATE",
        "PROVIDER",
        "INGESTED_AT"
    ]].copy()

    logger.info(
        "Extracted %s exchange rate records",
        len(df)
    )

    return df


def validate_exchange_rates(df):

    if df.isnull().any().any():

        raise ValueError(
            "Exchange rates contain null values."
        )

    key_columns = [
        "RATE_DATE",
        "BASE_CURRENCY",
        "QUOTE_CURRENCY",
        "PROVIDER"
    ]

    if df.duplicated(subset=key_columns).any():

        raise ValueError(
            "Duplicate exchange rates found."
        )

    if (df["EXCHANGE_RATE"] <= 0).any():

        raise ValueError(
            "Invalid exchange rate detected."
        )

    if set(df["BASE_CURRENCY"]) != {"EUR"}:

        raise ValueError(
            "Unexpected base currency."
        )

    if set(df["QUOTE_CURRENCY"]) != set(
        QUOTE_CURRENCIES
    ):

        raise ValueError(
            "Missing or unexpected quote currencies."
        )

    logger.info(
        "Exchange rate validation successful."
    )


def load_exchange_rates(connection, df):

    with connection.cursor() as cursor:

        cursor.execute("""
            CREATE OR REPLACE TEMPORARY TABLE
                FINFLOW.RAW.TMP_EXCHANGE_RATES
            LIKE FINFLOW.RAW.EXCHANGE_RATES
        """)

    success, chunks, rows, _ = write_pandas(
        conn=connection,
        df=df,
        table_name="TMP_EXCHANGE_RATES",
        database="FINFLOW",
        schema="RAW",
        auto_create_table=False,
        use_logical_type=True
    )

    if not success or rows != len(df):

        raise RuntimeError(
            "Exchange rate loading failed."
        )

    with connection.cursor() as cursor:

        cursor.execute("BEGIN")

        try:

            cursor.execute("""
                MERGE INTO
                    FINFLOW.RAW.EXCHANGE_RATES AS target

                USING
                    FINFLOW.RAW.TMP_EXCHANGE_RATES AS source

                ON target.RATE_DATE = source.RATE_DATE

                AND target.BASE_CURRENCY
                    = source.BASE_CURRENCY

                AND target.QUOTE_CURRENCY
                    = source.QUOTE_CURRENCY

                AND target.PROVIDER = source.PROVIDER

                WHEN MATCHED
                    AND target.EXCHANGE_RATE
                        <> source.EXCHANGE_RATE

                THEN UPDATE SET

                    target.EXCHANGE_RATE
                        = source.EXCHANGE_RATE,

                    target.INGESTED_AT
                        = source.INGESTED_AT

                WHEN NOT MATCHED

                THEN INSERT (
                    RATE_DATE,
                    BASE_CURRENCY,
                    QUOTE_CURRENCY,
                    EXCHANGE_RATE,
                    PROVIDER,
                    INGESTED_AT
                )

                VALUES (
                    source.RATE_DATE,
                    source.BASE_CURRENCY,
                    source.QUOTE_CURRENCY,
                    source.EXCHANGE_RATE,
                    source.PROVIDER,
                    source.INGESTED_AT
                )
            """)

            cursor.execute("COMMIT")

        except Exception:

            cursor.execute("ROLLBACK")

            raise

    logger.info(
        "Exchange rates merged successfully."
    )


def main():

    try:

        with get_snowflake_connection() as connection:

            create_raw_tables(connection)

            start_date, end_date = (
                get_transaction_date_range(connection)
            )

            df = extract_exchange_rates(
                start_date,
                end_date
            )

            validate_exchange_rates(df)

            load_exchange_rates(
                connection,
                df
            )

        logger.info(
            "Exchange rate pipeline completed."
        )

    except Exception:

        logger.exception(
            "Exchange rate pipeline failed."
        )

        raise


if __name__ == "__main__":
    main()
