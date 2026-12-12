-- Read-only role for the web app. Run once per database as the owner:
--   psql "$DATABASE_URL" -v password="'...'" -f ops/readonly-role.sql
-- The password comes from the caller; it is never committed.
-- The web app gets this role's URL as DATABASE_URL_READONLY and nothing else.
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'iexf_web') THEN
        CREATE ROLE iexf_web LOGIN;
    END IF;
END $$;
ALTER ROLE iexf_web PASSWORD :password;
ALTER ROLE iexf_web SET default_transaction_read_only = on;
GRANT USAGE ON SCHEMA public TO iexf_web;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM iexf_web;
GRANT SELECT ON forecast, price_actual, market_rule, model_version, champion, backtest_run,
    backtest_metric, scenario_effect, state_month, weather, job_run, alert TO iexf_web;
-- No access to raw_file paths, model_artifact bodies, clearing curves or the audit log.
