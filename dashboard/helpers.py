
import pandas as pd


def format_eur(value):
    """Format a numeric value as EUR."""

    if pd.isna(value):
        return "N/A"

    return f"€{value:,.2f}"


def format_number(value):
    """Format a numeric value as an integer."""

    if pd.isna(value):
        return "N/A"

    return f"{value:,.0f}"


def format_duration(value):
    """Format execution duration in seconds or minutes."""

    if pd.isna(value):
        return "N/A"

    if value >= 60:
        return f"{value / 60:.1f} min"

    return f"{value:.1f}s"


def format_date(value):
    """Format a date for dashboard presentation."""

    if pd.isna(value):
        return "N/A"

    return pd.to_datetime(value).strftime("%d %b %Y")


def calculate_rate(numerator, denominator):
    """Calculate a percentage, handling undefined rates."""

    if (
        pd.isna(numerator)
        or pd.isna(denominator)
        or denominator == 0
    ):
        return None

    return numerator / denominator * 100


def convert_numeric(dataframe, columns):
    """Convert selected DataFrame columns to numeric types."""

    for column in columns:

        dataframe[column] = pd.to_numeric(
            dataframe[column],
            errors="raise"
        )

    return dataframe


def classify_freshness(hours, threshold):
    """Classify pipeline freshness based on elapsed hours."""

    if pd.isna(hours):
        return "Unknown"

    if hours < 0:
        return "Invalid timestamp"

    if hours <= threshold:
        return "Fresh"

    if hours <= threshold * 2:
        return "Delayed"

    return "Stale"
