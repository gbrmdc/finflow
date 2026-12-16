import pandas as pd
import streamlit as st

from utils.connections import get_snowflake_connection


@st.cache_data(ttl=300, show_spinner=False)
def run_query(
    query: str,
    params: tuple | None = None
) -> pd.DataFrame:

    conn = get_snowflake_connection()

    try:
        with conn.cursor() as cursor:

            cursor.execute(
                "USE ROLE FINFLOW_DASHBOARD_ROLE"
            )

            cursor.execute(
                "USE SECONDARY ROLES NONE"
            )

            if params is None:
                cursor.execute(query)
            else:
                cursor.execute(query, params)

            columns = [
                column[0].lower()
                for column in cursor.description
            ]

            rows = cursor.fetchall()

            return pd.DataFrame(
                rows,
                columns=columns
            )

    finally:
        conn.close()