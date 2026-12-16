
# FinFlow — Data Model

## Overview

FinFlow implements a layered analytical data model in
Snowflake using dbt.

The architecture separates source records, standardized
data, intermediate business logic and analytical tables.

The final analytical layer follows a dimensional modeling
approach, combining customer and merchant dimensions,
transaction-level fact tables and daily financial aggregates.

## Data Layers

| Layer | Responsibility |
|---|---|
| RAW | Preserve ingested source records |
| STAGING | Standardization, typing and deduplication |
| INTERMEDIATE | Incremental processing, validation, reconciliation and FX logic |
| MARTS | Dimensional models and financial reporting |

## Source Tables

The dbt project declares six source tables.

| Source | Description |
|---|---|
| raw.customers | Customer master data |
| raw.merchants | Merchant profiles and processing fees |
| raw.transactions | Source-level payment transactions |
| raw.settlements | Transaction settlement records |
| raw.chargebacks | Chargeback events |
| raw.exchange_rates | Historical ECB exchange rates |

Pipeline state and execution logs are maintained separately
in the RAW schema for operational monitoring.

## Model Lineage

```mermaid
flowchart TD

    subgraph RAW["RAW Sources"]
        RC["customers"]
        RM["merchants"]
        RT["transactions"]
        RS["settlements"]
        RB["chargebacks"]
        RF["exchange_rates"]
    end

    subgraph STAGING["Staging Models"]
        SC["stg_customers"]
        SM["stg_merchants"]
        ST["stg_transactions"]
        SS["stg_settlements"]
        SB["stg_chargebacks"]
        SF["stg_exchange_rates"]
    end

    subgraph INTERMEDIATE["Intermediate Models"]
        INC["int_transactions_incremental"]
        VAL["int_transactions_validated"]
        REJ["int_rejected_transactions"]
        REC["int_payment_reconciliation"]
        FX["int_daily_exchange_rates"]
    end

    subgraph MARTS["Analytical Models"]
        DC["dim_customers"]
        DM["dim_merchants"]
        FT["fct_transactions"]
        FE["fct_transactions_eur"]
        MF["mart_daily_finance"]
        ME["mart_daily_finance_eur"]
    end

    RC --> SC
    RM --> SM
    RT --> INC
    RS --> SS
    RB --> SB
    RF --> SF

    INC --> ST
    SM --> ST

    SC --> VAL
    SM --> VAL
    ST --> VAL

    VAL --> REJ
    VAL --> REC
    SM --> REC
    SS --> REC

    VAL --> FX
    SF --> FX

    SC --> DC
    SM --> DM

    REC --> FT
    SB --> FT

    FT --> FE
    FX --> FE

    FT --> MF
    FE --> ME

    classDef source fill:#475569,color:#fff
    classDef staging fill:#2563eb,color:#fff
    classDef intermediate fill:#0369a1,color:#fff
    classDef marts fill:#047857,color:#fff
    classDef incremental fill:#b45309,color:#fff

    class RC,RM,RT,RS,RB,RF source
    class SC,SM,ST,SS,SB,SF staging
    class VAL,REJ,REC,FX intermediate
    class DC,DM,FT,FE,MF,ME marts
    class INC incremental
```

The incremental transaction model is consumed by the
staging transaction model. As a result, the actual lineage
is not strictly sequential across schema boundaries.

## Dimensional Model

### Dimensions

| Model | Grain | Primary key |
|---|---|---|
| dim_customers | One row per customer | CUSTOMER_ID |
| dim_merchants | One row per merchant | MERCHANT_ID |

Customer and merchant dimensions provide descriptive
attributes for analytical queries.

### Fact Tables

| Model | Grain |
|---|---|
| fct_transactions | One row per transaction |
| fct_transactions_eur | One row per transaction |

The transaction fact table consolidates payment records,
settlement reconciliation and chargeback information.

The EUR fact table extends the financial model with
exchange rates and standardized monetary amounts.

### Logical Star Schema

```mermaid
erDiagram

    DIM_CUSTOMERS ||--o{ FCT_TRANSACTIONS : customer_id

    DIM_MERCHANTS ||--o{ FCT_TRANSACTIONS : merchant_id

    FCT_TRANSACTIONS ||--|| FCT_TRANSACTIONS_EUR : transaction_id

    DIM_CUSTOMERS {
        integer customer_id PK
        string customer_name
        string country
    }

    DIM_MERCHANTS {
        integer merchant_id PK
        string merchant_name
        string category
        decimal fee_rate
    }

    FCT_TRANSACTIONS {
        string transaction_id PK
        integer customer_id FK
        integer merchant_id FK
        string status
        string reconciliation_status
    }

    FCT_TRANSACTIONS_EUR {
        string transaction_id PK
        decimal amount_eur
        decimal approved_amount_eur
        decimal fx_rate
        date fx_rate_date
    }
```

The diagram represents logical analytical relationships.
Relationship tests in dbt validate referential integrity.

It does not imply that physical foreign key constraints
are enforced by Snowflake.

## Financial Data Marts

| Model | Grain | Purpose |
|---|---|---|
| mart_daily_finance | Transaction date and currency | Original-currency financial reporting |
| mart_daily_finance_eur | Transaction date | Consolidated EUR reporting |

Original-currency aggregates are maintained separately
to prevent aggregation of incompatible monetary amounts.

The EUR reporting layer enables consolidated financial
analysis across EUR, USD and GBP transactions.

## Materialization Strategy

FinFlow uses three dbt materialization strategies.

### Views

Views are used primarily for standardization,
validation and reusable intermediate business logic.

This approach avoids unnecessary physical copies of
intermediate datasets.

### Tables

Tables are used for customer and merchant dimensions,
transaction-level facts and financial aggregates.

Persisting analytical results reduces the need to
recalculate business logic for every dashboard query.

### Incremental Models

The transaction processing layer includes an incremental
dbt model.

Its purpose is to maintain a source-level transaction
dataset while avoiding unnecessary full refreshes.

## Data Lineage Screenshot

![dbt model lineage](images/dbt_lineage.png)

## Related Documentation

- [System architecture](architecture.md)
- [Incremental loading](incremental_loading.md)
- [Data quality](data_quality.md)
- [Setup guide](setup.md)
