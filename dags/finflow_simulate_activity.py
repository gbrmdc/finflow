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


with DAG(

    dag_id="finflow_simulate_activity",

    description=(
        "Generate synthetic operational "
        "transaction activity"
    ),

    start_date=pendulum.datetime(

        2026, 1, 1,

        tz="UTC"

    ),

    schedule=None,

    catchup=False,

    max_active_runs=1,

    tags=[

        "finflow",

        "simulation",

        "testing"

    ]

) as dag:


    simulate_activity = BashOperator(

        task_id="simulate_new_transactions",

        bash_command=(

            f"{PYTHON_EXECUTABLE} "

            "-m data_generator.simulate_new_activity"

        ),

        cwd=str(ROOT_DIR),

        retries=0,

        execution_timeout=timedelta(minutes=5),

        do_xcom_push=False,

        skip_on_exit_code=None

    )
