"use client";

// Shown when a page cannot read the database. It never shows the error text itself,
// which could carry connection details.
export default function PageError({ reset }: { error: Error; reset: () => void }) {
  return (
    <main>
      <h1>The forecast database cannot be read</h1>
      <p>
        This page shows what the forecasting engine has stored. The database did not answer, or it
        is not connected to this site yet. No forecast is shown rather than a stale or partial one.
      </p>
      <button type="button" onClick={reset}>
        Try again
      </button>
    </main>
  );
}
