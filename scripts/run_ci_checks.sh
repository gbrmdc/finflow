
#!/usr/bin/env bash

set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PROJECT_ROOT"

PYTHON="$PROJECT_ROOT/.venv/bin/python"

DBT="$PROJECT_ROOT/.venv/bin/dbt"

export FINFLOW_RUN_INTEGRATION=0
export PYTHONUNBUFFERED=1
export PYTHONHASHSEED=0
export TZ=UTC


echo ""
echo "========================================"
echo "FinFlow - Local CI Checks"
echo "========================================"


echo ""
echo "[1/4] Validating dependencies"

"$PYTHON" -m pip check


echo ""
echo "[2/4] Running static code analysis"

"$PYTHON" -m ruff check .


echo ""
echo "[3/4] Running automated unit tests"

mkdir -p reports

"$PYTHON" -m pytest -m unit \
    --cov \
    --cov-report=term-missing \
    --cov-report=html \
    --cov-report=xml \
    --junitxml=reports/pytest.xml


echo ""
echo "[4/4] Validating dbt project"

if [ -f dbt_project/packages.yml ] || \
   [ -f dbt_project/dependencies.yml ]; then

    "$DBT" deps \
        --project-dir dbt_project \
        --profiles-dir ci/dbt \
        --target ci

fi

"$DBT" parse \
    --project-dir dbt_project \
    --profiles-dir ci/dbt \
    --target ci \
    --no-partial-parse \
    --target-path target_ci


echo ""
echo "========================================"
echo "All CI checks passed successfully."
echo "========================================"
