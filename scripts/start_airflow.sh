
#!/usr/bin/env bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PROJECT_ROOT"

# Activate Airflow's isolated Python environment
source "$PROJECT_ROOT/.venv-airflow/bin/activate"

# Airflow configuration
export AIRFLOW_HOME="$PROJECT_ROOT/.airflow"

export AIRFLOW__CORE__DAGS_FOLDER="$PROJECT_ROOT/dags"

export AIRFLOW__CORE__LOAD_EXAMPLES=False

export AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=True

export AIRFLOW__API__HOST=127.0.0.1

export AIRFLOW__API__PORT=8080

export FINFLOW_PROJECT_ROOT="$PROJECT_ROOT"

# Ensure subprocesses use the correct environment
export PATH="$PROJECT_ROOT/.venv-airflow/bin:$PATH"

# Start Airflow
exec "$PROJECT_ROOT/.venv-airflow/bin/airflow" standalone
