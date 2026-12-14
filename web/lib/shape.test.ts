import assert from "node:assert/strict";
import { test } from "node:test";
import { blockStart, isHorizon, isMarket, mean, perKwh, pickDay, ticks, toCsv, tracking } from "./shape.ts";

test("block 1 starts at midnight and block 96 at 23:45", () => {
  assert.equal(blockStart(1), "00:00");
  assert.equal(blockStart(37), "09:00");
  assert.equal(blockStart(96), "23:45");
  assert.throws(() => blockStart(0));
  assert.throws(() => blockStart(97));
});

test("market and horizon guards reject anything not listed", () => {
  assert.ok(isMarket("DAM"));
  assert.ok(!isMarket("RTM"));
  assert.ok(!isMarket("DAM'; drop table forecast"));
  assert.ok(isHorizon("year_ahead"));
  assert.ok(!isHorizon(undefined));
});

test("tracking scores only blocks with an actual", () => {
  const row = { delivery_date: "2026-01-01", block: 1 };
  const t = tracking([
    { ...row, p10: 1000, p50: 2000, p90: 3000, actual: 2500 },
    { ...row, p10: 1000, p50: 2000, p90: 3000, actual: 3500 },
    { ...row, p10: 1000, p50: 2000, p90: 3000, actual: null },
  ]);
  assert.equal(t.n, 2);
  assert.equal(t.mae, 1000);
  assert.equal(t.coverage, 0.5);
  assert.deepEqual(tracking([]), { n: 0, mae: null, coverage: null });
});

test("mean ignores gaps and never invents a value", () => {
  assert.equal(mean([1, null, 3]), 2);
  assert.equal(mean([null, undefined]), null);
});

test("csv quotes commas and quotes", () => {
  assert.equal(toCsv(["a", "b"], [["x,y", 1], ['q"r', null]]), 'a,b\n"x,y",1\n"q""r",\n');
});

test("ticks cover the range with round steps", () => {
  assert.deepEqual(ticks(0, 10000), [0, 2000, 4000, 6000, 8000, 10000]);
  assert.deepEqual(ticks(5, 5), [5]);
});

test("per kWh label", () => {
  assert.equal(perKwh(4250), "4.25");
  assert.equal(perKwh(null), "–");
});

import { byDay, rampStep, RAMP, shortDate } from "./shape.ts";

test("short dates", () => {
  assert.equal(shortDate("2026-12-03"), "3 Dec");
  assert.equal(shortDate("2027-01"), "Jan 2027");
});

test("daily means leave the actual empty unless every block has one", () => {
  const rows = [
    { delivery_date: "2026-01-01", block: 1, p10: 1, p50: 2, p90: 3, actual: 4 },
    { delivery_date: "2026-01-01", block: 2, p10: 3, p50: 4, p90: 5, actual: null },
    { delivery_date: "2026-01-02", block: 1, p10: 1, p50: 2, p90: 3, actual: 6 },
  ];
  const days = byDay(rows);
  assert.equal(days.length, 2);
  assert.equal(days[0].p50, 3);
  assert.equal(days[0].actual, null);
  assert.equal(days[1].actual, 6);
});

test("ramp steps stay inside the ramp", () => {
  assert.equal(rampStep(0, 0, 10), 0);
  assert.equal(rampStep(10, 0, 10), RAMP.length - 1);
  assert.equal(rampStep(5, 5, 5), 0);
});

test("the block-level day is the one asked for when the issue covers it, else the first", () => {
  const days = ["2026-12-14", "2026-12-15", "2026-12-16"];
  assert.equal(pickDay(days, "2026-12-15"), "2026-12-15");
  assert.equal(pickDay(days, "2027-01-20"), "2026-12-14");
  assert.equal(pickDay(days, undefined), "2026-12-14");
  assert.equal(pickDay([], "2026-12-15"), null);
});
