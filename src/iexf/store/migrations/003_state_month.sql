CREATE TABLE state_month (
    state           text NOT NULL,
    region          text NOT NULL,
    month           date NOT NULL,              -- first day of the month
    energy_req_mu   numeric NOT NULL,
    energy_met_mu   numeric NOT NULL,
    peak_demand_mw  numeric,
    peak_met_mw     numeric,
    available_at    timestamptz NOT NULL,
    raw_file_id     bigint NOT NULL REFERENCES raw_file (id),
    PRIMARY KEY (state, month)
);
CREATE TRIGGER state_month_single_writer
    BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE ON state_month
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_single_writer();
