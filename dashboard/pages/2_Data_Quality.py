
import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.data import run_query
from dashboard.helpers import (
    calculate_rate,
    convert_numeric,
    format_eur,
    format_number,
)
from dashboard.queries import (
    DATA_QUALITY_OVERVIEW,
    DATE_RANGE,
    FX_QUALITY_BY_CURRENCY,
    RECONCILIATION_STATUS,
    TRANSACTION_EXCEPTIONS,
)

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="FinFlow | Data Quality",
    page_icon="🔍",
    layout="wide"
)

st.sidebar.title("FinFlow")

st.sidebar.caption(
    "Financial Transactions Data Platform"
)

if st.sidebar.button("Refresh data"):
    st.cache_data.clear()
    st.rerun()

st.title("Data Quality & Reconciliation")

st.caption(
    "Monitor financial data integrity, "
    "reconciliation and exchange rate coverage."
)

# ============================================================
# DATE FILTER
# ============================================================

try:

    date_range = run_query(DATE_RANGE)

except Exception:

    st.error("Unable to retrieve the available date range.")
    st.stop()


if (
    date_range.empty
    or pd.isna(date_range.iloc[0]["min_date"])
):

    st.warning("No financial data available.")
    st.stop()


min_date = pd.to_datetime(
    date_range.iloc[0]["min_date"]
).date()

max_date = pd.to_datetime(
    date_range.iloc[0]["max_date"]
).date()


st.sidebar.subheader("Filters")

selected_dates = st.sidebar.date_input(
    "Transaction date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)


if len(selected_dates) != 2:

    st.info("Please select a start and end date.")
    st.stop()


start_date, end_date = selected_dates

params = (
    start_date.isoformat(),
    end_date.isoformat()
)


st.caption(
    f"Reporting period: "
    f"{start_date:%d %b %Y} — {end_date:%d %b %Y}"
)


# ============================================================
# LOAD DATA
# ============================================================

try:

    with st.spinner("Loading data quality metrics..."):

        daily = run_query(
            DATA_QUALITY_OVERVIEW,
            params
        )

        reconciliation = run_query(
            RECONCILIATION_STATUS,
            params
        )

        fx_quality = run_query(
            FX_QUALITY_BY_CURRENCY,
            params
        )

        exceptions = run_query(
            TRANSACTION_EXCEPTIONS,
            params
        )

except Exception:

    st.error("Unable to retrieve data quality metrics.")
    st.stop()


if daily.empty:

    st.warning(
        "No data available for the selected period."
    )

    st.stop()


daily["transaction_date"] = pd.to_datetime(
    daily["transaction_date"]
)

daily = daily.sort_values("transaction_date")


daily = convert_numeric(
    daily,
    [
        "total_transactions",
        "approved_transactions",
        "reconciled_transactions",
        "unreconciled_transactions",
        "absolute_settlement_difference_eur",
        "missing_fx_rate_transactions",
        "forward_filled_fx_transactions",
        "reconciliation_rate_pct",
        "amount_mismatches",
        "missing_settlements"
    ]
)


reconciliation = convert_numeric(
    reconciliation,
    ["total_transactions"]
)


fx_quality = convert_numeric(
    fx_quality,
    [
        "total_transactions",
        "missing_fx_rates",
        "forward_filled_fx_rates",
        "direct_fx_rates",
        "avg_rate_age_days",
        "max_rate_age_days"
    ]
)


# ============================================================
# KEY PERFORMANCE INDICATORS
# ============================================================

total_transactions = daily[
    "total_transactions"
].sum()

approved_transactions = daily[
    "approved_transactions"
].sum()

reconciled_transactions = daily[
    "reconciled_transactions"
].sum()

unreconciled_transactions = daily[
    "unreconciled_transactions"
].sum()

missing_settlements = daily[
    "missing_settlements"
].sum()

amount_mismatches = daily[
    "amount_mismatches"
].sum()

settlement_difference = daily[
    "absolute_settlement_difference_eur"
].sum(min_count=1)

missing_fx = daily[
    "missing_fx_rate_transactions"
].sum()

forward_filled_fx = daily[
    "forward_filled_fx_transactions"
].sum()


reconciliation_rate = calculate_rate(
    reconciled_transactions,
    approved_transactions
)


# ============================================================
# DATA QUALITY WARNINGS
# ============================================================

if missing_fx > 0:

    st.warning(
        f"{format_number(missing_fx)} transactions "
        "have missing exchange rates. "
        "EUR amounts may be incomplete."
    )


if unreconciled_transactions > 0:

    st.warning(
        f"{format_number(unreconciled_transactions)} "
        "transactions require reconciliation review."
    )


if (
    missing_fx == 0
    and unreconciled_transactions == 0
):

    st.success(
        "No reconciliation or missing FX rate "
        "issues detected in the selected period."
    )


# ============================================================
# KPI DISPLAY
# ============================================================

st.subheader("Reconciliation Overview")

col1, col2, col3, col4 = st.columns(4)


col1.metric(
    "Reconciliation Rate",
    f"{reconciliation_rate:.2f}%"
    if reconciliation_rate is not None
    else "N/A",
    help=(
        "Reconciled transactions divided "
        "by approved transactions."
    )
)

col2.metric(
    "Reconciled Transactions",
    format_number(reconciled_transactions)
)

col3.metric(
    "Unreconciled Transactions",
    format_number(unreconciled_transactions)
)

col4.metric(
    "Absolute Settlement Difference",
    format_eur(settlement_difference)
)


col5, col6, col7, col8 = st.columns(4)


col5.metric(
    "Missing Settlements",
    format_number(missing_settlements)
)

col6.metric(
    "Amount Mismatches",
    format_number(amount_mismatches)
)

col7.metric(
    "Missing FX Rates",
    format_number(missing_fx)
)

col8.metric(
    "Forward-Filled FX Rates",
    format_number(forward_filled_fx)
)


st.divider()


# ============================================================
# DAILY RECONCILIATION RATE
# ============================================================

st.subheader("Daily Reconciliation Rate")

fig_rate = px.line(
    daily,
    x="transaction_date",
    y="reconciliation_rate_pct",
    labels={
        "transaction_date": "Date",
        "reconciliation_rate_pct": "Reconciliation Rate"
    }
)

fig_rate.update_traces(
    line=dict(width=3)
)

fig_rate.update_layout(
    yaxis_ticksuffix="%",
    yaxis_range=[0, 100],
    hovermode="x unified",
    height=350
)

st.plotly_chart(
    fig_rate,
    width="stretch"
)


# ============================================================
# RECONCILIATION STATUS
# ============================================================

col1, col2 = st.columns(2)


with col1:

    st.subheader("Reconciliation Status")

    fig_status = px.bar(
        reconciliation.sort_values(
            "total_transactions"
        ),
        x="total_transactions",
        y="reconciliation_status",
        orientation="h",
        labels={
            "total_transactions": "Transactions",
            "reconciliation_status": "Status"
        }
    )

    fig_status.update_layout(
        height=350
    )

    st.plotly_chart(
        fig_status,
        width="stretch"
    )


with col2:

    st.subheader("Daily Reconciliation Issues")

    fig_issues = px.bar(
        daily,
        x="transaction_date",
        y=[
            "missing_settlements",
            "amount_mismatches"
        ],
        barmode="stack",
        labels={
            "transaction_date": "Date",
            "value": "Transactions",
            "variable": "Issue"
        }
    )

    fig_issues.for_each_trace(
        lambda trace: trace.update(
            name={
                "missing_settlements": "Missing Settlements",
                "amount_mismatches": "Amount Mismatches"
            }.get(trace.name, trace.name)
        )
    )

    fig_issues.update_layout(
        height=350,
        legend=dict(
            orientation="h",
            y=1.15
        )
    )

    st.plotly_chart(
        fig_issues,
        width="stretch"
    )


st.divider()


# ============================================================
# FINANCIAL IMPACT
# ============================================================

st.subheader("Daily Absolute Settlement Difference")

fig_difference = px.bar(
    daily,
    x="transaction_date",
    y="absolute_settlement_difference_eur",
    labels={
        "transaction_date": "Date",
        "absolute_settlement_difference_eur":
            "Settlement Difference (EUR)"
    }
)

fig_difference.update_traces(
    marker_color="#ef4444"
)

fig_difference.update_layout(
    yaxis_tickprefix="€",
    height=350
)

st.plotly_chart(
    fig_difference,
    width="stretch"
)

st.caption(
    "Absolute settlement differences represent "
    "reconciliation discrepancies, not necessarily "
    "realized financial losses."
)


st.divider()


# ============================================================
# FX DATA QUALITY
# ============================================================

st.subheader("Exchange Rate Quality")

direct_fx = fx_quality[
    "direct_fx_rates"
].sum()

forward_fx_count = fx_quality[
    "forward_filled_fx_rates"
].sum()

missing_fx_count = fx_quality[
    "missing_fx_rates"
].sum()

fx_total = fx_quality[
    "total_transactions"
].sum()


fx_coverage = calculate_rate(
    direct_fx + forward_fx_count,
    fx_total
)


st.metric(
    "FX Rate Coverage",
    f"{fx_coverage:.2f}%"
    if fx_coverage is not None else "N/A"
)


col1, col2 = st.columns(2)


with col1:

    fx_summary = pd.DataFrame({
        "rate_type": [
            "Direct Rate",
            "Forward-Filled",
            "Missing Rate"
        ],
        "transactions": [
            direct_fx,
            forward_fx_count,
            missing_fx_count
        ]
    })

    fig_fx = px.pie(
        fx_summary,
        names="rate_type",
        values="transactions",
        hole=0.55,
        color="rate_type",
        color_discrete_map={
            "Direct Rate": "#22c55e",
            "Forward-Filled": "#f59e0b",
            "Missing Rate": "#ef4444"
        }
    )

    fig_fx.update_layout(
        height=350,
        legend=dict(
            orientation="h",
            y=-0.1
        )
    )

    st.plotly_chart(
        fig_fx,
        width="stretch"
    )


with col2:

    fig_fx_currency = px.bar(
        fx_quality,
        x="currency",
        y=[
            "direct_fx_rates",
            "forward_filled_fx_rates",
            "missing_fx_rates"
        ],
        barmode="stack",
        color_discrete_sequence=[
            "#22c55e",
            "#f59e0b",
            "#ef4444"
        ],
        labels={
            "currency": "Currency",
            "value": "Transactions",
            "variable": "Rate Type"
        }
    )

    fig_fx_currency.for_each_trace(
        lambda trace: trace.update(
            name={
                "direct_fx_rates": "Direct Rate",
                "forward_filled_fx_rates": "Forward-Filled",
                "missing_fx_rates": "Missing Rate"
            }.get(trace.name, trace.name)
        )
    )

    fig_fx_currency.update_layout(
        height=350,
        legend=dict(
            orientation="h",
            y=1.15
        )
    )

    st.plotly_chart(
        fig_fx_currency,
        width="stretch"
    )


st.caption(
    "Forward-filled exchange rates use a previously "
    "available rate. This can occur on weekends "
    "and market holidays and is not necessarily "
    "a data quality failure."
)


with st.expander("Exchange Rate Quality by Currency"):

    st.dataframe(
        fx_quality,
        width="stretch",
        hide_index=True
    )


st.divider()


# ============================================================
# TRANSACTION EXCEPTIONS
# ============================================================

st.subheader("Transaction Exceptions")

st.caption(
    "Approved transactions that are not reconciled, "
    "or transactions with missing exchange rates."
)


if exceptions.empty:

    st.success(
        "No transaction exceptions found "
        "for the selected period."
    )

else:

    exceptions = exceptions.copy()

    exceptions["reconciliation_status"] = (
        exceptions["reconciliation_status"]
        .fillna("Unknown")
    )

    exceptions["currency"] = (
        exceptions["currency"]
        .fillna("Unknown")
    )


    col1, col2 = st.columns(2)


    with col1:

        selected_statuses = st.multiselect(
            "Reconciliation Status",
            options=sorted(
                exceptions[
                    "reconciliation_status"
                ].unique()
            )
        )


    with col2:

        selected_currencies = st.multiselect(
            "Currency",
            options=sorted(
                exceptions["currency"].unique()
            )
        )


    filtered = exceptions.copy()


    if selected_statuses:

        filtered = filtered[
            filtered["reconciliation_status"].isin(
                selected_statuses
            )
        ]


    if selected_currencies:

        filtered = filtered[
            filtered["currency"].isin(
                selected_currencies
            )
        ]


    st.caption(
        f"Showing {len(filtered):,} exceptions "
        f"from {len(exceptions):,} loaded records. "
        "Query limited to 1,000 records, "
        "prioritized by settlement difference."
    )


    st.dataframe(
        filtered,
        width="stretch",
        hide_index=True
    )


    st.download_button(
        label="Download Exceptions CSV",
        data=filtered.to_csv(index=False),
        file_name=(
            f"finflow_exceptions_"
            f"{start_date}_{end_date}.csv"
        ),
        mime="text/csv"
    )


st.divider()


# ============================================================
# DAILY QUALITY DATA
# ============================================================

with st.expander("Daily Data Quality Metrics"):

    st.dataframe(
        daily,
        width="stretch",
        hide_index=True
    )

    st.download_button(
        label="Download Quality Metrics CSV",
        data=daily.to_csv(index=False),
        file_name=(
            f"finflow_data_quality_"
            f"{start_date}_{end_date}.csv"
        ),
        mime="text/csv"
    )


st.caption(
    "Source: Snowflake | "
    "Transformation: dbt | "
    "Orchestration: Apache Airflow"
)
