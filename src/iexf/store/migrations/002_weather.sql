CREATE TABLE weather (
    point         text NOT NULL,
    variable      text NOT NULL,
    valid_time    timestamptz NOT NULL,
    lead_days     smallint NOT NULL,          -- 0 = reanalysis (actual); N = forecast run N days before
    value         real NOT NULL,
    available_at  timestamptz NOT NULL,
    raw_file_id   bigint NOT NULL REFERENCES raw_file (id),
    PRIMARY KEY (point, variable, lead_days, valid_time)
);
CREATE TRIGGER weather_single_writer
    BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE ON weather
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_single_writer();
CREATE INDEX price_actual_available_at ON price_actual (available_at);
