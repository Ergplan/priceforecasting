# Job definitions

`jobs.yaml` is the runner-neutral table of scheduled jobs: each is one `iexf` command
that needs only the environment variables in `.env.example`.

- **Mac mini** (the runner since 2026-12-14): `mac-setup.sh` sets up PostgreSQL, the job
  database and `uv`; `launchd/install.sh` installs `launchd/*.plist`. The machine's time
  zone must be Asia/Kolkata. Steps in `docs/RUNBOOK.md` section 7.
- **GitHub Actions** (manual fallback only): `.github/workflows/ingest.yml`,
  `daily-forecast.yml`, `cycle.yml`, `backup.yml`, with their former UTC schedules in a
  comment. Secrets: `DATABASE_URL`, `PUBLISH_DATABASE_URL`, `BLOB_READ_WRITE_TOKEN`,
  `SMTP_URL`, `ALERT_EMAIL_TO`; variable `IEXF_USER_AGENT`.

Commands that write or train hold a database lock (`iexf.store.db.job_lock`), so two jobs
never train at once on any runner.

Every job is idempotent. `iexf daily` first makes any scheduled issue of the last three
days that is missing, built only from data available at its scheduled time.
