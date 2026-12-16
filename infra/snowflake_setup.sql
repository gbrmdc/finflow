
-- =====================================================
-- FinFlow - Snowflake Initial Setup
-- Purpose: Provision the base warehouse infrastructure
-- Run once during initial environment configuration
-- =====================================================

USE ROLE ACCOUNTADMIN;


-- 1. Create compute warehouse

CREATE WAREHOUSE IF NOT EXISTS FINFLOW_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE;


-- 2. Create database and schemas

CREATE DATABASE IF NOT EXISTS FINFLOW;

CREATE SCHEMA IF NOT EXISTS FINFLOW.RAW;

CREATE SCHEMA IF NOT EXISTS FINFLOW.STAGING;

CREATE SCHEMA IF NOT EXISTS FINFLOW.INTERMEDIATE;

CREATE SCHEMA IF NOT EXISTS FINFLOW.MARTS;


-- 3. Create ingestion role

CREATE ROLE IF NOT EXISTS FINFLOW_INGESTION_ROLE;

GRANT ROLE FINFLOW_INGESTION_ROLE
    TO ROLE SYSADMIN;


-- 4. Grant warehouse and database access

GRANT USAGE ON WAREHOUSE FINFLOW_WH
    TO ROLE FINFLOW_INGESTION_ROLE;

GRANT USAGE ON DATABASE FINFLOW
    TO ROLE FINFLOW_INGESTION_ROLE;

GRANT USAGE ON SCHEMA FINFLOW.RAW
    TO ROLE FINFLOW_INGESTION_ROLE;


-- 5. Grant ingestion infrastructure permissions

GRANT CREATE TABLE, CREATE STAGE, CREATE FILE FORMAT
    ON SCHEMA FINFLOW.RAW
    TO ROLE FINFLOW_INGESTION_ROLE;


-- 6. Create ingestion service user

CREATE USER IF NOT EXISTS FINFLOW_INGESTION_USER
    TYPE = SERVICE
    DEFAULT_ROLE = FINFLOW_INGESTION_ROLE
    DEFAULT_WAREHOUSE = FINFLOW_WH
    DEFAULT_NAMESPACE = 'FINFLOW.RAW';


-- 7. Configure RSA authentication

-- Register your own public key before connecting.
-- Remove the PEM header, footer and line breaks.
-- Never store private keys in this file.

-- ALTER USER FINFLOW_INGESTION_USER
--     SET RSA_PUBLIC_KEY = 'YOUR_RSA_PUBLIC_KEY_HERE';


-- 8. Assign ingestion role

GRANT ROLE FINFLOW_INGESTION_ROLE
    TO USER FINFLOW_INGESTION_USER;


-- 9. Verify configuration

SHOW GRANTS TO ROLE FINFLOW_INGESTION_ROLE;

SHOW GRANTS TO USER FINFLOW_INGESTION_USER;
