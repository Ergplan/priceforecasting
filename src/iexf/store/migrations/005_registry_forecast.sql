-- Model registry, champions and issued forecasts (Stage 4).

CREATE TABLE model_version (
    id               text PRIMARY KEY,
    market           text NOT NULL,
    area             text NOT NULL DEFAULT 'MKT',
    horizon          text NOT NULL,
    family           text NOT NULL,          -- seasonal_naive, lgbm, lear, lgbm_spread, ensemble
    trained_at       timestamptz NOT NULL,   -- the issue time the model was fitted for
    train_from       date,
    train_to         date,
    train_rows       integer NOT NULL,
    feature_set_hash text NOT NULL,
    code_commit      text,
    metrics          jsonb NOT NULL DEFAULT '{}',
    artifact_path    text NOT NULL,
    created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER model_version_immutable
    BEFORE UPDATE OR DELETE OR TRUNCATE ON model_version
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_immutable();

-- Promotion log. The champion of a market, area and horizon is the newest row;
-- reverting a promotion is another row, so the history is never lost.
CREATE TABLE champion (
    id              bigserial PRIMARY KEY,
    market          text NOT NULL,
    area            text NOT NULL DEFAULT 'MKT',
    horizon         text NOT NULL,
    family          text NOT NULL,
    backtest_run_id text NOT NULL REFERENCES backtest_run (run_id),
    baseline_run_id text NOT NULL REFERENCES backtest_run (run_id),
    primary_metric  text NOT NULL,
    value           double precision NOT NULL,
    baseline_value  double precision NOT NULL,
    reason          text NOT NULL,
    promoted_at     timestamptz NOT NULL DEFAULT now()
);
CREATE TRIGGER champion_immutable
    BEFORE UPDATE OR DELETE OR TRUNCATE ON champion
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_immutable();

-- Issued forecasts: append-only (invariant 2).
CREATE TABLE forecast (
    issue_time       timestamptz NOT NULL,
    market           text NOT NULL,
    area             text NOT NULL DEFAULT 'MKT',
    delivery_date    date NOT NULL,
    block            smallint NOT NULL CHECK (block BETWEEN 1 AND 96),
    horizon          text NOT NULL,
    quantile         numeric(3, 2) NOT NULL CHECK (quantile > 0 AND quantile < 1),
    value            numeric NOT NULL,       -- Rs/MWh
    model_version    text NOT NULL REFERENCES model_version (id),
    data_snapshot_id text NOT NULL,
    degraded_flag    boolean NOT NULL,
    created_at       timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (issue_time, market, area, delivery_date, block, horizon, quantile)
);
CREATE TRIGGER forecast_append_only
    BEFORE UPDATE OR DELETE OR TRUNCATE ON forecast
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_immutable();
CREATE INDEX forecast_delivery ON forecast (market, area, delivery_date, block);
