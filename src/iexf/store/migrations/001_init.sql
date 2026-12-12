CREATE TABLE raw_file (
    id          bigserial PRIMARY KEY,
    source      text NOT NULL,
    url         text NOT NULL,
    fetched_at  timestamptz NOT NULL,
    sha256      text NOT NULL,
    path        text NOT NULL,
    UNIQUE (url, sha256)
);

CREATE TABLE market_rule (
    market      text NOT NULL,
    valid_from  date NOT NULL,
    valid_to    date,
    floor       numeric NOT NULL,
    cap         numeric NOT NULL,
    source      text NOT NULL,
    verified    boolean NOT NULL DEFAULT false,
    PRIMARY KEY (market, valid_from)
);

CREATE TABLE price_actual (
    market             text NOT NULL CHECK (market IN ('DAM', 'GDAM', 'RTM')),
    area               text NOT NULL DEFAULT 'ALL',
    delivery_date      date NOT NULL,
    block              smallint NOT NULL CHECK (block BETWEEN 1 AND 96),
    price_rs_mwh       numeric NOT NULL,
    cleared_mw         numeric,
    unconstrained_mw   numeric,
    purchase_bid_mw    numeric,
    sell_bid_mw        numeric,
    congestion         boolean,
    components         jsonb,
    available_at       timestamptz NOT NULL,
    available_at_basis text NOT NULL CHECK (available_at_basis IN ('observed', 'assumed')),
    raw_file_id        bigint NOT NULL REFERENCES raw_file (id),
    PRIMARY KEY (market, area, delivery_date, block)
);

CREATE TABLE clearing_curve (
    market             text NOT NULL CHECK (market IN ('DAM', 'GDAM')),
    delivery_date      date NOT NULL,
    block              smallint NOT NULL CHECK (block BETWEEN 1 AND 96),
    side               text NOT NULL CHECK (side IN ('demand', 'supply')),
    price_low_rs_mwh   numeric NOT NULL,
    price_rs_mwh       numeric NOT NULL,
    cumulative_mw      numeric NOT NULL,
    method             text NOT NULL CHECK (method IN ('data', 'digitised')),
    available_at       timestamptz NOT NULL,
    available_at_basis text NOT NULL CHECK (available_at_basis IN ('observed', 'assumed')),
    raw_file_id        bigint NOT NULL REFERENCES raw_file (id),
    PRIMARY KEY (market, delivery_date, block, side, price_rs_mwh)
);

CREATE TABLE audit_log (
    id           bigserial PRIMARY KEY,
    at           timestamptz NOT NULL DEFAULT now(),
    table_name   text NOT NULL,
    action       text NOT NULL,
    row_count    integer NOT NULL,
    raw_file_id  bigint,
    detail       jsonb
);

-- Invariant 7 and the single-writer rule: only the store.load path may write.
CREATE FUNCTION iexf_single_writer() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF current_setting('iexf.writer', true) IS DISTINCT FROM 'store.load' THEN
        RAISE EXCEPTION '% may only be written through iexf.store.load', TG_TABLE_NAME;
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER price_actual_single_writer
    BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE ON price_actual
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_single_writer();
CREATE TRIGGER clearing_curve_single_writer
    BEFORE INSERT OR UPDATE OR DELETE OR TRUNCATE ON clearing_curve
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_single_writer();

-- Raw file records are immutable (invariant 3).
CREATE FUNCTION iexf_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% rows are immutable', TG_TABLE_NAME;
END $$;
CREATE TRIGGER raw_file_immutable
    BEFORE UPDATE OR DELETE OR TRUNCATE ON raw_file
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_immutable();
