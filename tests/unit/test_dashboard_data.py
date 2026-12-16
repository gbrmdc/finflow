
from unittest.mock import call

import pandas as pd
import pytest

from dashboard.data import run_query


pytestmark = pytest.mark.unit


@pytest.fixture(autouse=True)
def clear_query_cache():

    run_query.clear()

    yield

    run_query.clear()


# ============================================================
# QUERY EXECUTION
# ============================================================

def test_run_query_returns_dataframe(
    mocker,
    mock_snowflake
):

    connection, cursor = mock_snowflake

    mocker.patch(
        "dashboard.data.get_snowflake_connection",
        return_value=connection
    )

    result = run_query(
        "SELECT TRANSACTION_ID, AMOUNT "
        "FROM TRANSACTIONS"
    )

    assert isinstance(
        result,
        pd.DataFrame
    )

    assert len(result) == 2

    assert result.columns.tolist() == [
        "transaction_id",
        "amount"
    ]

    assert result["amount"].tolist() == [
        100.0,
        250.0
    ]


# ============================================================
# ROLE CONFIGURATION
# ============================================================

def test_run_query_uses_dashboard_role(
    mocker,
    mock_snowflake
):

    connection, cursor = mock_snowflake

    mocker.patch(
        "dashboard.data.get_snowflake_connection",
        return_value=connection
    )

    run_query("SELECT 1")

    assert cursor.execute.call_args_list == [
        call("USE ROLE FINFLOW_DASHBOARD_ROLE"),
        call("USE SECONDARY ROLES NONE"),
        call("SELECT 1"),
    ]


# ============================================================
# PARAMETERIZED QUERIES
# ============================================================

def test_run_query_with_parameters(
    mocker,
    mock_snowflake
):

    connection, cursor = mock_snowflake

    mocker.patch(
        "dashboard.data.get_snowflake_connection",
        return_value=connection
    )

    query = """
    SELECT *
    FROM TRANSACTIONS
    WHERE TRANSACTION_DATE BETWEEN %s AND %s
    """

    params = (
        "2026-01-01",
        "2026-12-31"
    )

    run_query(query, params)

    cursor.execute.assert_called_with(
        query,
        params
    )


# ============================================================
# EMPTY RESULTS
# ============================================================

def test_run_query_empty_result(
    mocker,
    mock_snowflake
):

    connection, cursor = mock_snowflake

    cursor.fetchall.return_value = []

    mocker.patch(
        "dashboard.data.get_snowflake_connection",
        return_value=connection
    )

    result = run_query(
        "SELECT * FROM EMPTY_TABLE"
    )

    assert result.empty

    assert result.columns.tolist() == [
        "transaction_id",
        "amount"
    ]


# ============================================================
# CONNECTION CLEANUP
# ============================================================

def test_run_query_closes_connection(
    mocker,
    mock_snowflake
):

    connection, cursor = mock_snowflake

    mocker.patch(
        "dashboard.data.get_snowflake_connection",
        return_value=connection
    )

    run_query("SELECT 1")

    connection.close.assert_called_once()


def test_run_query_closes_connection_on_error(
    mocker,
    mock_snowflake
):

    connection, cursor = mock_snowflake

    mocker.patch(
        "dashboard.data.get_snowflake_connection",
        return_value=connection
    )

    cursor.execute.side_effect = [
        None,
        None,
        RuntimeError("Simulated database error")
    ]

    with pytest.raises(
        RuntimeError,
        match="Simulated database error"
    ):

        run_query("SELECT * FROM TRANSACTIONS")

    connection.close.assert_called_once()
