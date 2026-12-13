-- Scheduled issues in a backtest's scored window that produced no forecast. Promotion
-- refuses a run that skipped any (KNOWN-GAPS 54). Null for runs written before this.
ALTER TABLE backtest_run ADD COLUMN skipped integer;
