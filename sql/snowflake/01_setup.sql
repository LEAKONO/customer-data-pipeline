USE ROLE ACCOUNTADMIN;

CREATE WAREHOUSE IF NOT EXISTS pipeline_wh
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE;

CREATE DATABASE IF NOT EXISTS ecommerce_dw;
CREATE SCHEMA IF NOT EXISTS ecommerce_dw.raw;
CREATE SCHEMA IF NOT EXISTS ecommerce_dw.analytics;

CREATE ROLE IF NOT EXISTS pipeline_role;
GRANT USAGE, OPERATE ON WAREHOUSE pipeline_wh TO ROLE pipeline_role;
GRANT USAGE ON DATABASE ecommerce_dw TO ROLE pipeline_role;
GRANT ALL PRIVILEGES ON SCHEMA ecommerce_dw.raw TO ROLE pipeline_role;
GRANT ALL PRIVILEGES ON SCHEMA ecommerce_dw.analytics TO ROLE pipeline_role;

CREATE USER IF NOT EXISTS pipeline_svc
    TYPE = SERVICE
    DEFAULT_ROLE = pipeline_role
    DEFAULT_WAREHOUSE = pipeline_wh
    DEFAULT_NAMESPACE = ecommerce_dw.raw;
GRANT ROLE pipeline_role TO USER pipeline_svc;

SET my_user = CURRENT_USER();
GRANT ROLE pipeline_role TO USER IDENTIFIER($my_user);