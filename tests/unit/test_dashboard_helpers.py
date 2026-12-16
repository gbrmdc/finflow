
import pandas as pd
import pytest

from dashboard.helpers import (
    format_eur,
    format_number,
    format_duration,
    format_date,
    calculate_rate,
    convert_numeric,
    classify_freshness,
)


pytestmark = pytest.mark.unit


# ============================================================
# CURRENCY FORMATTING
# ============================================================

@pytest.mark.parametrize(
    "value, expected",
    [
        (1234.56, "€1,234.56"),
        (0, "€0.00"),
        (-150.25, "€-150.25"),
        (1000000, "€1,000,000.00"),
        (None, "N/A"),
        (float("nan"), "N/A"),
    ]
)
def test_format_eur(value, expected):

    assert format_eur(value) == expected


# ============================================================
# NUMBER FORMATTING
# ============================================================

@pytest.mark.parametrize(
    "value, expected",
    [
        (10000, "10,000"),
        (0, "0"),
        (1234567, "1,234,567"),
        (-500, "-500"),
        (None, "N/A"),
        (float("nan"), "N/A"),
    ]
)
def test_format_number(value, expected):

    assert format_number(value) == expected


# ============================================================
# DURATION FORMATTING
# ============================================================

@pytest.mark.parametrize(
    "value, expected",
    [
        (0, "0.0s"),
        (10, "10.0s"),
        (12.34, "12.3s"),
        (59, "59.0s"),
        (60, "1.0 min"),
        (90, "1.5 min"),
        (120, "2.0 min"),
        (None, "N/A"),
    ]
)
def test_format_duration(value, expected):

    assert format_duration(value) == expected


# ============================================================
# DATE FORMATTING
# ============================================================

@pytest.mark.parametrize(
    "value, expected",
    [
        ("2026-12-15", "15 Dec 2026"),
        ("2025-01-01", "01 Jan 2025"),
        (
            pd.Timestamp("2026-12-15"),
            "15 Dec 2026"
        ),
        (None, "N/A"),
        (pd.NaT, "N/A"),
    ]
)
def test_format_date(value, expected):

    assert format_date(value) == expected


# ============================================================
# RATE CALCULATION
# ============================================================

@pytest.mark.parametrize(
    "numerator, denominator, expected",
    [
        (90, 100, 90.0),
        (0, 100, 0.0),
        (100, 100, 100.0),
        (1, 3, 100 / 3),
        (250, 1000, 25.0),
    ]
)
def test_calculate_rate(
    numerator,
    denominator,
    expected
):

    result = calculate_rate(
        numerator,
        denominator
    )

    assert result == pytest.approx(expected)


@pytest.mark.parametrize(
    "numerator, denominator",
    [
        (90, 0),
        (0, 0),
        (None, 100),
        (90, None),
        (float("nan"), 100),
        (90, float("nan")),
    ]
)
def test_calculate_rate_undefined(
    numerator,
    denominator
):

    assert calculate_rate(
        numerator,
        denominator
    ) is None


# ============================================================
# DATAFRAME NUMERIC CONVERSION
# ============================================================

def test_convert_numeric_strings():

    dataframe = pd.DataFrame({
        "amount": ["100.50", "200.75"],
        "quantity": ["10", "20"],
        "currency": ["EUR", "USD"],
    })

    result = convert_numeric(
        dataframe,
        ["amount", "quantity"]
    )

    assert pd.api.types.is_numeric_dtype(
        result["amount"]
    )

    assert pd.api.types.is_numeric_dtype(
        result["quantity"]
    )

    assert result["amount"].tolist() == [
        100.50,
        200.75
    ]

    assert result["quantity"].tolist() == [
        10,
        20
    ]

    assert result["currency"].tolist() == [
        "EUR",
        "USD"
    ]


def test_convert_numeric_preserves_nulls():

    dataframe = pd.DataFrame({
        "amount": ["100.50", None]
    })

    result = convert_numeric(
        dataframe,
        ["amount"]
    )

    assert result.iloc[0]["amount"] == 100.50

    assert pd.isna(
        result.iloc[1]["amount"]
    )


def test_convert_numeric_invalid_value():

    dataframe = pd.DataFrame({
        "amount": ["100", "invalid"]
    })

    with pytest.raises(ValueError):

        convert_numeric(
            dataframe,
            ["amount"]
        )


def test_convert_numeric_missing_column():

    dataframe = pd.DataFrame({
        "amount": ["100", "200"]
    })

    with pytest.raises(KeyError):

        convert_numeric(
            dataframe,
            ["missing_column"]
        )


# ============================================================
# PIPELINE FRESHNESS
# ============================================================

@pytest.mark.parametrize(
    "hours, threshold, expected",
    [
        (0, 26, "Fresh"),
        (20, 26, "Fresh"),
        (26, 26, "Fresh"),
        (26.01, 26, "Delayed"),
        (30, 26, "Delayed"),
        (52, 26, "Delayed"),
        (52.01, 26, "Stale"),
        (60, 26, "Stale"),
        (-1, 26, "Invalid timestamp"),
        (None, 26, "Unknown"),
        (float("nan"), 26, "Unknown"),
        (12, 12, "Fresh"),
        (13, 12, "Delayed"),
        (25, 12, "Stale"),
    ]
)
def test_classify_freshness(
    hours,
    threshold,
    expected
):

    assert classify_freshness(
        hours,
        threshold
    ) == expected
