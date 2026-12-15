
-- =====================================================
-- FinFlow - Snowflake dbt Setup
-- Purpose: Configure dbt service user, role and permissions
-- Prerequisite: Run snowflake_setup.sql first
-- =====================================================


-- 1. Create dbt role

USE ROLE ACCOUNTADMIN;

CREATE ROLE IF NOT EXISTS FINFLOW_DBT_ROLE;

GRANT ROLE FINFLOW_DBT_ROLE TO ROLE SYSADMIN;


-- 2. Grant warehouse and database access

GRANT USAGE ON WAREHOUSE FINFLOW_WH
    TO ROLE FINFLOW_DBT_ROLE;

GRANT USAGE ON DATABASE FINFLOW
    TO ROLE FINFLOW_DBT_ROLE;


-- 3. Grant read-only access to the RAW layer

GRANT USAGE ON SCHEMA FINFLOW.RAW
    TO ROLE FINFLOW_DBT_ROLE;

GRANT SELECT ON ALL TABLES IN SCHEMA FINFLOW.RAW
    TO ROLE FINFLOW_DBT_ROLE;

GRANT SELECT ON FUTURE TABLES IN SCHEMA FINFLOW.RAW
    TO ROLE FINFLOW_DBT_ROLE;


-- 4. Grant transformation permissions on STAGING

GRANT USAGE ON SCHEMA FINFLOW.STAGING
    TO ROLE FINFLOW_DBT_ROLE;

GRANT CREATE TABLE, CREATE VIEW
    ON SCHEMA FINFLOW.STAGING
    TO ROLE FINFLOW_DBT_ROLE;


-- 5. Grant transformation permissions on INTERMEDIATE

GRANT USAGE ON SCHEMA FINFLOW.INTERMEDIATE
    TO ROLE FINFLOW_DBT_ROLE;

GRANT CREATE TABLE, CREATE VIEW
    ON SCHEMA FINFLOW.INTERMEDIATE
    TO ROLE FINFLOW_DBT_ROLE;


-- 6. Grant transformation permissions on MARTS

GRANT USAGE ON SCHEMA FINFLOW.MARTS
    TO ROLE FINFLOW_DBT_ROLE;

GRANT CREATE TABLE, CREATE VIEW
    ON SCHEMA FINFLOW.MARTS
    TO ROLE FINFLOW_DBT_ROLE;


-- 7. Create dbt service user

CREATE USER IF NOT EXISTS FINFLOW_DBT_USER
    TYPE = SERVICE
    DEFAULT_ROLE = FINFLOW_DBT_ROLE
    DEFAULT_WAREHOUSE = FINFLOW_WH
    DEFAULT_NAMESPACE = 'FINFLOW.STAGING';


-- 8. Configure RSA key-pair authentication
-- Generate your own RSA key pair before running this step.
-- Replace the placeholder with your public key.
-- Never include the private key in this file.

-- ALTER USER FINFLOW_DBT_USER
--     SET RSA_PUBLIC_KEY = 'YOUR_RSA_PUBLIC_KEY_HERE';


-- 9. Assign dbt role to the service user

GRANT ROLE FINFLOW_DBT_ROLE
    TO USER FINFLOW_DBT_USER;


-- 10. Verify configuration

SHOW GRANTS TO ROLE FINFLOW_DBT_ROLE;

SHOW GRANTS TO USER FINFLOW_DBT_USER;
