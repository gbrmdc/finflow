
from unittest.mock import MagicMock

import pandas as pd
import pytest

from ingestion import load_snowflake as loader


pytestmark = pytest.mark.unit


# ============================================================
# EXTRACTION
# ============================================================

def test_extract_table(mocker):

    engine = MagicMock()

    source = pd.DataFrame({
        "transaction_id": ["TX001", "TX002"],
        "amount": [100.0, 250.0]
    })

    read_sql = mocker.patch(
        "ingestion.load_snowflake.pd.read_sql",
        return_value=source.copy()
    )

    result = loader.extract_table(
        engine,
        "transactions"
    )

    assert result.columns.tolist() == [
        "TRANSACTION_ID",
        "AMOUNT",
        "INGESTED_AT"
    ]

    assert len(result) == 2

    assert result["INGESTED_AT"].notna().all()

    assert result["INGESTED_AT"].dt.tz is not None

    assert str(
        read_sql.call_args.args[0]
    ) == "SELECT * FROM public.transactions"

    assert read_sql.call_args.args[1] is engine

    assert (
        read_sql.call_args.kwargs["coerce_float"]
        is False
    )


def test_extract_empty_table(mocker):

    mocker.patch(
        "ingestion.load_snowflake.pd.read_sql",
        return_value=pd.DataFrame(
            columns=["transaction_id", "amount"]
        )
    )

    result = loader.extract_table(
        MagicMock(),
        "transactions"
    )

    assert result.empty

    assert result.columns.tolist() == [
        "TRANSACTION_ID",
        "AMOUNT",
        "INGESTED_AT"
    ]


# ============================================================
# RAW TABLE CREATION
# ============================================================

def test_create_raw_tables(
    mocker,
    mock_snowflake
):

    connection, cursor = mock_snowflake

    mocker.patch(
        "ingestion.load_snowflake.Path.read_text",
        return_value=(
            "CREATE TABLE TEST_A (ID INT);"
            "\n"
            "CREATE TABLE TEST_B (ID INT);"
            "\n"
        )
    )

    loader.create_raw_tables(connection)

    statements = [
        item.args[0].strip()
        for item in cursor.execute.call_args_list
    ]

    assert statements == [
        "CREATE TABLE TEST_A (ID INT)",
        "CREATE TABLE TEST_B (ID INT)"
    ]


# ============================================================
# TEMPORARY TABLE LOADING
# ============================================================

def test_load_temporary_table(
    mocker,
    mock_snowflake
):

    connection, cursor = mock_snowflake

    dataframe = pd.DataFrame({
        "TRANSACTION_ID": ["TX001", "TX002"]
    })

    writer = mocker.patch(
        "ingestion.load_snowflake.write_pandas",
        return_value=(True, 1, 2, [])
    )

    loader.load_temporary_table(
        connection,
        dataframe,
        "transactions"
    )

    sql = " ".join(
        cursor.execute.call_args.args[0].split()
    )

    assert sql == (
        "CREATE OR REPLACE TEMPORARY TABLE "
        "FINFLOW.RAW.TMP_TRANSACTIONS "
        "LIKE FINFLOW.RAW.TRANSACTIONS"
    )

    writer.assert_called_once()

    arguments = writer.call_args.kwargs

    assert arguments["conn"] is connection

    assert arguments["df"] is dataframe

    assert arguments["database"] == "FINFLOW"

    assert arguments["schema"] == "RAW"

    assert arguments["table_name"] == (
        "TMP_TRANSACTIONS"
    )

    assert arguments["chunk_size"] == 10000

    assert arguments["auto_create_table"] is False

    assert arguments["use_logical_type"] is True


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
    success,
    rows
):

    connection, _ = mock_snowflake

    dataframe = pd.DataFrame({
        "TRANSACTION_ID": ["TX001", "TX002"]
    })

    mocker.patch(
        "ingestion.load_snowflake.write_pandas",
        return_value=(
            success,
            1,
            rows,
            []
        )
    )

    with pytest.raises(
        RuntimeError,
        match="Load validation failed for TRANSACTIONS"
    ):

        loader.load_temporary_table(
            connection,
            dataframe,
            "transactions"
        )


# ============================================================
# PUBLISH TABLES
# ============================================================

def test_publish_tables_commits(
    mock_snowflake
):

    connection, cursor = mock_snowflake

    loader.publish_tables(connection)

    statements = [
        " ".join(
            item.args[0].split()
        )
        for item in cursor.execute.call_args_list
    ]

    assert statements[0] == "BEGIN"

    assert statements[-1] == "COMMIT"

    assert len(statements) == (
        2 + 2 * len(loader.TABLES)
    )

    for table in loader.TABLES:

        target = table.upper()

        assert (
            f"DELETE FROM FINFLOW.RAW.{target}"
        ) in statements

        assert (
            f"INSERT INTO FINFLOW.RAW.{target} "
            f"SELECT * FROM FINFLOW.RAW.TMP_{target}"
        ) in statements


def test_publish_tables_rolls_back(
    mock_snowflake
):

    connection, cursor = mock_snowflake

    cursor.execute.side_effect = [
        None,
        RuntimeError("Simulated publish failure"),
        None
    ]

    with pytest.raises(
        RuntimeError,
        match="Simulated publish failure"
    ):

        loader.publish_tables(connection)

    cursor.execute.assert_called_with(
        "ROLLBACK"
    )

    statements = [
        item.args[0].strip()
        for item in cursor.execute.call_args_list
    ]

    assert "COMMIT" not in statements


# ============================================================
# PIPELINE ORCHESTRATION
# ============================================================

def test_full_load_pipeline(mocker):

    engine = MagicMock()

    connection = MagicMock()

    context = MagicMock()

    context.__enter__.return_value = connection

    dataframe = pd.DataFrame({
        "ID": [1, 2]
    })

    mocker.patch(
        "ingestion.load_snowflake.get_postgres_engine",
        return_value=engine
    )

    mocker.patch(
        "ingestion.load_snowflake.get_snowflake_connection",
        return_value=context
    )

    create = mocker.patch(
        "ingestion.load_snowflake.create_raw_tables"
    )

    extract = mocker.patch(
        "ingestion.load_snowflake.extract_table",
        return_value=dataframe
    )

    load = mocker.patch(
        "ingestion.load_snowflake.load_temporary_table"
    )

    publish = mocker.patch(
        "ingestion.load_snowflake.publish_tables"
    )

    loader.main()

    create.assert_called_once_with(connection)

    assert extract.call_count == len(
        loader.TABLES
    )

    assert load.call_count == len(
        loader.TABLES
    )

    publish.assert_called_once_with(connection)

    engine.dispose.assert_called_once()


def test_full_load_failure_disposes_engine(mocker):

    engine = MagicMock()

    mocker.patch(
        "ingestion.load_snowflake.get_postgres_engine",
        return_value=engine
    )

    mocker.patch(
        "ingestion.load_snowflake.get_snowflake_connection",
        side_effect=RuntimeError(
            "Simulated connection failure"
        )
    )

    publish = mocker.patch(
        "ingestion.load_snowflake.publish_tables"
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated connection failure"
    ):

        loader.main()

    engine.dispose.assert_called_once()

    publish.assert_not_called()
