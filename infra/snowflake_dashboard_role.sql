
-- ============================================================
-- FINFLOW DASHBOARD ROLE
-- ============================================================
-- Read-only access for the Streamlit dashboard.
-- Run after creating the Snowflake schemas and raw tables.

USE ROLE ACCOUNTADMIN;


-- ============================================================
-- ROLE CREATION
-- ============================================================

CREATE ROLE IF NOT EXISTS FINFLOW_DASHBOARD_ROLE;

GRANT ROLE FINFLOW_DASHBOARD_ROLE
TO ROLE SYSADMIN;


-- ============================================================
-- DATABASE ACCESS
-- ============================================================

GRANT USAGE ON DATABASE FINFLOW
TO ROLE FINFLOW_DASHBOARD_ROLE;


-- ============================================================
-- ANALYTICAL MODELS
-- ============================================================

GRANT USAGE ON SCHEMA FINFLOW.MARTS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON ALL TABLES IN SCHEMA FINFLOW.MARTS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON ALL VIEWS IN SCHEMA FINFLOW.MARTS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON FUTURE TABLES IN SCHEMA FINFLOW.MARTS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON FUTURE VIEWS IN SCHEMA FINFLOW.MARTS
TO ROLE FINFLOW_DASHBOARD_ROLE;


-- ============================================================
-- PIPELINE MONITORING
-- ============================================================

GRANT USAGE ON SCHEMA FINFLOW.RAW
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON TABLE FINFLOW.RAW.PIPELINE_STATE
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON TABLE FINFLOW.RAW.PIPELINE_RUNS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON TABLE FINFLOW.RAW.CUSTOMERS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON TABLE FINFLOW.RAW.MERCHANTS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON TABLE FINFLOW.RAW.TRANSACTIONS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON TABLE FINFLOW.RAW.SETTLEMENTS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON TABLE FINFLOW.RAW.CHARGEBACKS
TO ROLE FINFLOW_DASHBOARD_ROLE;

GRANT SELECT ON TABLE FINFLOW.RAW.EXCHANGE_RATES
TO ROLE FINFLOW_DASHBOARD_ROLE;


-- ============================================================
-- ENVIRONMENT-SPECIFIC CONFIGURATION
-- ============================================================

-- Replace the placeholders with your environment identifiers.

-- GRANT USAGE ON WAREHOUSE <WAREHOUSE_NAME>
-- TO ROLE FINFLOW_DASHBOARD_ROLE;

-- GRANT ROLE FINFLOW_DASHBOARD_ROLE
-- TO USER <SERVICE_USER>;


-- ============================================================
-- VALIDATION
-- ============================================================

SHOW GRANTS TO ROLE FINFLOW_DASHBOARD_ROLE;
