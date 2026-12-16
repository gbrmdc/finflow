
# FinFlow — Incremental Loading

## Overview

FinFlow supports both full and incremental data ingestion.

The full-load pipeline is used to initialize source
datasets in Snowflake.

The incremental transaction pipeline captures new and
updated source records without replacing the entire
transaction table on every execution.

## Pipeline Configuration

| Parameter | Value |
|---|---|
| Pipeline name | transactions_incremental |
| Source database | PostgreSQL |
| Target warehouse | Snowflake |
| Incremental column | UPDATED_AT |
| Merge key | SOURCE_ROW_ID |
| Lookback window | 5 minutes |
| Initial watermark | 1970-01-01 UTC |
| Upload chunk size | 10,000 rows |

## Watermark Management

The pipeline maintains its processing state in:

FINFLOW.RAW.PIPELINE_STATE

The state table stores the last successful watermark,
the last successful execution timestamp and the number
of source rows processed during the latest load.

Before extraction, the pipeline retrieves the previous
watermark and obtains a cutoff timestamp directly from
the PostgreSQL server.

The cutoff is independent of the local application clock.

## Extraction Strategy

The extraction window is defined as:

```text
lower_bound = previous_watermark - lookback_window
upper_bound = source_cutoff
```

The source query applies inclusive temporal boundaries:

```sql
WHERE updated_at >= :lower_bound
  AND updated_at <= :cutoff

ORDER BY updated_at, source_row_id
```

The five-minute overlap allows recently available
records to be extracted again, reducing the risk of
missing late-arriving updates.

## Technical Key versus Business Key

FinFlow distinguishes between two identifiers.

| Identifier | Purpose |
|---|---|
| TRANSACTION_ID | Business-level transaction identifier |
| SOURCE_ROW_ID | Unique source record identifier |

The ingestion layer uses SOURCE_ROW_ID as its merge key.

This allows records with duplicated business identifiers
to remain available for downstream data quality analysis.

The staging layer is responsible for business-level
deduplication.

## Temporary Loading

Extracted records are uploaded into a temporary
Snowflake table.

Before loading, the pipeline validates that:

- SOURCE_ROW_ID is not null.
- SOURCE_ROW_ID is unique within the extracted batch.
- The number of uploaded rows matches the extracted count.
- The Snowflake upload completed successfully.

## MERGE Strategy

The incremental pipeline performs a conditional MERGE.

```sql
MERGE INTO FINFLOW.RAW.TRANSACTIONS AS target

USING FINFLOW.RAW.TMP_INCREMENTAL_TRANSACTIONS
    AS source

ON target.SOURCE_ROW_ID = source.SOURCE_ROW_ID

WHEN MATCHED
    AND (
        target.UPDATED_AT IS NULL
        OR source.UPDATED_AT > target.UPDATED_AT
    )
THEN UPDATE SET ...

WHEN NOT MATCHED
THEN INSERT (...)
VALUES (...);
```

The SQL above illustrates the implemented merge strategy.

New source records are inserted.

Existing records are updated only when the incoming
source timestamp is newer.

Reprocessing an unchanged source record does not
require inserting an additional row.

## Transaction Management

The following operations execute within the same
explicit Snowflake transaction:

1. Merge transaction records.
2. Update the pipeline watermark.
3. Register successful execution metadata.
4. Commit the transaction.

If an operation fails, the pipeline executes a rollback
and records the failure.

```mermaid
flowchart TD

    A["Read previous watermark"]
    B["Get source cutoff"]
    C["Extract incremental records"]
    D["Validate and upload temporary table"]
    E["BEGIN"]
    F["MERGE transactions"]
    G["Update watermark"]
    H["Log successful execution"]
    I["COMMIT"]
    J["ROLLBACK"]
    K["Log failure"]
    L["Dispose source connection"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
    G --> H
    H --> I
    I --> L

    F -. Failure .-> J
    G -. Failure .-> J
    H -. Failure .-> J

    J --> K
    K --> L
```

This design prevents the watermark from intentionally
advancing before successful transaction processing.

## Empty Loads

The initial load and subsequent incremental loads
handle empty datasets differently.

| Scenario | Expected behavior |
|---|---|
| Empty initial load | Reject execution without deleting existing records |
| Empty incremental load | Skip transaction MERGE and advance watermark |

An empty incremental batch is considered valid when
the source query completes successfully.

## Execution Monitoring

Pipeline execution history is stored in:

FINFLOW.RAW.PIPELINE_RUNS

The history includes:

- Unique run identifier.
- Pipeline name.
- Start and finish timestamps.
- Execution status.
- Number of extracted records.
- Watermark before execution.
- Watermark after successful execution.
- Error message when execution fails.

This information is consumed by the Streamlit
Pipeline Monitoring dashboard.

## dbt Incremental Processing

FinFlow also includes an incremental dbt model:

int_transactions_incremental

The two incremental mechanisms operate at different
levels.

Python manages source-to-warehouse ingestion.

dbt manages incremental transformations inside
the warehouse.

## Automated Testing

The incremental Python ingestion module is covered
by 41 automated unit test cases.

The test suite includes:

- Watermark initialization and retrieval.
- Source cutoff calculation.
- Extraction boundaries and lookback.
- Empty datasets.
- Source identifier validation.
- Temporary table loading failures.
- MERGE statement validation.
- Watermark update failures.
- Rollback behavior.
- Execution logging.
- Connection cleanup.

The selected incremental ingestion module achieved
98.48% combined statement and branch coverage
during the validated local CI execution.

## Known Limitations

- Updates arriving outside the lookback window may be missed.
- Incremental processing depends on correct source timestamps.
- Hard deletes are not captured by the timestamp-based strategy.
- Concurrent manual executions are not fully coordinated
  by a distributed locking mechanism.
- Unit tests validate SQL generation and transaction
  control flow, but do not independently prove warehouse
  transaction semantics.

Potential improvements include change data capture,
isolated warehouse integration tests and stronger
concurrency controls.

## Related Documentation

- [System architecture](architecture.md)
- [Data model](data_model.md)
- [Data quality](data_quality.md)
- [Setup guide](setup.md)
