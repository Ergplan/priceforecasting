# web

Read-only Next.js app for the IEX price forecasts. It reads the database through the role
`iexf_web` (`ops/readonly-role.sql`) and never computes a forecast.

```bash
npm install
cp .env.example .env.local   # set DATABASE_URL_READONLY
npm run dev
```

Checks: `npm run typecheck`, `npm test`, `npm run build`.

- `lib/queries.ts`: every SQL statement. `lib/shape.ts`: pure display helpers (tested).
- `app/`: pages (`/`, `/week`, `/long`, `/accuracy`, `/health`, `/cycle/[id]`) and API routes under `app/api/`.
- `components/BandChart.tsx`: the forecast chart (median line, P10 to P90 range, comparison line, hover read-out, table view).

Deployment (not done yet): Vercel project `joulewise-forecasting`, root directory `web`,
environment variable `DATABASE_URL_READONLY`, deployment protection on every environment.
