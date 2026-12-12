"""IEX market snapshot (prices and volumes): fetch raw, parse, load."""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any
from urllib.parse import urlencode
from zoneinfo import ZoneInfo

import httpx
import psycopg

from iexf.ingest.payload import ParseError, flat_objects, page_payload
from iexf.store import load, raw

IST = ZoneInfo("Asia/Kolkata")
BASE = "https://www.iexindia.com/market-data"
PRODUCT = {
    "DAM": "day-ahead-market",
    "GDAM": "green-day-ahead-market",
    "RTM": "real-time-market",
}
FIRST_15_MIN_DATE = date(2022, 4, 1)  # stated on the IEX page
MAX_RANGE_DAYS = 31
_PERIOD = re.compile(r"^(\d{2}):(\d{2})\s*-\s*(\d{2}):(\d{2})$")
GDAM_COMPONENTS = ("hydro", "wind", "other_re", "dre")


@dataclass
class Fetcher:
    """Polite HTTP: one request at a time, a fixed pause, backoff, honest errors."""

    pause_s: float = 2.0
    max_tries: int = 4
    _last: float = 0.0

    def get(self, url: str) -> bytes:
        agent = os.environ.get("IEXF_USER_AGENT", "iexf-forecast/0.1 (research; contact via site)")
        for attempt in range(self.max_tries):
            wait = self.pause_s - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                resp = httpx.get(url, headers={"User-Agent": agent}, timeout=60)
            except httpx.HTTPError:
                time.sleep(5 * 2**attempt)
                continue
            if resp.status_code == 200:
                return resp.content
            if resp.status_code in (401, 403, 429):
                raise RuntimeError(f"source refused the request ({resp.status_code}); stopping")
            time.sleep(5 * 2**attempt)
        raise RuntimeError(f"could not fetch {url} after {self.max_tries} tries")


def snapshot_url(market: str, start: date, end: date) -> str:
    query = urlencode(
        {
            "interval": "ONE_FOURTH_HOUR",
            "dp": "SELECT_RANGE",
            "showGraph": "false",
            "toDate": end.strftime("%d-%m-%Y"),
            "fromDate": start.strftime("%d-%m-%Y"),
        }
    )
    return f"{BASE}/{PRODUCT[market]}/market-snapshot?{query}"


def block_of(period: str) -> int | None:
    """'00:00 - 00:15' -> 1 ... '23:45 - 24:00' -> 96. None for summary rows."""
    m = _PERIOD.match(period.strip())
    if not m:
        return None
    h1, m1, h2, m2 = (int(g) for g in m.groups())
    start, end = h1 * 60 + m1, h2 * 60 + m2
    if start % 15 or end - start != 15:
        raise ParseError(f"period is not a 15-minute block: {period!r}")
    return start // 15 + 1


def _num(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation as exc:
        raise ParseError(f"not a number: {value!r}") from exc


def assumed_available_at(market: str, delivery: date, block: int) -> datetime:
    """Conservative publication time where the source does not state one.

    DAM and GDAM: 16:00 IST on the day before delivery. RTM: the start of the
    delivery block. Both are later than real publication, which is the safe side
    for invariant 1. See docs/SOURCES.md.
    """
    if market == "RTM":
        return datetime.combine(delivery, datetime.min.time(), IST) + timedelta(
            minutes=15 * (block - 1)
        )
    return datetime.combine(delivery - timedelta(days=1), datetime.min.time(), IST) + timedelta(
        hours=16
    )


def parse_snapshot(market: str, html: str, fetched_at: datetime) -> list[load.PriceRow]:
    """Parse one market snapshot page into price rows. Summary rows are skipped."""
    payload = page_payload(html)
    if '"records"' not in payload:
        raise ParseError("page has no records section; layout changed or an error page")
    records = flat_objects(payload, "date")
    rows: dict[tuple[date, int], load.PriceRow] = {}
    for rec in records:
        block = block_of(str(rec.get("period", "")))
        if block is None:
            continue
        try:
            delivery = datetime.strptime(rec["date"], "%d-%m-%Y").date()
        except ValueError as exc:
            raise ParseError(f"bad date: {rec['date']!r}") from exc
        if market == "GDAM":
            price = _num(rec.get("unconstrained_m_c_p"))
            cleared = _num(rec.get("total_cleared_volume"))
            unconstrained = _num(rec.get("total_unconstrained_m_c_v"))
            sell = _num(rec.get("total_sell_bid"))
            components = {
                f"{c}_{k}": float(rec[f"{c}_{k}"])
                for c in GDAM_COMPONENTS
                for k in ("sell_bid", "unconstrained_m_c_v", "cleared_volume")
                if rec.get(f"{c}_{k}") is not None
            }
        else:
            price = _num(rec.get("mcp"))
            cleared = _num(rec.get("final_scheduled_volume"))
            unconstrained = _num(rec.get("mcv"))
            sell = _num(rec.get("sell_bid"))
            components = None
        if price is None:
            continue  # block not yet cleared or not published; reported as a gap, never filled
        assumed = assumed_available_at(market, delivery, block)
        observed = fetched_at < assumed
        congestion = rec.get("congestion")
        rows[(delivery, block)] = load.PriceRow(
            market=market,
            area="ALL",
            delivery_date=delivery,
            block=block,
            price_rs_mwh=price,
            cleared_mw=cleared,
            unconstrained_mw=unconstrained,
            purchase_bid_mw=_num(rec.get("purchase_bid")),
            sell_bid_mw=sell,
            congestion=None if congestion is None else congestion == "YES",
            components=components,
            available_at=fetched_at if observed else assumed,
            available_at_basis="observed" if observed else "assumed",
        )
    return list(rows.values())


def fetched_after_settlement(fetched_at: datetime, last_delivery: date) -> bool:
    """A stored page can be reused only if it was fetched two days or more after delivery."""
    return fetched_at.astimezone(IST).date() >= last_delivery + timedelta(days=2)


def ranges(start: date, end: date, days: int = MAX_RANGE_DAYS) -> list[tuple[date, date]]:
    out = []
    while start <= end:
        stop = min(start + timedelta(days=days - 1), end)
        out.append((start, stop))
        start = stop + timedelta(days=1)
    return out


def ingest_prices(
    conn: psycopg.Connection,
    market: str,
    start: date,
    end: date,
    fetch: Callable[[str], bytes] | None = None,
    today: date | None = None,
    log: Callable[[str], None] = print,
) -> int:
    """Fetch, store raw, parse and load. Resumable: settled ranges already stored are reused."""
    fetch = fetch or Fetcher().get
    del today  # kept in the signature for callers; reuse is decided by fetch time
    start = max(start, FIRST_15_MIN_DATE)
    total = 0
    for a, b in ranges(start, end):
        url = snapshot_url(market, a, b)
        stored = raw.find(conn, url)
        if stored is None or not fetched_after_settlement(stored.fetched_at, b):
            body = fetch(url)
            with conn.transaction():
                stored = raw.save(conn, "iex", url, body, f"{market}/snapshot/{a}_{b}")
        rows = parse_snapshot(market, raw.read(stored).decode(), stored.fetched_at)
        n = load.load_prices(conn, rows, stored.id)
        total += n
        log(f"{market} {a}..{b}: {len(rows)} rows parsed, {n} written")
    return total


def rebuild_prices(conn: psycopg.Connection) -> int:
    """Re-parse every stored snapshot, oldest first, into price_actual."""
    total = 0
    for stored in raw.all_files(conn, "iex"):
        m = re.match(r"iex/(DAM|GDAM|RTM)/snapshot/", stored.path)
        if m:
            rows = parse_snapshot(m.group(1), raw.read(stored).decode(), stored.fetched_at)
            total += load.load_prices(conn, rows, stored.id)
    return total
