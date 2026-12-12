-- Long-horizon forecasts are issued per scenario (Stage 5). Short horizons use 'base'.
ALTER TABLE forecast ADD COLUMN scenario text NOT NULL DEFAULT 'base';
ALTER TABLE forecast DROP CONSTRAINT forecast_pkey;
ALTER TABLE forecast ADD PRIMARY KEY
    (issue_time, market, area, delivery_date, block, horizon, scenario, quantile);

-- The state table behind a long-horizon issue is state_month; the scenario effects
-- used for an issue are stored with it so the issue can be reproduced.
CREATE TABLE scenario_effect (
    issue_time   timestamptz NOT NULL,
    market       text NOT NULL,
    scenario     text NOT NULL,
    season       text NOT NULL,
    day_type     text NOT NULL,
    block_group  text NOT NULL,
    ratio        double precision NOT NULL,   -- scenario price / base price, re-cleared curves
    blocks       integer NOT NULL,            -- re-cleared blocks the ratio rests on
    PRIMARY KEY (issue_time, market, scenario, season, day_type, block_group)
);
CREATE TRIGGER scenario_effect_immutable
    BEFORE UPDATE OR DELETE OR TRUNCATE ON scenario_effect
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_immutable();
