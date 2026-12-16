
# FinFlow — Setup and Execution Guide

This guide describes how to configure and run the
FinFlow financial data platform in a local development
environment connected to Snowflake.

All financial records used by the project are synthetic.

## 1. Prerequisites

- Python 3.14.7
- Git
- Docker and Docker Compose
- OpenSSL
- Snowflake account with administrative access for setup
- Internet access for historical exchange rate ingestion

The project was developed and validated on macOS.

The continuous integration workflow is configured to run
on Ubuntu using GitHub Actions.

## 2. Python Environment

FinFlow uses two isolated Python environments:

| Environment | Purpose |
|---|---|
| .venv | Data generation, ingestion, dbt, Streamlit and testing |
| .venv-airflow | Apache Airflow and orchestration dependencies |

The environments are separated to reduce dependency
conflicts between Airflow and the data processing stack.

### Main Environment

From the repository root:

```bash
python3.14 -m venv .venv

source .venv/bin/activate

python -m pip install --upgrade pip

python -m pip install -r requirements.txt

python -m pip check
```

### Development Dependencies

To install testing and static analysis tools:

```bash
python -m pip install -r requirements-dev.txt
```

### Airflow Environment

```bash
python3.14 -m venv .venv-airflow

.venv-airflow/bin/python -m pip install --upgrade pip

.venv-airflow/bin/python -m pip install \
    -r requirements-airflow.txt
```

## 3. Environment Variables

Create a local environment configuration:

```bash
cp .env.example .env
```

Configure the values for your PostgreSQL and
Snowflake environments.

### PostgreSQL

| Variable | Purpose |
|---|---|
| POSTGRES_USER | Source database user |
| POSTGRES_PASSWORD | Source database password |
| POSTGRES_DB | Database name |
| POSTGRES_HOST | Database hostname |
| POSTGRES_PORT | Database port |

The default local PostgreSQL configuration uses
localhost and port 5433.

### Snowflake Ingestion

| Variable | Purpose |
|---|---|
| SNOWFLAKE_ACCOUNT | Snowflake account identifier |
| SNOWFLAKE_USER | Ingestion service user |
| SNOWFLAKE_ROLE | Ingestion role |
| SNOWFLAKE_WAREHOUSE | Compute warehouse |
| SNOWFLAKE_DATABASE | Target database |
| SNOWFLAKE_SCHEMA | Target schema |
| SNOWFLAKE_PRIVATE_KEY_PATH | RSA private key location |
| SNOWFLAKE_PRIVATE_KEY_PASSPHRASE | Private key passphrase |

### dbt

| Variable | Purpose |
|---|---|
| DBT_SNOWFLAKE_USER | dbt service user |
| DBT_SNOWFLAKE_ROLE | Transformation role |
| DBT_SNOWFLAKE_PRIVATE_KEY_PATH | dbt RSA private key location |
| DBT_ENV_SECRET_PRIVATE_KEY_PASSPHRASE | dbt private key passphrase |

Never commit real environment variables, private keys
or authentication credentials to the repository.

## 4. Snowflake Configuration

FinFlow uses the following database and schemas:

```text
FINFLOW
├── RAW
├── STAGING
├── INTERMEDIATE
└── MARTS
```

The default compute warehouse is FINFLOW_WH.

### Role-Based Access Control

| Role | Responsibility |
|---|---|
| FINFLOW_INGESTION_ROLE | Source data ingestion and pipeline metadata |
| FINFLOW_DBT_ROLE | Warehouse transformations and data validation |
| FINFLOW_DASHBOARD_ROLE | Read-only analytical and monitoring access |

The dashboard role is assigned to the ingestion
service user and selected explicitly by the
dashboard connection layer.

### RSA Authentication

Create a local directory for private keys:

```bash
mkdir -p keys

chmod 700 keys
```

Generate separate encrypted RSA private keys for
the ingestion and dbt service users.

```bash
openssl genrsa 2048 | \
openssl pkcs8 -topk8 \
    -v2 aes-256-cbc \
    -inform PEM \
    -out keys/snowflake_private_key.p8
```

```bash
openssl genrsa 2048 | \
openssl pkcs8 -topk8 \
    -v2 aes-256-cbc \
    -inform PEM \
    -out keys/dbt_private_key.p8
```

Extract the corresponding public keys:

```bash
openssl pkey \
    -in keys/snowflake_private_key.p8 \
    -pubout \
    -out keys/snowflake_public_key.pub
```

```bash
openssl pkey \
    -in keys/dbt_private_key.p8 \
    -pubout \
    -out keys/dbt_public_key.pub
```

Restrict private key permissions:

```bash
chmod 600 keys/*.p8
```

Register each public key with its corresponding
Snowflake service user.

The public key value must exclude the PEM header,
footer and line breaks.

The private key must remain local.

Update the environment variables with the correct
key locations and passphrases.

### Infrastructure SQL

The repository includes the following
Snowflake infrastructure scripts:

| File | Purpose |
|---|---|
| infra/snowflake_raw_tables.sql | RAW source tables |
| infra/snowflake_incremental_setup.sql | Incremental loading infrastructure and metadata |
| infra/snowflake_dbt_setup.sql | dbt transformation infrastructure |
| infra/snowflake_dashboard_role.sql | Dashboard read-only role and permissions |
| infra/snowflake_setup.sql | Initial warehouse, database, schemas, ingestion role and service user |

Before executing these scripts, provision the
required Snowflake warehouse, database, service
users and roles.

Review the SQL statements and adapt any
account-specific identifiers before execution.

Execute administrative statements using an
appropriately authorized Snowflake role.

The Python ingestion scripts also initialize their
required RAW infrastructure when executed.


### Infrastructure Execution Order

For a new Snowflake environment:

1. Execute `infra/snowflake_setup.sql` using an
   authorized administrative role.

2. Register the ingestion service user's RSA
   public key.

3. Execute `infra/snowflake_dbt_setup.sql`.

4. Register the dbt service user's RSA public key.

5. Initialize PostgreSQL and execute the Python
   full-load ingestion module.

6. Initialize and execute the incremental
   transaction pipeline.

7. Execute the exchange rate ingestion module.

8. Execute `infra/snowflake_dashboard_role.sql`.

9. Build and validate the dbt project.

The Python ingestion modules initialize their own
RAW tables and incremental infrastructure.

These objects should be created by the ingestion
role so that the ingestion pipelines retain the
required ownership and modification privileges.

Administrative scripts must be executed by an
appropriately authorized Snowflake administrator.

This setup assumes a new, dedicated FinFlow
environment. Existing installations may require
additional ownership and permission adjustments.


## 5. Start PostgreSQL

Start the local PostgreSQL 16 container:

```bash
docker compose \
    --env-file .env \
    -f infra/docker-compose.postgres.yaml \
    up -d
```

Verify the container:

```bash
docker ps
```

The container is named:

```text
finflow-postgres
```

PostgreSQL is exposed locally through:

```text
127.0.0.1:5433
```

The database uses a persistent Docker volume.

## 6. Generate Synthetic Data

Generate the initial financial datasets:

```bash
.venv/bin/python -m data_generator.generate_data
```

The generator produces:

```text
data/
├── customers.csv
├── merchants.csv
├── transactions.csv
├── settlements.csv
└── chargebacks.csv
```

The initial configuration generates:

- 2,000 customers.
- 100 merchants.
- 50,000 original payment transactions.
- Associated settlement and chargeback records.
- Controlled data quality anomalies.

The transaction dataset also includes 100
intentionally duplicated business identifiers.

The generation process uses a fixed random seed.


## 7. Load the PostgreSQL Source Database

Execute the source loading module:

```bash
.venv/bin/python -m ingestion.load_source
```

The module loads the generated CSV datasets into
PostgreSQL.

This is an initialization operation. Existing source
tables are replaced, so it must not be executed
routinely against an active incremental environment.

## 8. Validate Connections

```bash
.venv/bin/python -m ingestion.check_connections
```

Resolve connection or permission errors before
continuing.

## 9. Initialize the Snowflake RAW Layer

Run the initial full-load ingestion module:

```bash
.venv/bin/python -m ingestion.load_snowflake
```

The ingestion role creates the required RAW tables,
loads the source datasets into temporary tables and
publishes the records into Snowflake.

Execute this step before adding incremental
metadata columns to the PostgreSQL source table.

The full-load operation is intended for initial
setup or controlled environment reconstruction.

## 10. Initialize Incremental Transaction Processing

Initialize the PostgreSQL incremental infrastructure:

```bash
docker exec -i finflow-postgres \
    psql -v ON_ERROR_STOP=1 \
    -U finflow \
    -d finflow \
    < infra/postgres_incremental_setup.sql
```

Adjust the PostgreSQL user and database name if
different values were configured.

The script creates:

- A technical source row identifier.
- An update timestamp.
- Indexes supporting incremental extraction.
- A trigger that maintains modification timestamps.

Run the incremental transaction pipeline:

```bash
.venv/bin/python -m \
    ingestion.load_transactions_incremental
```

The first execution initializes the incremental
Snowflake infrastructure and transaction dataset.

Subsequent executions retrieve the previous
watermark, extract new or updated records and
apply a conditional Snowflake MERGE.

Do not rerun the source initialization or full-load
modules without coordinating source identifiers,
pipeline state and downstream incremental models.

See [Incremental loading](incremental_loading.md)
for additional details.

## 11. Load Exchange Rates

```bash
.venv/bin/python -m ingestion.load_exchange_rates
```

The exchange rate pipeline:

1. Identifies the required historical date range.
2. Retrieves ECB rates from Frankfurter.
3. Validates the API response.
4. Loads the exchange rates into Snowflake.
5. Applies a conditional MERGE.

The supported currencies are EUR, USD and GBP.

## 12. Configure dbt

Create the local dbt profile:

```bash
cp dbt_project/profiles.example.yml \
   dbt_project/profiles.yml
```

The profile reads authentication details from
environment variables.

The local profile is excluded from version control.

The repository also includes a separate,
credential-free profile for continuous integration.

### Validate dbt Connectivity

```bash
.venv/bin/python -m ingestion.run_dbt debug
```

The wrapper loads environment variables,
resolves the RSA private key path and invokes
the dbt executable from the main Python environment.

### Build Models and Execute Data Tests

```bash
.venv/bin/python -m ingestion.run_dbt build
```

This builds the dbt models and executes their
associated data tests.

### Validate the Pipeline

```bash
.venv/bin/python -m ingestion.run_dbt validate
```

This executes the custom validate_pipeline
dbt macro.

## 13. Simulate New Source Activity

After the initial environment has been configured,
simulate additional operational activity:

```bash
.venv/bin/python -m \
    data_generator.simulate_new_activity
```

Run the incremental pipeline again:

```bash
.venv/bin/python -m \
    ingestion.load_transactions_incremental
```

Refresh exchange rates and analytical models:

```bash
.venv/bin/python -m ingestion.load_exchange_rates

.venv/bin/python -m ingestion.run_dbt build

.venv/bin/python -m ingestion.run_dbt validate
```

This demonstrates the incremental processing
workflow without regenerating the entire
original dataset.

## 14. Start Apache Airflow

```bash
./scripts/start_airflow.sh
```

Open:

http://localhost:8080

Airflow runs in a separate Python environment.

The startup script configures the local Airflow
home directory, DAG directory and project root.

DAG tasks invoke the main Python environment
through BashOperator.

### Main Pipeline

DAG identifier:

```text
finflow_data_pipeline
```

Schedule:

```text
0 6 * * *
```

The pipeline is scheduled daily at 06:00 UTC.

Tasks execute sequentially:

```text
check_connections
    ↓
load_transactions
    ↓
load_exchange_rates
    ↓
dbt_build
    ↓
validate_pipeline
```

Configuration:

| Parameter | Value |
|---|---|
| Retries per task | 2 |
| Initial retry delay | 2 minutes |
| Retry exponential backoff | Enabled |
| Maximum retry delay | 10 minutes |
| Task execution timeout | 30 minutes |
| Maximum active DAG runs | 1 |
| Catchup | Disabled |

DAGs are paused at creation and can be
enabled or triggered manually after initialization.

### Simulation Pipeline

DAG identifier:

```text
finflow_simulate_activity
```

The simulation DAG is triggered manually and
generates additional synthetic source activity.

It is independent of the scheduled ingestion DAG.

The simulation task has a five-minute execution
timeout and no automatic retries.

To demonstrate incremental processing, trigger
the simulation DAG and then run the main
data pipeline.

## 15. Start Streamlit

```bash
./scripts/start_dashboard.sh
```

Open:

http://localhost:8501

The application provides three analytical pages:

- Financial Overview.
- Data Quality.
- Pipeline Monitoring.

The dashboard queries Snowflake using a
dedicated read-only role.

## 16. Automated Testing

Install development dependencies if necessary:

```bash
.venv/bin/python -m pip install \
    -r requirements-dev.txt
```

### Unit Tests

```bash
.venv/bin/python -m pytest -m unit
```

Unit tests do not require live database
connections or external API calls.

### Integration Tests

Ensure that PostgreSQL and Snowflake are available.

```bash
FINFLOW_RUN_INTEGRATION=1 \
.venv/bin/python -m pytest -m integration
```

Integration tests are disabled by default.

### Complete Test Suite

```bash
FINFLOW_RUN_INTEGRATION=1 \
.venv/bin/python -m pytest
```

The validated local test suite contains
171 unit tests and 5 integration tests.

### Coverage Report

```bash
.venv/bin/python -m pytest -m unit \
    --cov \
    --cov-report=term-missing \
    --cov-report=html \
    --cov-report=xml
```

The HTML coverage report is generated at:

```text
htmlcov/index.html
```

## 17. Local Continuous Integration Checks

```bash
./scripts/run_ci_checks.sh
```

The script performs:

1. Dependency validation.
2. Ruff static analysis.
3. Unit tests and coverage validation.
4. Credential-free dbt project parsing.

The minimum required coverage is 85% across
the configured Python modules.

The validated local coverage is 92.99%.

## 18. Stopping Local Services

Stop Airflow and Streamlit using Ctrl+C
in their corresponding terminals.

Stop PostgreSQL:

```bash
docker compose \
    --env-file .env \
    -f infra/docker-compose.postgres.yaml \
    stop
```

The Docker volume is retained.

Snowflake is an external cloud service.
Review warehouse auto-suspension settings
to avoid unnecessary compute consumption.

## 19. Troubleshooting

| Problem | Suggested check |
|---|---|
| PostgreSQL connection refused | Verify Docker and port 5433 |
| Snowflake authentication failure | Check account, user, RSA key and passphrase |
| Snowflake authorization failure | Verify role grants and warehouse access |
| dbt profile not found | Copy profiles.example.yml to profiles.yml |
| dbt executable not found | Install requirements in the main environment |
| Fixture mocker not found | Install requirements-dev.txt |
| Dashboard query failure | Check FINFLOW_DASHBOARD_ROLE permissions |
| Airflow DAG import failure | Start Airflow using the provided startup script |
| dbt CI parsing failure | Verify ci/dbt/profiles.yml and project dependencies |

## Related Documentation

- [System architecture](architecture.md)
- [Data model](data_model.md)
- [Incremental loading](incremental_loading.md)
- [Data quality](data_quality.md)
