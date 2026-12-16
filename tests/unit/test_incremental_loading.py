
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import MagicMock

import pandas as pd
import pytest

from ingestion import load_transactions_incremental as loader


pytestmark = pytest.mark.unit


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def watermark():

    return datetime(
        2026, 6, 1, 10, 0,
        tzinfo=timezone.utc
    )


@pytest.fixture
def cutoff(watermark):

    return watermark + timedelta(hours=1)


@pytest.fixture
def source_transactions(watermark):

    return pd.DataFrame({
        "transaction_id": ["TX001", "TX001"],
        "customer_id": [1, 1],
        "merchant_id": [10, 10],
        "amount": [
            Decimal("100.50"),
            Decimal("100.50")
        ],
        "currency": ["EUR", "EUR"],
        "status": ["approved", "approved"],
        "payment_method": [
            "credit_card",
            "credit_card"
        ],
        "created_at": [watermark, watermark],
        "source_row_id": [101, 102],
        "updated_at": [watermark, watermark]
    })


@pytest.fixture
def transactions(source_transactions):

    dataframe = source_transactions.copy()

    dataframe.columns = dataframe.columns.str.upper()

    dataframe["INGESTED_AT"] = pd.Timestamp.now(
        tz="UTC"
    )

    return dataframe[loader.COLUMNS]


@pytest.fixture
def pipeline(
    mocker,
    mock_snowflake,
    watermark,
    cutoff,
    transactions
):

    connection, cursor = mock_snowflake

    engine = MagicMock(
        name="postgres_engine"
    )

    context = MagicMock()

    context.__enter__.return_value = connection

    mocker.patch.object(
        loader,
        "get_postgres_engine",
        return_value=engine
    )

    mocker.patch.object(
        loader,
        "get_snowflake_connection",
        return_value=context
    )

    mocker.patch.object(
        loader,
        "uuid4",
        return_value="test-run-001"
    )

    setup = mocker.patch.object(
        loader,
        "setup_infrastructure"
    )

    get_watermark = mocker.patch.object(
        loader,
        "get_watermark",
        return_value=(watermark, False)
    )

    get_cutoff = mocker.patch.object(
        loader,
        "get_source_cutoff",
        return_value=cutoff
    )

    extract = mocker.patch.object(
        loader,
        "extract_transactions",
        return_value=transactions
    )

    load = mocker.patch.object(
        loader,
        "load_temporary_table"
    )

    return {
        "engine": engine,
        "connection": connection,
        "cursor": cursor,
        "setup": setup,
        "get_watermark": get_watermark,
        "get_cutoff": get_cutoff,
        "extract": extract,
        "load": load,
        "transactions": transactions,
        "watermark": watermark,
        "cutoff": cutoff
    }


def executed_statements(cursor):

    return [
        " ".join(item.args[0].split())
        for item in cursor.execute.call_args_list
    ]


# ============================================================
# INFRASTRUCTURE
# ============================================================

def test_setup_infrastructure(
    mocker,
    mock_snowflake
):

    connection, cursor = mock_snowflake

    mocker.patch.object(
        loader.Path,
        "read_text",
        return_value=(
            "CREATE TABLE TEST_A (ID INT);"
            "\n"
            "CREATE TABLE TEST_B (ID INT);"
            "\n"
        )
    )

    loader.setup_infrastructure(connection)

    assert executed_statements(cursor) == [
        "CREATE TABLE TEST_A (ID INT)",
        "CREATE TABLE TEST_B (ID INT)"
    ]


# ============================================================
# WATERMARK RETRIEVAL
# ============================================================

def test_initial_watermark(mock_snowflake):

    connection, cursor = mock_snowflake

    cursor.fetchone.return_value = None

    result, is_initial_load = (
        loader.get_watermark(connection)
    )

    assert result == datetime(
        1970, 1, 1,
        tzinfo=timezone.utc
    )

    assert is_initial_load is True


def test_existing_watermark(
    mock_snowflake,
    watermark
):

    connection, cursor = mock_snowflake

    cursor.fetchone.return_value = (
        watermark,
    )

    result, is_initial_load = (
        loader.get_watermark(connection)
    )

    assert result == watermark

    assert is_initial_load is False


def test_watermark_query_parameters(
    mock_snowflake,
    watermark
):

    connection, cursor = mock_snowflake

    cursor.fetchone.return_value = (
        watermark,
    )

    loader.get_watermark(connection)

    query, params = cursor.execute.call_args.args

    assert "FINFLOW.RAW.PIPELINE_STATE" in query

    assert params == (
        loader.PIPELINE_NAME,
    )


# ============================================================
# SOURCE CUTOFF
# ============================================================

def test_source_cutoff(cutoff):

    engine = MagicMock()

    connection = (
        engine.connect.return_value
        .__enter__.return_value
    )

    connection.execute.return_value.scalar_one.return_value = (
        cutoff
    )

    result = loader.get_source_cutoff(engine)

    assert result == cutoff

    query = connection.execute.call_args.args[0]

    assert str(query) == (
        "SELECT clock_timestamp()"
    )


# ============================================================
# INCREMENTAL EXTRACTION
# ============================================================

def test_extract_transactions(
    mocker,
    source_transactions,
    watermark,
    cutoff
):

    engine = MagicMock()

    mocker.patch.object(
        loader.pd,
        "read_sql",
        return_value=source_transactions.copy()
    )

    result = loader.extract_transactions(
        engine,
        watermark,
        cutoff
    )

    assert len(result) == 2

    assert result.columns.tolist() == (
        loader.COLUMNS
    )

    assert result["INGESTED_AT"].notna().all()

    assert result["INGESTED_AT"].dt.tz is not None

    assert result.iloc[0]["AMOUNT"] == (
        Decimal("100.50")
    )


def test_extraction_lookback_window(
    mocker,
    source_transactions,
    watermark,
    cutoff
):

    engine = MagicMock()

    read_sql = mocker.patch.object(
        loader.pd,
        "read_sql",
        return_value=source_transactions.copy()
    )

    loader.extract_transactions(
        engine,
        watermark,
        cutoff
    )

    assert read_sql.call_args.kwargs[
        "params"
    ] == {
        "lower_bound": (
            watermark - timedelta(minutes=5)
        ),
        "cutoff": cutoff
    }

    assert (
        read_sql.call_args.kwargs["coerce_float"]
        is False
    )


def test_extraction_sql_boundaries(
    mocker,
    source_transactions,
    watermark,
    cutoff
):

    read_sql = mocker.patch.object(
        loader.pd,
        "read_sql",
        return_value=source_transactions.copy()
    )

    loader.extract_transactions(
        MagicMock(),
        watermark,
        cutoff
    )

    query = " ".join(
        str(read_sql.call_args.args[0]).split()
    )

    assert (
        "updated_at >= :lower_bound"
    ) in query

    assert (
        "updated_at <= :cutoff"
    ) in query

    assert (
        "ORDER BY updated_at, source_row_id"
    ) in query


def test_extract_empty_transactions(
    mocker,
    source_transactions,
    watermark,
    cutoff
):

    mocker.patch.object(
        loader.pd,
        "read_sql",
        return_value=source_transactions.iloc[:0].copy()
    )

    result = loader.extract_transactions(
        MagicMock(),
        watermark,
        cutoff
    )

    assert result.empty

    assert result.columns.tolist() == (
        loader.COLUMNS
    )


# ============================================================
# TEMPORARY TABLE
# ============================================================

def test_load_temporary_table(
    mocker,
    mock_snowflake,
    transactions
):

    connection, cursor = mock_snowflake

    writer = mocker.patch.object(
        loader,
        "write_pandas",
        return_value=(
            True, 1, len(transactions), []
        )
    )

    loader.load_temporary_table(
        connection,
        transactions
    )

    statements = executed_statements(cursor)

    assert len(statements) == 1

    assert (
        "CREATE OR REPLACE TEMPORARY TABLE "
        "FINFLOW.RAW.TMP_INCREMENTAL_TRANSACTIONS "
        "LIKE FINFLOW.RAW.TRANSACTIONS"
    ) == statements[0]

    writer.assert_called_once()

    kwargs = writer.call_args.kwargs

    assert kwargs["conn"] is connection

    assert kwargs["df"] is transactions

    assert kwargs["table_name"] == (
        "TMP_INCREMENTAL_TRANSACTIONS"
    )

    assert kwargs["database"] == "FINFLOW"

    assert kwargs["schema"] == "RAW"

    assert kwargs["chunk_size"] == 10000

    assert kwargs["auto_create_table"] is False

    assert kwargs["use_logical_type"] is True


def test_repeated_business_ids_are_allowed(
    mocker,
    mock_snowflake,
    transactions
):

    connection, _ = mock_snowflake

    writer = mocker.patch.object(
        loader,
        "write_pandas",
        return_value=(
            True, 1, len(transactions), []
        )
    )

    assert transactions[
        "TRANSACTION_ID"
    ].duplicated().any()

    assert transactions[
        "SOURCE_ROW_ID"
    ].is_unique

    loader.load_temporary_table(
        connection,
        transactions
    )

    writer.assert_called_once()


def test_null_source_row_id(
    mocker,
    mock_snowflake,
    transactions
):

    connection, cursor = mock_snowflake

    transactions["SOURCE_ROW_ID"] = (
        pd.Series([101, None], dtype="Int64")
    )

    writer = mocker.patch.object(
        loader,
        "write_pandas"
    )

    with pytest.raises(
        ValueError,
        match="Null source row identifiers"
    ):

        loader.load_temporary_table(
            connection,
            transactions
        )

    cursor.execute.assert_not_called()

    writer.assert_not_called()


def test_duplicate_source_row_id(
    mocker,
    mock_snowflake,
    transactions
):

    connection, cursor = mock_snowflake

    transactions["SOURCE_ROW_ID"] = [
        101, 101
    ]

    writer = mocker.patch.object(
        loader,
        "write_pandas"
    )

    with pytest.raises(
        ValueError,
        match="Duplicate source row identifiers"
    ):

        loader.load_temporary_table(
            connection,
            transactions
        )

    cursor.execute.assert_not_called()

    writer.assert_not_called()


@pytest.mark.parametrize(
    "success, rows",
    [
        (False, 2),
        (True, 1)
    ]
)
def test_temporary_table_load_failure(
    mocker,
    mock_snowflake,
    transactions,
    success,
    rows
):

    connection, _ = mock_snowflake

    mocker.patch.object(
        loader,
        "write_pandas",
        return_value=(success, 1, rows, [])
    )

    with pytest.raises(
        RuntimeError,
        match="Temporary table loading failed"
    ):

        loader.load_temporary_table(
            connection,
            transactions
        )


# ============================================================
# MERGE BEHAVIOR
# ============================================================

def test_initial_load_deletes_existing_records(
    mock_snowflake
):

    _, cursor = mock_snowflake

    loader.merge_transactions(
        cursor,
        is_initial_load=True,
        rows_extracted=2
    )

    statements = executed_statements(cursor)

    assert len(statements) == 2

    assert statements[0] == (
        "DELETE FROM FINFLOW.RAW.TRANSACTIONS"
    )

    assert statements[1].startswith(
        "MERGE INTO FINFLOW.RAW.TRANSACTIONS"
    )


def test_incremental_load_does_not_delete_records(
    mock_snowflake
):

    _, cursor = mock_snowflake

    loader.merge_transactions(
        cursor,
        is_initial_load=False,
        rows_extracted=2
    )

    statements = executed_statements(cursor)

    assert len(statements) == 1

    assert statements[0].startswith(
        "MERGE INTO FINFLOW.RAW.TRANSACTIONS"
    )

    assert "DELETE FROM" not in statements[0]


def test_empty_initial_load_is_rejected(
    mock_snowflake
):

    _, cursor = mock_snowflake

    with pytest.raises(
        RuntimeError,
        match="Initial load cannot be empty"
    ):

        loader.merge_transactions(
            cursor,
            is_initial_load=True,
            rows_extracted=0
        )

    cursor.execute.assert_not_called()


def test_empty_incremental_load_skips_merge(
    mock_snowflake
):

    _, cursor = mock_snowflake

    loader.merge_transactions(
        cursor,
        is_initial_load=False,
        rows_extracted=0
    )

    cursor.execute.assert_not_called()


def test_merge_uses_source_row_id(
    mock_snowflake
):

    _, cursor = mock_snowflake

    loader.merge_transactions(
        cursor,
        is_initial_load=False,
        rows_extracted=2
    )

    sql = executed_statements(cursor)[0]

    assert (
        "ON target.SOURCE_ROW_ID = source.SOURCE_ROW_ID"
    ) in sql

    assert (
        "ON target.TRANSACTION_ID = source.TRANSACTION_ID"
    ) not in sql


def test_merge_updates_only_newer_records(
    mock_snowflake
):

    _, cursor = mock_snowflake

    loader.merge_transactions(
        cursor,
        is_initial_load=False,
        rows_extracted=2
    )

    sql = executed_statements(cursor)[0]

    assert "target.UPDATED_AT IS NULL" in sql

    assert (
        "source.UPDATED_AT > target.UPDATED_AT"
    ) in sql

    assert "WHEN NOT MATCHED" in sql


def test_merge_does_not_update_source_row_id(
    mock_snowflake
):

    _, cursor = mock_snowflake

    loader.merge_transactions(
        cursor,
        is_initial_load=False,
        rows_extracted=2
    )

    sql = executed_statements(cursor)[0]

    update_clause = (
        sql.split("THEN UPDATE SET", 1)[1]
        .split("WHEN NOT MATCHED", 1)[0]
    )

    assert "target.SOURCE_ROW_ID" not in (
        update_clause
    )

    for column in loader.COLUMNS:

        if column != "SOURCE_ROW_ID":

            assert (
                f"target.{column} = source.{column}"
            ) in update_clause


# ============================================================
# WATERMARK UPDATE
# ============================================================

@pytest.mark.parametrize("rows", [0, 2, 1000])
def test_update_watermark(
    mock_snowflake,
    cutoff,
    rows
):

    _, cursor = mock_snowflake

    loader.update_watermark(
        cursor,
        cutoff,
        rows
    )

    query, params = cursor.execute.call_args.args

    assert (
        "MERGE INTO FINFLOW.RAW.PIPELINE_STATE"
    ) in query

    assert "LAST_SUCCESS_AT" in query

    assert params == (
        loader.PIPELINE_NAME,
        cutoff,
        rows
    )


# ============================================================
# EXECUTION LOGGING
# ============================================================

def test_log_run_start(
    mock_snowflake,
    watermark
):

    connection, cursor = mock_snowflake

    loader.log_run_start(
        connection,
        "run-001",
        watermark
    )

    query, params = cursor.execute.call_args.args

    assert (
        "INSERT INTO FINFLOW.RAW.PIPELINE_RUNS"
    ) in query

    assert "'RUNNING'" in query

    assert params == (
        "run-001",
        loader.PIPELINE_NAME,
        watermark
    )


def test_log_run_failure(mock_snowflake):

    connection, cursor = mock_snowflake

    loader.log_run_failure(
        connection,
        "run-001",
        10,
        "Simulated error"
    )

    query, params = cursor.execute.call_args.args

    assert "STATUS = 'FAILED'" in query

    assert params == (
        10,
        "Simulated error",
        "run-001"
    )


def test_failure_message_is_truncated(
    mock_snowflake
):

    connection, cursor = mock_snowflake

    loader.log_run_failure(
        connection,
        "run-001",
        0,
        "X" * 3000
    )

    params = cursor.execute.call_args.args[1]

    assert len(params[1]) == 2000

    assert params[1] == "X" * 2000


# ============================================================
# PIPELINE ORCHESTRATION
# ============================================================

def test_successful_incremental_pipeline(pipeline):

    loader.main()

    cursor = pipeline["cursor"]

    connection = pipeline["connection"]

    engine = pipeline["engine"]

    statements = executed_statements(cursor)

    connection.autocommit.assert_called_once_with(
        True
    )

    pipeline["setup"].assert_called_once_with(
        connection
    )

    pipeline["extract"].assert_called_once_with(
        engine,
        pipeline["watermark"],
        pipeline["cutoff"]
    )

    pipeline["load"].assert_called_once()

    assert len(statements) == 6

    assert "'RUNNING'" in statements[0]

    assert statements[1] == "BEGIN"

    assert statements[2].startswith(
        "MERGE INTO FINFLOW.RAW.TRANSACTIONS"
    )

    assert statements[3].startswith(
        "MERGE INTO FINFLOW.RAW.PIPELINE_STATE"
    )

    assert "STATUS = 'SUCCESS'" in statements[4]

    assert statements[5] == "COMMIT"

    assert "ROLLBACK" not in statements

    engine.dispose.assert_called_once()


def test_successful_run_logging_parameters(
    pipeline
):

    loader.main()

    cursor = pipeline["cursor"]

    success_calls = [
        item
        for item in cursor.execute.call_args_list
        if "STATUS = 'SUCCESS'" in item.args[0]
    ]

    assert len(success_calls) == 1

    assert success_calls[0].args[1] == (
        len(pipeline["transactions"]),
        pipeline["cutoff"],
        "test-run-001"
    )


def test_initial_pipeline_load(pipeline):

    pipeline["get_watermark"].return_value = (
        loader.INITIAL_WATERMARK,
        True
    )

    loader.main()

    statements = executed_statements(
        pipeline["cursor"]
    )

    delete_index = statements.index(
        "DELETE FROM FINFLOW.RAW.TRANSACTIONS"
    )

    merge_index = next(
        i
        for i, sql in enumerate(statements)
        if sql.startswith(
            "MERGE INTO FINFLOW.RAW.TRANSACTIONS"
        )
    )

    assert delete_index < merge_index

    assert statements[-1] == "COMMIT"


def test_pipeline_without_new_records(pipeline):

    pipeline["extract"].return_value = (
        pipeline["transactions"].iloc[:0].copy()
    )

    loader.main()

    pipeline["load"].assert_not_called()

    statements = executed_statements(
        pipeline["cursor"]
    )

    assert not any(
        sql.startswith(
            "MERGE INTO FINFLOW.RAW.TRANSACTIONS"
        )
        for sql in statements
    )

    assert any(
        sql.startswith(
            "MERGE INTO FINFLOW.RAW.PIPELINE_STATE"
        )
        for sql in statements
    )

    assert statements[-1] == "COMMIT"


def test_empty_initial_pipeline_rolls_back(
    pipeline
):

    pipeline["get_watermark"].return_value = (
        loader.INITIAL_WATERMARK,
        True
    )

    pipeline["extract"].return_value = (
        pipeline["transactions"].iloc[:0].copy()
    )

    with pytest.raises(
        RuntimeError,
        match="Initial load cannot be empty"
    ):

        loader.main()

    statements = executed_statements(
        pipeline["cursor"]
    )

    assert "ROLLBACK" in statements

    assert "COMMIT" not in statements

    assert not any(
        "DELETE FROM" in sql
        for sql in statements
    )

    assert not any(
        sql.startswith(
            "MERGE INTO FINFLOW.RAW.PIPELINE_STATE"
        )
        for sql in statements
    )

    assert "STATUS = 'FAILED'" in statements[-1]

    pipeline["engine"].dispose.assert_called_once()


# ============================================================
# PIPELINE FAILURE SCENARIOS
# ============================================================

def test_source_clock_behind_watermark(pipeline):

    pipeline["get_cutoff"].return_value = (
        pipeline["watermark"] - timedelta(seconds=1)
    )

    with pytest.raises(
        RuntimeError,
        match="Source clock is behind watermark"
    ):

        loader.main()

    pipeline["extract"].assert_not_called()

    pipeline["load"].assert_not_called()

    statements = executed_statements(
        pipeline["cursor"]
    )

    assert "BEGIN" not in statements

    assert "COMMIT" not in statements

    assert "STATUS = 'FAILED'" in statements[-1]

    pipeline["engine"].dispose.assert_called_once()


def test_extraction_failure(pipeline):

    pipeline["extract"].side_effect = (
        RuntimeError("Extraction failed")
    )

    with pytest.raises(
        RuntimeError,
        match="Extraction failed"
    ):

        loader.main()

    pipeline["load"].assert_not_called()

    statements = executed_statements(
        pipeline["cursor"]
    )

    assert "BEGIN" not in statements

    assert "COMMIT" not in statements

    assert "STATUS = 'FAILED'" in statements[-1]

    pipeline["engine"].dispose.assert_called_once()


def test_temporary_load_failure(pipeline):

    pipeline["load"].side_effect = (
        RuntimeError("Temporary load failed")
    )

    with pytest.raises(
        RuntimeError,
        match="Temporary load failed"
    ):

        loader.main()

    statements = executed_statements(
        pipeline["cursor"]
    )

    assert "BEGIN" not in statements

    assert "COMMIT" not in statements

    assert "STATUS = 'FAILED'" in statements[-1]

    pipeline["engine"].dispose.assert_called_once()


def test_merge_failure_does_not_advance_watermark(
    mocker,
    pipeline
):

    mocker.patch.object(
        loader,
        "merge_transactions",
        side_effect=RuntimeError(
            "Simulated MERGE failure"
        )
    )

    update = mocker.patch.object(
        loader,
        "update_watermark"
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated MERGE failure"
    ):

        loader.main()

    update.assert_not_called()

    statements = executed_statements(
        pipeline["cursor"]
    )

    assert "BEGIN" in statements

    assert "ROLLBACK" in statements

    assert "COMMIT" not in statements

    assert "STATUS = 'FAILED'" in statements[-1]

    pipeline["engine"].dispose.assert_called_once()


def test_watermark_update_failure_rolls_back(
    mocker,
    pipeline
):

    mocker.patch.object(
        loader,
        "update_watermark",
        side_effect=RuntimeError(
            "Watermark update failed"
        )
    )

    with pytest.raises(
        RuntimeError,
        match="Watermark update failed"
    ):

        loader.main()

    statements = executed_statements(
        pipeline["cursor"]
    )

    assert any(
        sql.startswith(
            "MERGE INTO FINFLOW.RAW.TRANSACTIONS"
        )
        for sql in statements
    )

    assert "ROLLBACK" in statements

    assert "COMMIT" not in statements

    assert "STATUS = 'FAILED'" in statements[-1]

    pipeline["engine"].dispose.assert_called_once()


def test_success_logging_failure_rolls_back(
    pipeline
):

    cursor = pipeline["cursor"]

    def execute(query, *args, **kwargs):

        if "STATUS = 'SUCCESS'" in query:

            raise RuntimeError(
                "Success logging failed"
            )

    cursor.execute.side_effect = execute

    with pytest.raises(
        RuntimeError,
        match="Success logging failed"
    ):

        loader.main()

    statements = executed_statements(cursor)

    assert any(
        sql.startswith(
            "MERGE INTO FINFLOW.RAW.PIPELINE_STATE"
        )
        for sql in statements
    )

    assert "ROLLBACK" in statements

    assert "COMMIT" not in statements

    assert "STATUS = 'FAILED'" in statements[-1]

    pipeline["engine"].dispose.assert_called_once()


def test_failure_log_contains_extracted_rows(
    mocker,
    pipeline
):

    mocker.patch.object(
        loader,
        "merge_transactions",
        side_effect=RuntimeError(
            "Simulated failure"
        )
    )

    with pytest.raises(RuntimeError):

        loader.main()

    cursor = pipeline["cursor"]

    failure_call = cursor.execute.call_args

    assert failure_call.args[1] == (
        len(pipeline["transactions"]),
        "Simulated failure",
        "test-run-001"
    )


def test_connection_failure_disposes_engine(
    mocker
):

    engine = MagicMock()

    mocker.patch.object(
        loader,
        "get_postgres_engine",
        return_value=engine
    )

    mocker.patch.object(
        loader,
        "get_snowflake_connection",
        side_effect=RuntimeError(
            "Connection failed"
        )
    )

    with pytest.raises(
        RuntimeError,
        match="Connection failed"
    ):

        loader.main()

    engine.dispose.assert_called_once()
