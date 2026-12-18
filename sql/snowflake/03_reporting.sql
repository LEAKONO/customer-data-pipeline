USE ROLE ACCOUNTADMIN;

CREATE ROLE IF NOT EXISTS reporting_role;
GRANT USAGE ON WAREHOUSE pipeline_wh TO ROLE reporting_role;
GRANT USAGE ON DATABASE ecommerce_dw TO ROLE reporting_role;
GRANT USAGE ON SCHEMA ecommerce_dw.analytics TO ROLE reporting_role;
GRANT SELECT ON ALL TABLES IN SCHEMA ecommerce_dw.analytics TO ROLE reporting_role;
GRANT SELECT ON ALL VIEWS IN SCHEMA ecommerce_dw.analytics TO ROLE reporting_role;
GRANT SELECT ON FUTURE TABLES IN SCHEMA ecommerce_dw.analytics TO ROLE reporting_role;
GRANT SELECT ON FUTURE VIEWS IN SCHEMA ecommerce_dw.analytics TO ROLE reporting_role;

SET my_user = CURRENT_USER();
GRANT ROLE reporting_role TO USER IDENTIFIER($my_user);
