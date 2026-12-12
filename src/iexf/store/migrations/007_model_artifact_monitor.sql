-- Fitted models live in the database so any runner can issue from them (Stage 6).
CREATE TABLE model_artifact (
    version_id text PRIMARY KEY REFERENCES model_version (id),
    body       bytea NOT NULL,
    sha256     text NOT NULL
);
CREATE TRIGGER model_artifact_immutable
    BEFORE UPDATE OR DELETE OR TRUNCATE ON model_artifact
    FOR EACH STATEMENT EXECUTE FUNCTION iexf_immutable();

-- One row per scheduled job run: what it did, and whether it ended cleanly.
CREATE TABLE job_run (
    id          bigserial PRIMARY KEY,
    job         text NOT NULL,              -- daily | cycle | ingest | backup
    started_at  timestamptz NOT NULL,
    finished_at timestamptz NOT NULL DEFAULT now(),
    ok          boolean NOT NULL,
    summary     jsonb NOT NULL DEFAULT '{}'
);

-- Alerts raised by the monitor, whether or not an email could be sent.
CREATE TABLE alert (
    id         bigserial PRIMARY KEY,
    raised_at  timestamptz NOT NULL DEFAULT now(),
    kind       text NOT NULL,               -- stale_data | missed_issue | drift | job_failed | degraded
    subject    text NOT NULL,
    body       text NOT NULL,
    emailed    boolean NOT NULL
);
