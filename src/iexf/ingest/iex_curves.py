"""IEX aggregate demand and supply curves: one request per 15-minute block."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import date, datetime, timedelta
from decimal import Decimal
from urllib.parse import urlencode

import psycopg

from iexf.ingest.iex import (
    BASE,
    PRODUCT,
    Fetcher,
    assumed_available_at,
    block_of,
    fetched_after_settlement,
)
from iexf.ingest.payload import ParseError, flat_objects, page_payload
from iexf.store import load, raw


def period_label(block: int) -> str:
    start = (block - 1) * 15
    end = start + 15
    return f"{start // 60:02d}:{start % 60:02d}-{end // 60:02d}:{end % 60:02d}"


def curve_url(market: str, delivery: date, block: int) -> str:
    label = period_label(block)
    query = urlencode({"date": delivery.strftime("%d-%m-%Y"), "fromTime": label, "toTime": label})
    return f"{BASE}/{PRODUCT[market]}/aggregate-demand-supply?{query}"


def parse_curve(
    market: str, html: str, fetched_at: datetime, expect: tuple[date, int] | None = None
) -> list[load.CurveRow]:
    """Parse one curve page. Returns no rows if the page has no data for the block."""
    records = flat_objects(page_payload(html), "period")
    rows = []
    for rec in records:
        if "buyDemand" not in rec or "deliveryDate" not in rec:
            continue
        block = block_of(rec["period"])
        if block is None:
            raise ParseError(f"curve record without a block period: {rec['period']!r}")
        try:
            delivery = date.fromisoformat(rec["deliveryDate"])
            low, high = (Decimal(p) for p in str(rec["price"]).split("-"))
        except (ValueError, ArithmeticError) as exc:
            raise ParseError(f"bad curve record: {rec!r}") from exc
        if expect and (delivery, block) != expect:
            continue  # the site answers with a default block when the one asked for is missing
        assumed = assumed_available_at(market, delivery, block)
        observed = fetched_at < assumed
        for side, key in (("demand", "buyDemand"), ("supply", "sellSupply")):
            rows.append(
                load.CurveRow(
                    market=market,
                    delivery_date=delivery,
                    block=block,
                    side=side,
                    price_low_rs_mwh=low,
                    price_rs_mwh=high,
                    cumulative_mw=Decimal(str(rec[key])),
                    available_at=fetched_at if observed else assumed,
                    available_at_basis="observed" if observed else "assumed",
                )
            )
    return rows


def ingest_curves(
    conn: psycopg.Connection,
    market: str,
    start: date,
    end: date,
    budget: int,
    fetch: Callable[[str], bytes] | None = None,
    today: date | None = None,
    log: Callable[[str], None] = print,
) -> tuple[int, int]:
    """Fetch curves newest day first, spending at most `budget` requests.

    Resumable: blocks whose page is already stored are not fetched again.
    Returns (requests made, rows written).
    """
    fetch = fetch or Fetcher(pause_s=1.5).get
    del today
    used = written = 0
    day = end
    while day >= start and used < budget:
        day_rows = 0
        for block in range(1, 97):
            url = curve_url(market, day, block)
            stored = raw.find(conn, url)
            if stored is None or not fetched_after_settlement(stored.fetched_at, day):
                if used >= budget:
                    break
                body = fetch(url)
                used += 1
                with conn.transaction():
                    stored = raw.save(conn, "iex", url, body, f"{market}/curve/{day}/{block:02d}")
            rows = parse_curve(market, raw.read(stored).decode(), stored.fetched_at, (day, block))
            n = load.load_curves(conn, rows, stored.id)
            written += n
            day_rows += len(rows)
        log(f"{market} curves {day}: {day_rows} rows parsed, requests used {used}/{budget}")
        day -= timedelta(days=1)
    return used, written


def rebuild_curves(conn: psycopg.Connection) -> int:
    total = 0
    for stored in raw.all_files(conn, "iex"):
        m = re.match(r"iex/(DAM|GDAM)/curve/(\d{4}-\d{2}-\d{2})/(\d{2})__", stored.path)
        if m:
            expect = (date.fromisoformat(m.group(2)), int(m.group(3)))
            rows = parse_curve(m.group(1), raw.read(stored).decode(), stored.fetched_at, expect)
            total += load.load_curves(conn, rows, stored.id)
    return total
