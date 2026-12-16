
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.data import run_query
from dashboard.helpers import (
    calculate_rate,
    convert_numeric,
    format_eur,
    format_number,
)
from dashboard.queries import (
    DATE_RANGE,
    FINANCIAL_OVERVIEW,
    VOLUME_BY_CATEGORY,
    VOLUME_BY_CURRENCY,
    VOLUME_BY_PAYMENT_METHOD,
)

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="FinFlow | Financial Overview",
    page_icon="📊",
    layout="wide"
)

st.sidebar.title("FinFlow")

st.sidebar.caption(
    "Financial Transactions Data Platform"
)

if st.sidebar.button("Refresh data"):
    st.cache_data.clear()
    st.rerun()

st.title("Financial Overview")

st.caption(
    "Monitor transaction volumes, processing fees, "
    "approval rates and chargebacks."
)

# ============================================================
# DATE FILTER
# ============================================================

try:

    date_range = run_query(DATE_RANGE)

except Exception as e:

    st.error("Unable to retrieve the available date range.")
    st.exception(e)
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
    f" | Reporting currency: EUR"
)


# ============================================================
# LOAD DATA
# ============================================================

try:

    with st.spinner("Loading financial data..."):

        daily = run_query(
            FINANCIAL_OVERVIEW,
            params
        )

        categories = run_query(
            VOLUME_BY_CATEGORY,
            params
        )

        currencies = run_query(
            VOLUME_BY_CURRENCY,
            params
        )

        payment_methods = run_query(
            VOLUME_BY_PAYMENT_METHOD,
            params
        )

except Exception:

    st.error("Unable to retrieve financial data.")
    st.stop()


if daily.empty:

    st.warning(
        "No transactions found for the selected period."
    )

    st.stop()


daily["transaction_date"] = pd.to_datetime(
    daily["transaction_date"]
)

daily = daily.sort_values("transaction_date")


numeric_columns = [
    "total_transactions",
    "approved_transactions",
    "declined_transactions",
    "pending_transactions",
    "total_payment_volume_eur",
    "expected_processing_fees_eur",
    "reconciled_processing_fees_eur",
    "chargeback_transactions",
    "total_chargeback_amount_eur",
    "missing_fx_rate_transactions"
]

daily = convert_numeric(
    daily,
    numeric_columns
)


for dataframe in [
    categories,
    currencies,
    payment_methods
]:

    convert_numeric(
        dataframe,
        [
            "total_transactions",
            "payment_volume_eur"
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

declined_transactions = daily[
    "declined_transactions"
].sum()

pending_transactions = daily[
    "pending_transactions"
].sum()

payment_volume = daily[
    "total_payment_volume_eur"
].sum(min_count=1)

reconciled_fees = daily[
    "reconciled_processing_fees_eur"
].sum(min_count=1)

chargeback_transactions = daily[
    "chargeback_transactions"
].sum()

chargeback_amount = daily[
    "total_chargeback_amount_eur"
].sum(min_count=1)

missing_fx = daily[
    "missing_fx_rate_transactions"
].sum()


approval_rate = calculate_rate(
    approved_transactions,
    total_transactions
)


if missing_fx > 0:

    st.warning(
        f"{format_number(missing_fx)} transactions "
        "have missing exchange rates. "
        "EUR amounts may be incomplete."
    )


st.subheader("Key Performance Indicators")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Total Payment Volume",
    format_eur(payment_volume)
    if pd.notna(payment_volume) else "N/A"
)

col2.metric(
    "Total Transactions",
    format_number(total_transactions)
)

col3.metric(
    "Reconciled Processing Fees",
    format_eur(reconciled_fees)
    if pd.notna(reconciled_fees) else "N/A"
)


col4, col5, col6 = st.columns(3)

col4.metric(
    "Approval Rate",
    f"{approval_rate:.2f}%"
    if approval_rate is not None else "N/A"
)

col5.metric(
    "Total Chargeback Amount",
    format_eur(chargeback_amount)
    if pd.notna(chargeback_amount) else "N/A"
)

col6.metric(
    "Chargeback Transactions",
    format_number(chargeback_transactions)
)


st.divider()


# ============================================================
# DAILY PAYMENT VOLUME
# ============================================================

st.subheader("Daily Payment Volume")

fig_volume = px.line(
    daily,
    x="transaction_date",
    y="total_payment_volume_eur",
    labels={
        "transaction_date": "Date",
        "total_payment_volume_eur": "Payment Volume (EUR)"
    }
)

fig_volume.update_traces(
    line=dict(width=3),
    fill="tozeroy",
    hovertemplate=(
        "%{x|%d %b %Y}<br>"
        "Payment volume: €%{y:,.2f}"
        "<extra></extra>"
    )
)

fig_volume.update_layout(
    yaxis_tickprefix="€",
    hovermode="x unified",
    height=350
)

st.plotly_chart(
    fig_volume,
    width="stretch"
)


# ============================================================
# TRANSACTION STATUS AND APPROVAL RATE
# ============================================================

col1, col2 = st.columns(2)


with col1:

    st.subheader("Transaction Status")

    status_df = pd.DataFrame({
        "status": [
            "Approved",
            "Declined",
            "Pending"
        ],
        "transactions": [
            approved_transactions,
            declined_transactions,
            pending_transactions
        ]
    })

    fig_status = px.pie(
        status_df,
        names="status",
        values="transactions",
        hole=0.55,
        color="status",
        color_discrete_map={
            "Approved": "#22c55e",
            "Declined": "#ef4444",
            "Pending": "#f59e0b"
        }
    )

    fig_status.update_layout(
        height=350,
        legend=dict(
            orientation="h",
            y=-0.1
        )
    )

    st.plotly_chart(
        fig_status,
        width="stretch"
    )


with col2:

    st.subheader("Daily Approval Rate")

    daily["approval_rate_pct"] = (
        daily["approved_transactions"]
        .div(
            daily["total_transactions"].where(
                daily["total_transactions"] != 0
            )
        )
        .mul(100)
    )

    fig_approval = px.line(
        daily,
        x="transaction_date",
        y="approval_rate_pct",
        labels={
            "transaction_date": "Date",
            "approval_rate_pct": "Approval Rate"
        }
    )

    fig_approval.update_layout(
        yaxis_ticksuffix="%",
        yaxis_range=[0, 100],
        height=350
    )

    st.plotly_chart(
        fig_approval,
        width="stretch"
    )


st.divider()


# ============================================================
# PROCESSING FEES
# ============================================================

st.subheader("Daily Processing Fees")

fig_fees = go.Figure()

fig_fees.add_trace(
    go.Scatter(
        x=daily["transaction_date"],
        y=daily["expected_processing_fees_eur"],
        name="Expected Fees",
        mode="lines",
        line=dict(dash="dash")
    )
)

fig_fees.add_trace(
    go.Scatter(
        x=daily["transaction_date"],
        y=daily["reconciled_processing_fees_eur"],
        name="Reconciled Fees",
        mode="lines"
    )
)

fig_fees.update_layout(
    xaxis_title="Date",
    yaxis_title="Processing Fees (EUR)",
    yaxis_tickprefix="€",
    hovermode="x unified",
    height=350,
    legend=dict(
        orientation="h",
        y=1.1
    )
)

st.plotly_chart(
    fig_fees,
    width="stretch"
)


# ============================================================
# MERCHANT CATEGORY
# ============================================================

st.subheader("Payment Volume by Merchant Category")

fig_categories = px.bar(
    categories.sort_values("payment_volume_eur"),
    x="payment_volume_eur",
    y="category",
    orientation="h",
    labels={
        "payment_volume_eur": "Payment Volume (EUR)",
        "category": "Merchant Category"
    }
)

fig_categories.update_layout(
    xaxis_tickprefix="€",
    height=400
)

st.plotly_chart(
    fig_categories,
    width="stretch"
)


# ============================================================
# CURRENCY AND PAYMENT METHOD
# ============================================================

col1, col2 = st.columns(2)


with col1:

    st.subheader("Volume by Original Currency")

    fig_currency = px.bar(
        currencies,
        x="currency",
        y="payment_volume_eur",
        labels={
            "currency": "Original Currency",
            "payment_volume_eur": "Payment Volume (EUR)"
        }
    )

    fig_currency.update_layout(
        yaxis_tickprefix="€",
        height=350
    )

    st.plotly_chart(
        fig_currency,
        width="stretch"
    )


with col2:

    st.subheader("Volume by Payment Method")

    fig_methods = px.bar(
        payment_methods,
        x="payment_method",
        y="payment_volume_eur",
        labels={
            "payment_method": "Payment Method",
            "payment_volume_eur": "Payment Volume (EUR)"
        }
    )

    fig_methods.update_layout(
        yaxis_tickprefix="€",
        height=350
    )

    st.plotly_chart(
        fig_methods,
        width="stretch"
    )


st.divider()


# ============================================================
# DAILY FINANCIAL DATA
# ============================================================

with st.expander("Daily Financial Data"):

    st.dataframe(
        daily,
        width="stretch",
        hide_index=True
    )

    csv = daily.to_csv(index=False)

    st.download_button(
        label="Download CSV",
        data=csv,
        file_name=(
            f"finflow_financial_overview_"
            f"{start_date}_{end_date}.csv"
        ),
        mime="text/csv"
    )


st.caption(
    "Source: Snowflake | "
    "Transformation: dbt | "
    "Orchestration: Apache Airflow"
)
