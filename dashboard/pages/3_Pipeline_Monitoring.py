
import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.data import run_query
from dashboard.helpers import (
    calculate_rate,
    classify_freshness,
    convert_numeric,
    format_date,
    format_duration,
    format_number,
)
from dashboard.queries import (
    PIPELINE_RUNS,
    PIPELINE_STATE,
    RAW_TABLE_COUNTS,
    TRANSACTION_COVERAGE,
)

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="FinFlow | Pipeline Monitoring",
    page_icon="⚙️",
    layout="wide"
)

st.sidebar.title("FinFlow")

st.sidebar.caption(
    "Financial Transactions Data Platform"
)

if st.sidebar.button("Refresh data"):
    st.cache_data.clear()
    st.rerun()


st.title("Pipeline Monitoring")

st.caption(
    "Monitor ingestion performance, data freshness, "
    "execution history and incremental loading."
)


# ============================================================
# CONFIGURATION
# ============================================================

SUCCESS_STATUSES = {
    "SUCCESS",
    "SUCCEEDED",
    "SUCCESSFUL",
    "COMPLETED"
}

FAILURE_STATUSES = {
    "FAILED",
    "FAILURE",
    "ERROR"
}

# ============================================================
# FILTERS
# ============================================================

st.sidebar.subheader("Monitoring Settings")

lookback_days = st.sidebar.selectbox(
    "Execution history",
    options=[7, 14, 30, 60, 90],
    index=2,
    format_func=lambda days: f"Last {days} days"
)


freshness_threshold = st.sidebar.number_input(
    "Freshness threshold (hours)",
    min_value=1,
    max_value=168,
    value=26,
    step=1,
    help=(
        "Maximum expected time between successful "
        "loads. Default: 24-hour schedule plus "
        "a 2-hour tolerance."
    )
)


# ============================================================
# LOAD DATA
# ============================================================

try:

    with st.spinner("Loading pipeline metadata..."):

        state = run_query(PIPELINE_STATE)

        runs = run_query(
            PIPELINE_RUNS,
            (lookback_days,)
        )

        raw_counts = run_query(
            RAW_TABLE_COUNTS
        )

        coverage = run_query(
            TRANSACTION_COVERAGE
        )

except Exception as e:

    st.error(
        "Unable to retrieve pipeline metadata."
    )

    st.exception(e)
    st.stop()


# ============================================================
# PREPARE DATA
# ============================================================

state = convert_numeric(
    state,
    [
        "last_rows_loaded",
        "hours_since_last_success"
    ]
)


runs = convert_numeric(
    runs,
    [
        "rows_extracted",
        "duration_seconds"
    ]
)


raw_counts = convert_numeric(
    raw_counts,
    ["row_count"]
)


state["freshness_status"] = (
    state["hours_since_last_success"]
    .apply(
        lambda hours: classify_freshness(
            hours,
            freshness_threshold
        )
    )
)


runs["status"] = (
    runs["status"]
    .fillna("UNKNOWN")
    .astype(str)
    .str.strip()
    .str.upper()
)


runs["started_at"] = pd.to_datetime(
    runs["started_at"],
    utc=True
)


runs["finished_at"] = pd.to_datetime(
    runs["finished_at"],
    utc=True
)


runs["execution_date"] = (
    runs["started_at"].dt.date
)


# ============================================================
# EXECUTION METRICS
# ============================================================

successful_runs = runs[
    runs["status"].isin(SUCCESS_STATUSES)
]


failed_runs = runs[
    runs["status"].isin(FAILURE_STATUSES)
]


terminal_runs = runs[
    runs["status"].isin(
        SUCCESS_STATUSES | FAILURE_STATUSES
    )
]


success_rate = calculate_rate(
    len(successful_runs),
    len(terminal_runs)
)


average_duration = successful_runs.loc[
    successful_runs["duration_seconds"] >= 0,
    "duration_seconds"
].mean()


monitored_pipelines = (
    state["pipeline_name"].nunique()
)


total_raw_records = raw_counts[
    "row_count"
].sum()


oldest_load_hours = state[
    "hours_since_last_success"
].max()


latest_transaction_date = None

if not coverage.empty:

    latest_transaction_date = coverage.iloc[0][
        "last_transaction_date"
    ]


# ============================================================
# FRESHNESS WARNINGS
# ============================================================

delayed_pipelines = state[
    state["freshness_status"] == "Delayed"
]


stale_pipelines = state[
    state["freshness_status"] == "Stale"
]


unknown_pipelines = state[
    state["freshness_status"].isin(
        ["Unknown", "Invalid timestamp"]
    )
]


if state.empty:

    st.warning(
        "No pipeline state records available."
    )


elif (
    stale_pipelines.empty
    and delayed_pipelines.empty
    and unknown_pipelines.empty
):

    st.success(
        "All monitored pipelines are within "
        "the configured freshness threshold."
    )


if not delayed_pipelines.empty:

    st.warning(
        f"{len(delayed_pipelines)} pipeline(s) "
        "are delayed."
    )


if not stale_pipelines.empty:

    st.error(
        f"{len(stale_pipelines)} pipeline(s) "
        "have stale data."
    )


if not unknown_pipelines.empty:

    st.warning(
        f"{len(unknown_pipelines)} pipeline(s) "
        "have unknown or invalid freshness metadata."
    )


if not failed_runs.empty:

    st.warning(
        f"{len(failed_runs)} failed ingestion "
        f"execution(s) recorded in the last "
        f"{lookback_days} days."
    )


# ============================================================
# KEY PERFORMANCE INDICATORS
# ============================================================

st.subheader("Pipeline Health")


col1, col2, col3 = st.columns(3)


col1.metric(
    "Monitored Pipelines",
    format_number(monitored_pipelines)
)


col2.metric(
    "Execution Success Rate",
    f"{success_rate:.2f}%"
    if success_rate is not None
    else "N/A",
    help=(
        "Successful executions divided by "
        "successful and failed executions "
        "within the selected period."
    )
)


col3.metric(
    "Oldest Successful Load",
    f"{oldest_load_hours:.1f}h"
    if pd.notna(oldest_load_hours)
    else "N/A",
    help=(
        "Elapsed time since the oldest last "
        "successful load among monitored pipelines."
    )
)


col4, col5, col6 = st.columns(3)


col4.metric(
    "Total Raw Records",
    format_number(total_raw_records)
)


col5.metric(
    "Latest Transaction Date",
    format_date(latest_transaction_date)
)


col6.metric(
    "Avg. Successful Execution",
    format_duration(average_duration)
)


st.caption(
    f"Execution metrics cover the last "
    f"{lookback_days} days. "
    "Freshness metrics reflect the current "
    "pipeline state."
)


st.divider()


# ============================================================
# PIPELINE STATE AND WATERMARKS
# ============================================================

st.subheader("Pipeline State & Watermarks")

st.caption(
    "Current incremental loading position "
    "and last successful execution per pipeline."
)


if state.empty:

    st.info("No pipeline state available.")

else:

    display_state = state[
        [
            "pipeline_name",
            "last_watermark",
            "last_success_at",
            "last_rows_loaded",
            "hours_since_last_success",
            "freshness_status"
        ]
    ].copy()


    st.dataframe(
        display_state,
        width="stretch",
        hide_index=True,
        column_config={
            "pipeline_name": "Pipeline",
            "last_watermark": "Last Watermark",
            "last_success_at": "Last Successful Load",
            "last_rows_loaded": st.column_config.NumberColumn(
                "Last Rows Loaded",
                format="%d"
            ),
            "hours_since_last_success":
                st.column_config.NumberColumn(
                    "Hours Since Last Load",
                    format="%.1f"
                ),
            "freshness_status": "Freshness"
        }
    )


    freshness_data = state.dropna(
        subset=["hours_since_last_success"]
    )


    if not freshness_data.empty:

        fig_freshness = px.bar(
            freshness_data.sort_values(
                "hours_since_last_success"
            ),
            x="hours_since_last_success",
            y="pipeline_name",
            color="freshness_status",
            orientation="h",
            color_discrete_map={
                "Fresh": "#22c55e",
                "Delayed": "#f59e0b",
                "Stale": "#ef4444",
                "Invalid timestamp": "#94a3b8"
            },
            labels={
                "pipeline_name": "Pipeline",
                "hours_since_last_success":
                    "Hours Since Last Successful Load",
                "freshness_status": "Freshness"
            }
        )


        fig_freshness.add_vline(
            x=freshness_threshold,
            line_dash="dash",
            line_color="#f59e0b",
            annotation_text="Threshold"
        )


        fig_freshness.update_layout(
            height=350,
            xaxis_ticksuffix="h"
        )


        st.plotly_chart(
            fig_freshness,
            width="stretch"
        )


st.divider()


# ============================================================
# EXECUTION HISTORY
# ============================================================

st.subheader("Ingestion Execution History")


if runs.empty:

    st.info(
        "No executions found for "
        "the selected period."
    )


else:

    available_pipelines = sorted(
        runs["pipeline_name"]
        .dropna()
        .unique()
    )


    selected_pipelines = st.multiselect(
        "Filter execution history by pipeline",
        options=available_pipelines,
        default=available_pipelines
    )


    filtered_runs = runs[
        runs["pipeline_name"].isin(
            selected_pipelines
        )
    ].copy()


    if filtered_runs.empty:

        st.info("No pipelines selected.")


    else:

        col1, col2 = st.columns(2)


        with col1:

            st.markdown("#### Execution Status")

            status_summary = (
                filtered_runs
                .groupby("status")
                .size()
                .reset_index(name="executions")
            )


            status_colors = {
                **{
                    status: "#22c55e"
                    for status in SUCCESS_STATUSES
                },
                **{
                    status: "#ef4444"
                    for status in FAILURE_STATUSES
                },
                "RUNNING": "#0ea5e9"
            }


            fig_status = px.pie(
                status_summary,
                names="status",
                values="executions",
                hole=0.55,
                color="status",
                color_discrete_map=status_colors
            )


            fig_status.update_layout(
                height=350
            )


            st.plotly_chart(
                fig_status,
                width="stretch"
            )


        with col2:

            st.markdown(
                "#### Executions by Pipeline"
            )


            executions_by_pipeline = (
                filtered_runs
                .groupby(
                    [
                        "pipeline_name",
                        "status"
                    ]
                )
                .size()
                .reset_index(
                    name="executions"
                )
            )


            fig_runs = px.bar(
                executions_by_pipeline,
                x="pipeline_name",
                y="executions",
                color="status",
                barmode="stack",
                color_discrete_map=status_colors,
                labels={
                    "pipeline_name": "Pipeline",
                    "executions": "Executions",
                    "status": "Status"
                }
            )


            fig_runs.update_layout(
                height=350
            )


            st.plotly_chart(
                fig_runs,
                width="stretch"
            )


        # ====================================================
        # INGESTION VOLUME
        # ====================================================

        st.markdown("#### Daily Extraction Volume")


        successful_filtered = filtered_runs[
            filtered_runs["status"].isin(
                SUCCESS_STATUSES
            )
        ]


        daily_volume = (
            successful_filtered
            .groupby(
                [
                    "execution_date",
                    "pipeline_name"
                ],
                as_index=False
            )["rows_extracted"]
            .sum(min_count=1)
            .sort_values("execution_date")
        )


        if daily_volume.empty:

            st.info(
                "No successful executions "
                "available for volume analysis."
            )


        else:

            fig_volume = px.bar(
                daily_volume,
                x="execution_date",
                y="rows_extracted",
                color="pipeline_name",
                barmode="stack",
                labels={
                    "execution_date": "Date",
                    "rows_extracted":
                        "Extracted Records",
                    "pipeline_name": "Pipeline"
                }
            )


            fig_volume.update_layout(
                height=400,
                hovermode="x unified"
            )


            st.plotly_chart(
                fig_volume,
                width="stretch"
            )


        st.caption(
            "Extraction volume reflects records "
            "reported by successful ingestion runs, "
            "not necessarily newly inserted records."
        )


        # ====================================================
        # EXECUTION DURATION
        # ====================================================

        st.markdown("#### Execution Duration")


        duration_data = filtered_runs[
            filtered_runs[
                "duration_seconds"
            ].notna()
            & (
                filtered_runs[
                    "duration_seconds"
                ] >= 0
            )
        ].sort_values("started_at")


        if duration_data.empty:

            st.info(
                "No completed execution "
                "durations available."
            )


        else:

            fig_duration = px.line(
                duration_data,
                x="started_at",
                y="duration_seconds",
                color="pipeline_name",
                markers=True,
                hover_data=["status"],
                labels={
                    "started_at": "Execution Time",
                    "duration_seconds":
                        "Duration (seconds)",
                    "pipeline_name": "Pipeline"
                }
            )


            fig_duration.update_layout(
                height=400,
                yaxis_ticksuffix="s"
            )


            st.plotly_chart(
                fig_duration,
                width="stretch"
            )


        # ====================================================
        # RECENT EXECUTIONS
        # ====================================================

        st.markdown("#### Recent Executions")


        status_options = sorted(
            filtered_runs["status"].unique()
        )


        selected_statuses = st.multiselect(
            "Filter by execution status",
            options=status_options,
            default=status_options
        )


        history = filtered_runs[
            filtered_runs["status"].isin(
                selected_statuses
            )
        ].sort_values(
            "started_at",
            ascending=False
        )


        st.caption(
            f"{len(history):,} matching executions. "
            "Showing up to 100 records."
        )


        st.dataframe(
            history[
                [
                    "pipeline_name",
                    "status",
                    "started_at",
                    "finished_at",
                    "duration_seconds",
                    "rows_extracted",
                    "watermark_before",
                    "watermark_after"
                ]
            ].head(100),
            width="stretch",
            hide_index=True
        )


        st.download_button(
            label="Download Execution History CSV",
            data=history.to_csv(index=False),
            file_name=(
                f"finflow_pipeline_runs_"
                f"{lookback_days}d.csv"
            ),
            mime="text/csv"
        )


# ============================================================
# FAILED EXECUTIONS
# ============================================================

st.divider()

st.subheader("Failed Executions")


if failed_runs.empty:

    st.success(
        "No failed ingestion executions "
        "recorded in the selected period."
    )


else:

    st.dataframe(
        failed_runs[
            [
                "run_id",
                "pipeline_name",
                "started_at",
                "finished_at",
                "status",
                "rows_extracted",
                "watermark_before",
                "watermark_after"
            ]
        ].head(100),
        width="stretch",
        hide_index=True
    )


    st.caption(
        "Detailed error messages are available "
        "in the pipeline control table and "
        "Airflow logs."
    )


# ============================================================
# RAW TABLE COUNTS
# ============================================================

st.divider()

st.subheader("Raw Data Volume")


fig_raw = px.bar(
    raw_counts.sort_values("row_count"),
    x="row_count",
    y="table_name",
    orientation="h",
    text_auto=True,
    labels={
        "row_count": "Records",
        "table_name": "Raw Table"
    }
)


fig_raw.update_layout(
    height=400
)


st.plotly_chart(
    fig_raw,
    width="stretch"
)


with st.expander("Raw Table Counts"):

    st.dataframe(
        raw_counts,
        width="stretch",
        hide_index=True
    )


# ============================================================
# TRANSACTION AND FX COVERAGE
# ============================================================

st.divider()

st.subheader("Data Coverage")


if not coverage.empty:

    coverage_row = coverage.iloc[0]


    total_transactions = pd.to_numeric(
        coverage_row["total_transactions"]
    )


    missing_fx = pd.to_numeric(
        coverage_row["missing_fx_rates"]
    )


    fx_coverage = calculate_rate(
        total_transactions - missing_fx,
        total_transactions
    )


    col1, col2 = st.columns(2)


    col1.metric(
        "First Transaction Date",
        format_date(
            coverage_row[
                "first_transaction_date"
            ]
        )
    )


    col2.metric(
        "Last Transaction Date",
        format_date(
            coverage_row[
                "last_transaction_date"
            ]
        )
    )


    col3, col4 = st.columns(2)


    col3.metric(
        "Latest Applied FX Rate Date",
        format_date(
            coverage_row[
                "latest_fx_rate_date"
            ]
        )
    )


    col4.metric(
        "FX Rate Coverage",
        f"{fx_coverage:.2f}%"
        if fx_coverage is not None
        else "N/A"
    )


    if missing_fx > 0:

        st.warning(
            f"{format_number(missing_fx)} "
            "transactions have missing FX rates."
        )


st.divider()


# ============================================================
# PLATFORM INFORMATION
# ============================================================

st.subheader("Platform Information")


st.markdown(
    """
    | Component | Technology |
    |---|---|
    | Source Database | PostgreSQL |
    | External Data Source | Frankfurter API |
    | Ingestion | Python |
    | Loading Strategy | Incremental / MERGE |
    | Data Warehouse | Snowflake |
    | Transformation | dbt |
    | Orchestration | Apache Airflow |
    | Visualization | Streamlit / Plotly |
    """
)


st.info(
    "For task-level execution logs, retries, "
    "scheduling and DAG management, "
    "use the Apache Airflow interface."
)


st.caption(
    "Source: Snowflake pipeline control tables | "
    "Orchestration: Apache Airflow | "
    "Execution timestamps displayed in UTC"
)
