import os
import shlex

from datetime import timedelta
from pathlib import Path

import pendulum

from airflow.sdk import DAG

from airflow.providers.standard.operators.bash import (
    BashOperator
)


ROOT_DIR = Path(

    os.environ["FINFLOW_PROJECT_ROOT"]

).resolve()


PYTHON_EXECUTABLE = shlex.quote(

    str(ROOT_DIR / ".venv" / "bin" / "python")

)


DEFAULT_ARGS = {

    "owner": "finflow",

    "retries": 2,

    "retry_delay": timedelta(minutes=2),

    "retry_exponential_backoff": True,

    "max_retry_delay": timedelta(minutes=10),

    "execution_timeout": timedelta(minutes=30)

}


def python_command(module, arguments=""):

    return (

        f"{PYTHON_EXECUTABLE} "

        f"-m {module} {arguments}"

    ).strip()


with DAG(

    dag_id="finflow_data_pipeline",

    description=(
        "End-to-end financial transactions "
        "data platform"
    ),

    start_date=pendulum.datetime(

        2026, 1, 1,

        tz="UTC"

    ),

    schedule="0 6 * * *",

    catchup=False,

    max_active_runs=1,

    default_args=DEFAULT_ARGS,

    tags=[

        "finflow",

        "finance",

        "snowflake",

        "dbt",

        "incremental"

    ]

) as dag:


    check_connections = BashOperator(

        task_id="check_connections",

        bash_command=python_command(

            "ingestion.check_connections"

        ),

        cwd=str(ROOT_DIR),

        do_xcom_push=False,

        skip_on_exit_code=None

    )


    load_transactions = BashOperator(

        task_id="load_transactions",

        bash_command=python_command(

            "ingestion.load_transactions_incremental"

        ),

        cwd=str(ROOT_DIR),

        do_xcom_push=False,

        skip_on_exit_code=None

    )


    load_exchange_rates = BashOperator(

        task_id="load_exchange_rates",

        bash_command=python_command(

            "ingestion.load_exchange_rates"

        ),

        cwd=str(ROOT_DIR),

        do_xcom_push=False,

        skip_on_exit_code=None

    )


    dbt_build = BashOperator(

        task_id="dbt_build",

        bash_command=python_command(

            "ingestion.run_dbt",

            "build"

        ),

        cwd=str(ROOT_DIR),

        do_xcom_push=False,

        skip_on_exit_code=None

    )


    validate_pipeline = BashOperator(

        task_id="validate_pipeline",

        bash_command=python_command(

            "ingestion.run_dbt",

            "validate"

        ),

        cwd=str(ROOT_DIR),

        do_xcom_push=False,

        skip_on_exit_code=None

    )


    (

        check_connections

        >> load_transactions

        >> load_exchange_rates

        >> dbt_build

        >> validate_pipeline

    )

