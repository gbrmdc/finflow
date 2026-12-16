import streamlit as st

from dashboard.data import run_query

st.set_page_config(
    page_title="FinFlow | Financial Analytics",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded"
)


st.sidebar.title("FinFlow")

st.sidebar.caption(
    "Financial Transactions Data Platform"
)

if st.sidebar.button("Refresh data"):
    st.cache_data.clear()
    st.rerun()


st.title("FinFlow")

st.subheader(
    "Financial Transactions Data Platform"
)

st.markdown(
    """
    An end-to-end financial data platform built
    to ingest, transform, validate and analyze
    financial transactions.
    """
)

st.divider()

st.subheader("Platform Architecture")

st.code(
    "PostgreSQL / Frankfurter API\n"
    "          ↓\n"
    "    Python Ingestion\n"
    "          ↓\n"
    "       Snowflake\n"
    "          ↓\n"
    "          dbt\n"
    "          ↓\n"
    "       Streamlit\n"
    "\n"
    "Orchestration: Apache Airflow",
    language="text"
)

st.divider()

st.subheader("Platform Status")

try:

    status = run_query(
        "SELECT CURRENT_TIMESTAMP() AS CHECKED_AT"
    )

    st.success("Snowflake connection successful")

    st.caption(
        f"Connection checked at: "
        f"{status.iloc[0]['checked_at']}"
    )

except Exception:

    st.error("Unable to connect to Snowflake")


st.divider()

st.subheader("Dashboard Pages")

col1, col2, col3 = st.columns(3)

with col1:

    st.markdown("### Financial Overview")

    st.write(
        "Transaction volume, financial performance "
        "and currency-adjusted metrics."
    )

with col2:

    st.markdown("### Data Quality")

    st.write(
        "Data integrity, reconciliation "
        "and validation metrics."
    )

with col3:

    st.markdown("### Pipeline Monitoring")

    st.write(
        "Data freshness, incremental ingestion "
        "and pipeline status."
    )