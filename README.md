
# FinFlow — Financial Transactions Data Platform

![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Snowflake](https://img.shields.io/badge/Snowflake-Data_Warehouse-29B5E8?logo=snowflake&logoColor=white)
![dbt](https://img.shields.io/badge/dbt-Transformations-FF694B?logo=dbt&logoColor=white)
![Airflow](https://img.shields.io/badge/Apache_Airflow-Orchestration-017CEE?logo=apacheairflow&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Analytics-FF4B4B?logo=streamlit&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-176_tests-0A9EDC?logo=pytest&logoColor=white)
![Coverage](https://img.shields.io/badge/Local_Coverage-92.99%25-brightgreen)
[![FinFlow CI](https://github.com/gbrmdc/finflow/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/gbrmdc/finflow/actions/workflows/ci.yml)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## Overview

FinFlow is an end-to-end financial data engineering
platform that simulates the processing, reconciliation
and monitoring of payment transactions.

The project integrates transactional data from PostgreSQL
with historical exchange rates, processes financial
records through Python ingestion pipelines and Snowflake,
and delivers analytical models and interactive dashboards
using dbt and Streamlit.

It was developed as an independent portfolio project
to demonstrate practical data engineering concepts
applied to financial operations, including incremental
processing, data quality, financial reconciliation,
workflow orchestration and pipeline observability.

All transaction records are synthetic.

## Project at a Glance

| Metric | Value |
|---|---:|
| Original synthetic transactions | 50,000 |
| Synthetic customers | 2,000 |
| Synthetic merchants | 100 |
| Supported currencies | 3 |
| dbt source tables | 6 |
| dbt models | 18 |
| dbt data tests | 67 |
| Python unit tests | 171 |
| Python integration tests | 5 |
| Total defined automated tests | 243 |
| Selected Python module coverage | 92.99% |
| Snowflake data layers | 4 |
| Airflow DAGs | 2 |
| Analytical dashboard pages | 3 |

The 176 Python test cases passed during local validation.
The dbt model and data test counts are based on the
generated project manifest.

## Key Features

- End-to-end financial ELT architecture.
- Synthetic financial data generation.
- Full and incremental data ingestion.
- Watermark-based transaction processing.
- Conditional Snowflake MERGE operations.
- Source-level record preservation and deduplication.
- Financial settlement and fee reconciliation.
- Historical exchange rate ingestion.
- Multi-currency financial reporting in EUR.
- Dimensional data modeling.
- Automated data quality tests.
- Apache Airflow workflow orchestration.
- Pipeline execution monitoring.
- Interactive Streamlit dashboards.
- Automated Python testing and code coverage.
- GitHub Actions continuous integration.
- RSA authentication and role-based access control.

## Architecture

```mermaid
flowchart TD

    subgraph SOURCES["Source Systems"]
        GEN["Synthetic Data Generator"]
        PG[("PostgreSQL")]
        FX["Frankfurter API"]

        GEN --> PG
    end

    subgraph INGESTION["Python Ingestion"]
        FULL["Full Load"]
        INC["Incremental Load"]
        RATES["Exchange Rate Load"]
    end

    PG --> FULL
    PG --> INC
    FX --> RATES

    subgraph SF["Snowflake"]
        RAW[("RAW")]

        STG["STAGING"]
        INT["INTERMEDIATE"]
        MARTS["MARTS"]

        RAW --> STG
        STG --> INT
        INT --> MARTS

        STATE[("Pipeline State")]
        RUNS[("Pipeline Runs")]
    end

    FULL --> RAW
    INC --> RAW
    RATES --> RAW

    INC --> STATE
    INC --> RUNS

    subgraph DASHBOARD["Streamlit"]
        FIN["Financial Overview"]
        DQ["Data Quality"]
        MON["Pipeline Monitoring"]
    end

    MARTS --> FIN
    MARTS --> DQ
    MARTS --> MON

    RAW --> MON
    STATE --> MON
    RUNS --> MON

    AIRFLOW["Apache Airflow"]

    AIRFLOW -.-> INC
    AIRFLOW -.-> RATES
    AIRFLOW -.-> STG

    CI["GitHub Actions"]
    TEST["pytest / Ruff / dbt parse"]

    CI --> TEST

    classDef source fill:#334155,color:#fff
    classDef ingestion fill:#1d4ed8,color:#fff
    classDef warehouse fill:#0369a1,color:#fff
    classDef analytics fill:#be123c,color:#fff
    classDef control fill:#047857,color:#fff

    class GEN,PG,FX source
    class FULL,INC,RATES ingestion
    class RAW,STG,INT,MARTS,STATE,RUNS warehouse
    class FIN,DQ,MON analytics
    class AIRFLOW,CI,TEST control
```

The diagram represents the logical platform architecture.
Detailed model dependencies are documented separately.

See [System Architecture](docs/architecture.md).

## Technology Stack

| Component | Technology |
|---|---|
| Programming and transformations | Python, SQL, Pandas, NumPy |
| Transactional database | PostgreSQL |
| External data source | Frankfurter API |
| Cloud data warehouse | Snowflake |
| Transformation framework | dbt |
| Workflow orchestration | Apache Airflow |
| Analytics and visualization | Streamlit, Plotly |
| Containerization | Docker |
| Automated testing | pytest, pytest-mock, pytest-cov |
| Static analysis | Ruff |
| Continuous integration | GitHub Actions |
| Authentication | RSA key pair |
| Version control | Git |

## Financial Use Case

FinFlow simulates a payment processing environment
containing:

- Customers.
- Merchants.
- Payment transactions.
- Settlements.
- Chargebacks.
- Historical exchange rates.

The platform processes transactions in EUR, USD
and GBP.

Financial settlement information is compared with
transaction amounts and expected merchant fees to
identify reconciliation discrepancies.

The analytical layer provides both original-currency
and consolidated EUR reporting.

## Synthetic Data Quality Issues

To simulate realistic source conditions, the
initial data generator introduces controlled anomalies.

| Anomaly | Injected count |
|---|---:|
| Duplicate transaction identifiers | 100 |
| Invalid transaction statuses | 30 |
| Invalid merchant references | 20 |
| Settlement amount discrepancies | 150 |

The ingestion layer preserves source-level records,
allowing downstream transformations to identify and
handle business-level inconsistencies.

The data quality strategy combines Python validation,
dbt data tests and analytical exception monitoring.

See [Data Quality](docs/data_quality.md).

## Incremental Data Processing

The transaction ingestion pipeline implements
watermark-based incremental processing.

Its main characteristics include:

- Extraction using source update timestamps.
- A five-minute lookback window.
- Cutoff timestamps obtained directly from PostgreSQL.
- Temporary table loading and row count validation.
- Conditional Snowflake MERGE operations.
- Technical source identifiers as merge keys.
- Watermark advancement within the load transaction.
- Rollback and failure logging.

The approach reduces unnecessary full data reloads
while supporting the reprocessing of recently
available source records.

```mermaid
flowchart LR

    A["Read Watermark"] --> B["Source Cutoff"]

    B --> C["Extract Records"]

    C --> D["Temporary Table"]

    D --> E["MERGE"]

    E --> F["Update Watermark"]

    F --> G["Log Success"]

    G --> H["COMMIT"]

    E -. Failure .-> I["ROLLBACK"]
    F -. Failure .-> I
    G -. Failure .-> I
```

The Python ingestion pipeline and the incremental
dbt model operate at different levels of the
architecture.

See [Incremental Loading](docs/incremental_loading.md).

## Data Modeling

The warehouse is organized into four logical layers.

| Layer | Responsibility |
|---|---|
| RAW | Ingested source records and operational metadata |
| STAGING | Standardization and deduplication |
| INTERMEDIATE | Validation, reconciliation, FX and incremental logic |
| MARTS | Dimensional models and financial reporting |

The analytical layer includes the following models.

### Dimensions

- dim_customers
- dim_merchants

### Fact Tables

- fct_transactions
- fct_transactions_eur

### Financial Marts

- mart_daily_finance
- mart_daily_finance_eur

The project combines views, tables and incremental
materializations according to their analytical and
processing responsibilities.

![dbt model lineage](docs/images/dbt_lineage.png)

See [Data Model](docs/data_model.md).

## Financial Reconciliation

The reconciliation model compares payment transactions
with settlement records and expected processing fees.

Supported reconciliation classifications include:

| Status | Meaning |
|---|---|
| RECONCILED | Settlement is consistent |
| MISSING_SETTLEMENT | Expected settlement is unavailable |
| AMOUNT_MISMATCH | Settlement amount discrepancy |
| FEE_MISMATCH | Processing fee discrepancy |
| CURRENCY_MISMATCH | Inconsistent currency |
| MULTIPLE_SETTLEMENTS | Multiple settlement records |
| UNEXPECTED_SETTLEMENT | Settlement exists when not expected |
| MISSING_SETTLEMENT_VALUES | Required settlement values are missing |
| NOT_APPLICABLE | Reconciliation is not applicable |

This provides a structured foundation for financial
exception analysis and monitoring.

## Workflow Orchestration

Apache Airflow coordinates the ingestion and
transformation processes.

### Main Data Pipeline

The main DAG is scheduled daily at 06:00 UTC.

```mermaid
flowchart LR

    A["Check Connections"]

    B["Load Transactions"]

    C["Load Exchange Rates"]

    D["dbt Build"]

    E["Validate Pipeline"]

    A --> B --> C --> D --> E
```

The workflow includes task retries, exponential
backoff, execution timeouts and active-run limits.

![Airflow pipeline DAG](docs/images/airflow_dag.png)

![Airflow execution grid](docs/images/airflow_grid.png)

### Synthetic Activity Simulation

A separate manually triggered DAG generates new
synthetic source activity, allowing incremental
processing to be demonstrated without regenerating
the original dataset.

## Analytics Dashboards

FinFlow includes an interactive Streamlit application
connected to the Snowflake analytical layer.

### Financial Overview

The financial overview provides consolidated
financial metrics, including:

- Total payment volume in EUR.
- Transaction counts.
- Approval rates.
- Processing fees.
- Chargeback amounts.
- Transaction volume by category, currency and payment method.

![Financial Overview](docs/images/financial_overview.png)

### Data Quality

The data quality dashboard provides visibility
into reconciliation and exchange rate exceptions.

Key metrics include:

- Reconciliation rate.
- Missing settlements.
- Settlement amount mismatches.
- Financial discrepancies.
- Missing exchange rates.
- Forward-filled exchange rates.
- Transaction-level exceptions.

![Data Quality](docs/images/data_quality.png)

### Pipeline Monitoring

The monitoring dashboard provides operational
visibility into pipeline execution.

Key information includes:

- Execution history.
- Successful and failed runs.
- Execution duration.
- Pipeline freshness.
- Watermark progression.
- Extracted row counts.
- Source and exchange rate coverage.

![Pipeline Monitoring](docs/images/pipeline_monitoring.png)

## Automated Testing

FinFlow combines Python automated tests with
warehouse-level dbt data tests.

### Python Tests

| Test suite | Test cases |
|---|---:|
| Dashboard helpers | 54 |
| Dashboard data access | 6 |
| Synthetic data generation | 34 |
| Exchange rate ingestion | 26 |
| Full-load ingestion | 10 |
| Incremental ingestion | 41 |
| External service integration | 5 |
| **Total** | **176** |

All 176 Python test cases passed during local validation.

Unit tests use fixtures and mocking to simulate
external services, allowing the suite to run
without live database or API connections.

Integration tests are opt-in and verify
communication with PostgreSQL, Snowflake
and Frankfurter.

### Code Coverage

| Python module | Coverage |
|---|---:|
| dashboard/data.py | 100.00% |
| dashboard/helpers.py | 100.00% |
| data_generator/generate_data.py | 78.38% |
| ingestion/load_exchange_rates.py | 88.60% |
| ingestion/load_snowflake.py | 97.26% |
| ingestion/load_transactions_incremental.py | 98.48% |
| **Combined coverage** | **92.99%** |

Coverage includes statements and branches
across the six configured Python modules.

### dbt Data Tests

The transformation layer includes generic
and custom SQL data tests covering:

- Key uniqueness.
- Required values.
- Referential integrity.
- Accepted categorical values.
- Financial reconciliation.
- Incremental model coverage.
- Reporting grain.
- Exchange rate coverage and freshness.

## Continuous Integration

The GitHub Actions workflow is configured to execute
on pushes, pull requests and manual triggers.

```mermaid
flowchart LR

    A["Git Push / PR"]

    B["Install Dependencies"]

    C["Ruff"]

    D["pytest"]

    E["Coverage Gate"]

    F["dbt Parse"]

    G["Test Reports"]

    A --> B --> C --> D --> E --> F --> G
```

The workflow performs:

- Dependency installation and validation.
- Static code analysis.
- Automated unit testing.
- Minimum code coverage validation.
- Credential-free dbt project parsing.
- Test and coverage artifact generation.

The minimum required coverage is 85%.

The local CI checks have been successfully validated.

The CI workflow has been successfully validated
on GitHub-hosted Ubuntu runners using Python 3.14.

## Security

The project separates ingestion, transformation
and dashboard permissions using dedicated
Snowflake roles.

Security measures include:

- RSA key pair authentication.
- Separate ingestion and dbt service users.
- Read-only dashboard access.
- Environment-based configuration.
- Local private key storage.
- Exclusion of credentials from version control.
- Credential-free continuous integration checks.

## Repository Structure

```text
.
├── .github/workflows/       # Continuous integration
├── ci/dbt/                 # Credential-free dbt profile
├── dags/                   # Airflow workflows
├── dashboard/              # Streamlit application
├── data_generator/         # Synthetic financial datasets
├── dbt_project/
│   ├── macros/             # Reusable SQL logic
│   ├── models/
│   │   ├── staging/
│   │   ├── intermediate/
│   │   └── marts/
│   └── tests/              # Custom SQL data tests
├── docs/                   # Technical documentation
│   └── images/             # Dashboard and pipeline screenshots
├── infra/                  # Database infrastructure
├── ingestion/              # Python ingestion pipelines
├── scripts/                # Local startup and CI scripts
├── tests/
│   ├── unit/
│   └── integration/
├── utils/                  # Shared connection utilities
├── .env.example
├── .coveragerc
├── pytest.ini
├── requirements.txt
├── requirements-airflow.txt
├── requirements-dev.txt
└── ruff.toml
```

## Getting Started

The full setup process requires a local
PostgreSQL instance and a configured
Snowflake account.

For complete installation, authentication
and execution instructions, see:

[Setup and Execution Guide](docs/setup.md).

### Run Unit Tests

```bash
python3.14 -m venv .venv

.venv/bin/python -m pip install \
    -r requirements-dev.txt

.venv/bin/python -m pytest -m unit
```

### Run Local CI Checks

```bash
./scripts/run_ci_checks.sh
```

### Start Airflow

After completing the required infrastructure setup:

```bash
./scripts/start_airflow.sh
```

Airflow UI:

http://localhost:8080

### Start Streamlit

```bash
./scripts/start_dashboard.sh
```

Dashboard:

http://localhost:8501

## Technical Documentation

| Document | Description |
|---|---|
| [Architecture](docs/architecture.md) | Platform components and responsibilities |
| [Data Model](docs/data_model.md) | Warehouse layers and model lineage |
| [Incremental Loading](docs/incremental_loading.md) | Watermarks, MERGE and transaction handling |
| [Data Quality](docs/data_quality.md) | Financial reconciliation and validation |
| [Setup Guide](docs/setup.md) | Installation and execution instructions |

## Engineering Decisions

The project intentionally separates ingestion,
transformation and consumption responsibilities.

Key design decisions include:

- Preserving technical source identifiers to support
  business-level deduplication.
- Using watermarks and overlapping extraction windows
  instead of routine full reloads.
- Coordinating transaction publication and watermark
  advancement within an explicit database transaction.
- Centralizing analytical business logic in dbt.
- Maintaining original-currency and EUR reporting layers.
- Separating Airflow dependencies from the main
  Python environment.
- Using isolated unit tests for credential-free CI.
- Restricting dashboard permissions to read-only access.

## Known Limitations and Future Improvements

FinFlow is a portfolio-scale platform rather than
a production payment processing system.

Potential improvements include:

- Change data capture for more robust source synchronization.
- Hard-delete propagation.
- Distributed locking for concurrent pipeline execution.
- Isolated Snowflake integration environments.
- Automated end-to-end MERGE and rollback verification.
- Centralized operational alerting.
- Infrastructure as code.
- Automated deployment to dedicated environments.
- Performance testing with larger datasets.
- Source table reconstruction requires coordinated reinitialization of technical identifiers, pipeline watermarks and downstream incremental models.

The current GitHub Actions workflow implements
continuous integration rather than automated deployment.

## Author

**Gabriel Milani**

Economics graduate with professional experience in
financial operations, data automation and analytical
data processing.

Currently pursuing postgraduate studies in
Data Science for Finance at NOVA IMS, Lisbon.

FinFlow was developed to demonstrate the application
of modern data engineering practices to financial
operations and analytical workloads.
