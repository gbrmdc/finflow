
import os

from datetime import date

import pandas as pd
import pytest

from sqlalchemy import text

from utils.connections import (
    get_postgres_engine,
    get_snowflake_connection,
)

from ingestion.load_transactions_incremental import (
    get_source_cutoff,
)

from ingestion.load_exchange_rates import (
    extract_exchange_rates,
    validate_exchange_rates,
)

from dashboard.data import run_query
from dashboard.queries import DATE_RANGE


# ============================================================
# TEST CONFIGURATION
# ============================================================

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        os.getenv("FINFLOW_RUN_INTEGRATION") != "1",
        reason=(
            "Integration tests require external services. "
            "Set FINFLOW_RUN_INTEGRATION=1 to enable."
        )
    )
]


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def postgres_engine():

    engine = get_postgres_engine()

    try:

        yield engine

    finally:

        engine.dispose()


@pytest.fixture
def snowflake_connection():

    connection = get_snowflake_connection()

    try:

        yield connection

    finally:

        connection.close()


# ============================================================
# POSTGRESQL
# ============================================================

def test_postgres_connection(postgres_engine):

    with postgres_engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        ).scalar_one()

    assert result == 1

    cutoff = get_source_cutoff(
        postgres_engine
    )

    assert cutoff is not None

    assert cutoff.utcoffset() is not None


def test_postgres_source_schema(postgres_engine):

    query = text("""
        SELECT COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = 'public'
          AND TABLE_NAME = 'transactions'
    """)

    with postgres_engine.connect() as connection:

        columns = set(
            connection.execute(query).scalars()
        )

    required_columns = {
        "transaction_id",
        "customer_id",
        "merchant_id",
        "amount",
        "currency",
        "status",
        "payment_method",
        "created_at",
        "source_row_id",
        "updated_at"
    }

    assert required_columns.issubset(columns), (
        f"Missing columns: "
        f"{required_columns - columns}"
    )


# ============================================================
# SNOWFLAKE
# ============================================================

def test_snowflake_connection(
    snowflake_connection
):

    with snowflake_connection.cursor() as cursor:

        cursor.execute("SELECT 1")

        result = cursor.fetchone()

        assert result[0] == 1

        cursor.execute("""
            SELECT
                CURRENT_USER(),
                CURRENT_ROLE(),
                CURRENT_WAREHOUSE()
        """)

        user, role, warehouse = cursor.fetchone()

    assert user is not None

    assert role == "FINFLOW_INGESTION_ROLE"

    assert warehouse is not None


def test_snowflake_dashboard_access():

    run_query.clear()

    try:

        session = run_query("""
            SELECT CURRENT_ROLE() AS ROLE_NAME
        """)

        assert session.iloc[0]["role_name"] == (
            "FINFLOW_DASHBOARD_ROLE"
        )

        date_range = run_query(DATE_RANGE)

        assert len(date_range) == 1

        assert date_range.columns.tolist() == [
            "min_date",
            "max_date"
        ]

        min_date = pd.to_datetime(
            date_range.iloc[0]["min_date"]
        )

        max_date = pd.to_datetime(
            date_range.iloc[0]["max_date"]
        )

        assert pd.notna(min_date)

        assert pd.notna(max_date)

        assert min_date <= max_date

    finally:

        run_query.clear()


# ============================================================
# FRANKFURTER API
# ============================================================

def test_frankfurter_api():

    start = date(2026, 1, 5)

    end = date(2026, 1, 9)

    rates = extract_exchange_rates(
        start,
        end
    )

    assert not rates.empty

    validate_exchange_rates(rates)

    assert set(
        rates["BASE_CURRENCY"]
    ) == {"EUR"}

    assert set(
        rates["QUOTE_CURRENCY"]
    ) == {"USD", "GBP"}

    assert (
        rates["EXCHANGE_RATE"] > 0
    ).all()

    assert rates["RATE_DATE"].between(
        start,
        end
    ).all()
