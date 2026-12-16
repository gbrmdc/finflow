from unittest.mock import MagicMock

import pytest


@pytest.fixture
def mock_snowflake():

    connection = MagicMock(
        name="snowflake_connection"
    )

    cursor = MagicMock(
        name="snowflake_cursor"
    )

    connection.cursor.return_value.__enter__.return_value = (
        cursor
    )

    cursor.description = [
        ("TRANSACTION_ID",),
        ("AMOUNT",),
    ]

    cursor.fetchall.return_value = [
        ("TX001", 100.0),
        ("TX002", 250.0),
    ]

    return connection, cursor