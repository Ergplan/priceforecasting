# Job definitions

`jobs.yaml` is the runner-neutral table of scheduled jobs: each is one `iexf` command
that needs only the environment variables in `.env.example`.

- **GitHub Actions** (current runner): `.github/workflows/ingest.yml`, `daily-forecast.yml`,
  `cycle.yml`, `backup.yml`. Schedules are in UTC with the IST time in a comment. All share
  one concurrency group so two jobs never train models at once. Secrets: `DATABASE_URL`,
  `SMTP_URL`, `ALERT_EMAIL_TO`; variable `IEXF_USER_AGENT`.
- **Mac mini** (later): `launchd/*.plist` and `launchd/install.sh`. Untested until the
  runner moves. The machine's time zone must be Asia/Kolkata.

Every job is idempotent. `iexf daily` first makes any scheduled issue of the last three
days that is missing, built only from data available at its scheduled time.
