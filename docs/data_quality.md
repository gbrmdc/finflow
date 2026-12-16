
# FinFlow — Data Quality and Financial Reconciliation

## Overview

FinFlow simulates financial data processing under
imperfect source conditions.

The synthetic data generator introduces controlled
anomalies to demonstrate data cleaning, validation,
financial reconciliation and exception monitoring.

The platform combines Python validation, dbt data
tests and analytical quality metrics.

## Synthetic Data Quality Issues

The initial dataset contains 50,000 generated
transactions before anomaly injection.

| Issue | Injected count |
|---|---:|
| Duplicate transaction identifiers | 100 |
| Invalid transaction statuses | 30 |
| Invalid merchant references | 20 |
| Settlement amount discrepancies | 150 |

The anomaly categories are not necessarily mutually
exclusive.

Each intentional settlement discrepancy increases
the settlement amount by 5.00 in its original currency.

## Data Quality Strategy

Data quality is enforced at multiple stages.

### Ingestion

Python validates technical source identifiers,
external API responses, required schemas and
uploaded row counts.

The ingestion layer preserves source-level records
so that downstream transformations can identify
business-level anomalies.

### Staging

The staging layer standardizes source records and
performs business-level deduplication.

### Intermediate

Intermediate models apply transaction validation,
financial reconciliation and exchange rate logic.

Rejected transactions remain available through
a dedicated analytical model.

### Marts

The analytical layer is tested for key uniqueness,
referential integrity, required values, reporting
grain and financial consistency.

## Financial Reconciliation

FinFlow compares transaction records with
settlement records and merchant fee information.

The reconciliation model classifies transactions
using the following statuses.

| Status | Description |
|---|---|
| RECONCILED | Settlement is consistent with the transaction |
| MISSING_SETTLEMENT | Expected settlement is unavailable |
| AMOUNT_MISMATCH | Settlement amount discrepancy |
| FEE_MISMATCH | Processing fee discrepancy |
| CURRENCY_MISMATCH | Inconsistent currency |
| MULTIPLE_SETTLEMENTS | Multiple settlement records |
| UNEXPECTED_SETTLEMENT | Settlement exists when not expected |
| MISSING_SETTLEMENT_VALUES | Required settlement values are missing |
| NOT_APPLICABLE | Reconciliation is not applicable |

The classifications provide a structured foundation
for financial exception analysis.

## Multi-Currency Processing

FinFlow processes transactions in:

- EUR
- USD
- GBP

Historical exchange rates are obtained from the
Frankfurter API using the ECB provider.

Exchange rate validation includes:

- Required fields.
- Positive exchange rates.
- Unique currency-date-provider combinations.
- Expected base currency.
- Expected quote currencies.

The dbt transformation layer prepares exchange
rates for transaction-level EUR conversion.

Historical rates may be carried forward when a
daily rate is unavailable, subject to the model's
coverage and freshness rules.

Additional data tests validate rate availability,
rate freshness and the absence of future exchange
rates in historical transactions.

EUR transactions are tested to ensure that identity
conversion preserves the original monetary amount.

## dbt Data Tests

The project uses generic and custom SQL data tests.

### Generic Tests

| Test type | Purpose |
|---|---|
| not_null | Validate mandatory values |
| unique | Enforce expected model grain |
| relationships | Validate referential integrity |
| accepted_values | Validate categorical domains |

### Custom SQL Assertions

The custom data tests include:

| Test | Purpose |
|---|---|
| assert_daily_finance_grain | Validate daily reporting grain |
| assert_daily_transaction_counts | Validate aggregated transaction counts |
| assert_eur_identity_conversion | Validate EUR identity conversion |
| assert_exchange_rates_grain | Validate exchange rate grain |
| assert_fx_rate_coverage | Validate FX rate availability |
| assert_fx_rate_freshness | Validate FX rate freshness |
| assert_fx_transaction_coverage | Validate transaction-level FX coverage |
| assert_incremental_transaction_coverage | Validate incremental transaction coverage |
| assert_incremental_transaction_state | Validate incremental transaction state |
| assert_no_future_fx_rates | Prevent future FX rate usage |
| assert_positive_exchange_rates | Reject invalid exchange rates |
| assert_reconciled_amounts | Validate reconciled financial amounts |
| assert_valid_transaction_coverage | Validate transaction processing coverage |

## Quality Monitoring Dashboard

The Streamlit Data Quality dashboard provides
visibility into financial and data quality exceptions.

The dashboard includes:

- Reconciliation rate.
- Reconciled and unreconciled transactions.
- Missing settlements.
- Settlement amount mismatches.
- Financial discrepancies in EUR.
- Missing exchange rates.
- Forward-filled exchange rates.
- Transaction-level exception details.

![Data Quality dashboard](images/data_quality.png)

## Automated Testing

The Python test suite includes:

- 171 isolated unit tests.
- 5 opt-in integration tests.

The full suite was successfully executed with
176 passing test cases.

The unit tests achieved 92.99% combined statement
and branch coverage across six selected Python modules.

Integration tests validate connectivity, source
schema compatibility, dashboard access permissions
and real exchange rate API extraction.

## Continuous Integration

GitHub Actions is configured to perform:

1. Dependency validation.
2. Static code analysis with Ruff.
3. Automated Python unit testing.
4. Code coverage validation.
5. Credential-free dbt project parsing.

The minimum required coverage is 85% across the
configured Python modules.

Warehouse-dependent integration tests and dbt SQL
data tests are executed separately from the
credential-free CI workflow.

## Related Documentation

- [System architecture](architecture.md)
- [Data model](data_model.md)
- [Incremental loading](incremental_loading.md)
- [Setup guide](setup.md)
