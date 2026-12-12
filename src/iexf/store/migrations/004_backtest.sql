CREATE TABLE backtest_run (
    run_id        text PRIMARY KEY,
    created_at    timestamptz NOT NULL DEFAULT now(),
    model         text NOT NULL,
    market        text NOT NULL,
    horizon       text NOT NULL,
    first_issue   timestamptz NOT NULL,
    last_issue    timestamptz NOT NULL,
    issues        integer NOT NULL,
    code_commit   text,
    forecast_path text NOT NULL
);
CREATE TABLE backtest_metric (
    run_id       text NOT NULL REFERENCES backtest_run (run_id),
    lead         text NOT NULL,     -- 'all', a lead day, or a lead month for long horizons
    block_group  text NOT NULL,     -- 'all' or a group from config/block_groups.yaml
    metric       text NOT NULL,
    value        double precision,
    n            integer NOT NULL,
    PRIMARY KEY (run_id, lead, block_group, metric)
);
