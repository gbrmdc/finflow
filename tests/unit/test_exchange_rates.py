
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

import pandas as pd
import pytest
import requests

from ingestion import load_exchange_rates as fx


pytestmark = pytest.mark.unit


# ============================================================
# FIXTURES
# ============================================================

@pytest.fixture
def api_payload():

    return [
        {
            "date": "2026-01-02",
            "base": "eur",
            "quote": "usd",
            "rate": Decimal("1.1750")
        },
        {
            "date": "2026-01-02",
            "base": "eur",
            "quote": "gbp",
            "rate": Decimal("0.8650")
        }
    ]


@pytest.fixture
def valid_rates():

    return pd.DataFrame({
        "RATE_DATE": [
            date(2026, 1, 2),
            date(2026, 1, 2)
        ],
        "BASE_CURRENCY": ["EUR", "EUR"],
        "QUOTE_CURRENCY": ["USD", "GBP"],
        "EXCHANGE_RATE": [
            Decimal("1.1750"),
            Decimal("0.8650")
        ],
        "PROVIDER": ["ECB", "ECB"],
        "INGESTED_AT": [
            pd.Timestamp("2026-01-03", tz="UTC"),
            pd.Timestamp("2026-01-03", tz="UTC")
        ]
    })


@pytest.fixture
def mock_http_session(mocker, api_payload):

    response = MagicMock()

    response.json.return_value = api_payload

    session = MagicMock()

    session.get.return_value = response

    context = MagicMock()

    context.__enter__.return_value = session

    mocker.patch(
        "ingestion.load_exchange_rates.create_http_session",
        return_value=context
    )

    return session, response


# ============================================================
# TRANSACTION DATE RANGE
# ============================================================

def test_transaction_date_range(mock_snowflake):

    connection, cursor = mock_snowflake

    start = date(2026, 1, 1)

    end = date(2026, 7, 1)

    cursor.fetchone.return_value = (
        start,
        end
    )

    result = fx.get_transaction_date_range(
        connection
    )

    assert result == (
        start - timedelta(days=14),
        end
    )


@pytest.mark.parametrize(
    "start, end",
    [
        (None, None),
        (None, date(2026, 7, 1)),
        (date(2026, 1, 1), None)
    ]
)
def test_empty_transaction_date_range(
    mock_snowflake,
    start,
    end
):

    connection, cursor = mock_snowflake

    cursor.fetchone.return_value = (
        start,
        end
    )

    with pytest.raises(
        ValueError,
        match="No transactions found"
    ):

        fx.get_transaction_date_range(connection)


# ============================================================
# HTTP SESSION AND RETRIES
# ============================================================

def test_http_retry_configuration():

    with fx.create_http_session() as session:

        adapter = session.get_adapter(
            fx.API_URL
        )

        retry = adapter.max_retries

        assert retry.total == 3

        assert retry.backoff_factor == 2

        assert set(retry.status_forcelist) == {
            429,
            500,
            502,
            503,
            504
        }

        assert set(retry.allowed_methods) == {
            "GET"
        }

        assert retry.respect_retry_after_header


# ============================================================
# API EXTRACTION
# ============================================================

def test_extract_exchange_rates(mock_http_session):

    start = date(2026, 1, 1)

    end = date(2026, 1, 3)

    result = fx.extract_exchange_rates(
        start,
        end
    )

    assert len(result) == 2

    assert result.columns.tolist() == [
        "RATE_DATE",
        "BASE_CURRENCY",
        "QUOTE_CURRENCY",
        "EXCHANGE_RATE",
        "PROVIDER",
        "INGESTED_AT"
    ]

    assert set(
        result["BASE_CURRENCY"]
    ) == {"EUR"}

    assert set(
        result["QUOTE_CURRENCY"]
    ) == {"USD", "GBP"}

    assert set(
        result["PROVIDER"]
    ) == {"ECB"}

    assert result.iloc[0]["RATE_DATE"] == (
        date(2026, 1, 2)
    )

    assert result.iloc[0]["EXCHANGE_RATE"] == (
        Decimal("1.1750")
    )

    assert result["INGESTED_AT"].notna().all()

    assert result["INGESTED_AT"].dt.tz is not None


def test_api_request_parameters(mock_http_session):

    session, response = mock_http_session

    fx.extract_exchange_rates(
        date(2026, 1, 1),
        date(2026, 1, 3)
    )

    session.get.assert_called_once_with(
        fx.API_URL,
        params={
            "base": "EUR",
            "quotes": "USD,GBP",
            "from": "2026-01-01",
            "to": "2026-01-03",
            "providers": "ECB"
        },
        timeout=(10, 30)
    )

    response.raise_for_status.assert_called_once()

    response.json.assert_called_once_with(
        parse_float=Decimal
    )


@pytest.mark.parametrize(
    "payload",
    [
        [],
        {},
        None,
        "invalid response"
    ]
)
def test_invalid_api_response(
    mock_http_session,
    payload
):

    _, response = mock_http_session

    response.json.return_value = payload

    with pytest.raises(
        ValueError,
        match="Unexpected or empty API response"
    ):

        fx.extract_exchange_rates(
            date(2026, 1, 1),
            date(2026, 1, 3)
        )


def test_invalid_api_schema(mock_http_session):

    _, response = mock_http_session

    response.json.return_value = [
        {
            "date": "2026-01-02",
            "base": "EUR"
        }
    ]

    with pytest.raises(
        ValueError,
        match="Unexpected API response schema"
    ):

        fx.extract_exchange_rates(
            date(2026, 1, 1),
            date(2026, 1, 3)
        )


def test_api_http_error(mock_http_session):

    _, response = mock_http_session

    response.raise_for_status.side_effect = (
        requests.HTTPError("HTTP 500")
    )

    with pytest.raises(requests.HTTPError):

        fx.extract_exchange_rates(
            date(2026, 1, 1),
            date(2026, 1, 3)
        )


def test_api_timeout(mock_http_session):

    session, _ = mock_http_session

    session.get.side_effect = (
        requests.Timeout("Request timed out")
    )

    with pytest.raises(requests.Timeout):

        fx.extract_exchange_rates(
            date(2026, 1, 1),
            date(2026, 1, 3)
        )


# ============================================================
# DATA QUALITY VALIDATION
# ============================================================

def test_valid_exchange_rates(valid_rates):

    fx.validate_exchange_rates(valid_rates)


def test_null_exchange_rates(valid_rates):

    valid_rates.loc[
        0, "EXCHANGE_RATE"
    ] = None

    with pytest.raises(
        ValueError,
        match="null values"
    ):

        fx.validate_exchange_rates(valid_rates)


def test_duplicate_exchange_rates(valid_rates):

    duplicated = pd.concat(
        [
            valid_rates,
            valid_rates.iloc[[0]]
        ],
        ignore_index=True
    )

    with pytest.raises(
        ValueError,
        match="Duplicate exchange rates"
    ):

        fx.validate_exchange_rates(duplicated)


@pytest.mark.parametrize(
    "rate",
    [
        Decimal("0"),
        Decimal("-1.25")
    ]
)
def test_non_positive_exchange_rate(
    valid_rates,
    rate
):

    valid_rates.loc[
        0, "EXCHANGE_RATE"
    ] = rate

    with pytest.raises(
        ValueError,
        match="Invalid exchange rate"
    ):

        fx.validate_exchange_rates(valid_rates)


def test_unexpected_base_currency(valid_rates):

    valid_rates["BASE_CURRENCY"] = "USD"

    with pytest.raises(
        ValueError,
        match="Unexpected base currency"
    ):

        fx.validate_exchange_rates(valid_rates)


def test_missing_quote_currency(valid_rates):

    incomplete = valid_rates[
        valid_rates["QUOTE_CURRENCY"] == "USD"
    ]

    with pytest.raises(
        ValueError,
        match="Missing or unexpected quote currencies"
    ):

        fx.validate_exchange_rates(incomplete)


def test_unexpected_quote_currency(valid_rates):

    valid_rates.loc[
        1, "QUOTE_CURRENCY"
    ] = "JPY"

    with pytest.raises(
        ValueError,
        match="Missing or unexpected quote currencies"
    ):

        fx.validate_exchange_rates(valid_rates)


# ============================================================
# SNOWFLAKE LOAD
# ============================================================

def test_exchange_rate_merge_success(
    mocker,
    mock_snowflake,
    valid_rates
):

    connection, cursor = mock_snowflake

    writer = mocker.patch(
        "ingestion.load_exchange_rates.write_pandas",
        return_value=(
            True,
            1,
            len(valid_rates),
            []
        )
    )

    fx.load_exchange_rates(
        connection,
        valid_rates
    )

    writer.assert_called_once()

    assert writer.call_args.kwargs[
        "table_name"
    ] == "TMP_EXCHANGE_RATES"

    assert writer.call_args.kwargs[
        "conn"
    ] is connection

    assert writer.call_args.kwargs[
        "df"
    ] is valid_rates

    statements = [
        " ".join(
            item.args[0].split()
        )
        for item in cursor.execute.call_args_list
    ]

    assert statements[0].startswith(
        "CREATE OR REPLACE TEMPORARY TABLE"
    )

    assert statements[1] == "BEGIN"

    assert statements[2].startswith(
        "MERGE INTO FINFLOW.RAW.EXCHANGE_RATES"
    )

    assert statements[3] == "COMMIT"


@pytest.mark.parametrize(
    "success, rows",
    [
        (False, 2),
        (True, 1)
    ]
)
def test_exchange_rate_load_validation(
    mocker,
    mock_snowflake,
    valid_rates,
    success,
    rows
):

    connection, cursor = mock_snowflake

    mocker.patch(
        "ingestion.load_exchange_rates.write_pandas",
        return_value=(
            success,
            1,
            rows,
            []
        )
    )

    with pytest.raises(
        RuntimeError,
        match="Exchange rate loading failed"
    ):

        fx.load_exchange_rates(
            connection,
            valid_rates
        )

    cursor.execute.assert_called_once()


def test_exchange_rate_merge_rollback(
    mocker,
    mock_snowflake,
    valid_rates
):

    connection, cursor = mock_snowflake

    mocker.patch(
        "ingestion.load_exchange_rates.write_pandas",
        return_value=(
            True,
            1,
            len(valid_rates),
            []
        )
    )

    cursor.execute.side_effect = [
        None,  # CREATE TEMPORARY TABLE
        None,  # BEGIN
        RuntimeError("Simulated MERGE failure"),
        None   # ROLLBACK
    ]

    with pytest.raises(
        RuntimeError,
        match="Simulated MERGE failure"
    ):

        fx.load_exchange_rates(
            connection,
            valid_rates
        )

    cursor.execute.assert_called_with(
        "ROLLBACK"
    )

    statements = [
        item.args[0].strip()
        for item in cursor.execute.call_args_list
    ]

    assert "COMMIT" not in statements
