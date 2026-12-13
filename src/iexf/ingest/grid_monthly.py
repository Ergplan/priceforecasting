"""Grid-India monthly operational report (PDF supplied as a file): state-wise supply position.

The Grid-India sites refuse connections from the cloud server, so reports are
handed over as files, or fetched by address from a machine on an Indian network
(`ingest_report_url`). The PDF bytes go to the raw store first; text is extracted
with `pdftotext -layout` (poppler) and the table "Actual power supply position"
is parsed from it.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import psycopg

from iexf.ingest.iex import IST, Fetcher
from iexf.ingest.payload import ParseError
from iexf.store import load, raw

REGIONS = ("NR", "WR", "SR", "ER", "NER")
MONTHS = {
    m: i
    for i, m in enumerate(
        "JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER "
        "DECEMBER".split(),
        start=1,
    )
}
_NUM = r"-?\d+(?:\.\d+)?"
# name (anything), then 11 numbers: req/day, met/day, +/-, req, met, +/-, %, peak, met, +/-, %
_ROW = re.compile(r"^(?P<name>.*?)\s+(?P<nums>(?:" + _NUM + r"\s+){6,10}" + _NUM + r")\s*$")
_LATIN = re.compile(r"[A-Za-z][A-Za-z0-9&().,_ \-]*[A-Za-z0-9).]")
_MONTH = re.compile(r"(?:MONTH OF|POWER SUPPLY POSITION -)\s+([A-Z]+)\W+(\d{4})")


@dataclass(frozen=True)
class StateMonth:
    state: str
    region: str
    month: date
    energy_req_mu: Decimal
    energy_met_mu: Decimal
    peak_demand_mw: Decimal | None
    peak_met_mw: Decimal | None


def pdf_to_text(pdf: bytes) -> str:
    try:
        out = subprocess.run(
            ["pdftotext", "-layout", "-", "-"], input=pdf, capture_output=True, check=True
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ParseError(f"pdftotext failed (is poppler installed?): {exc}") from exc
    return out.stdout.decode("utf-8", errors="replace")


def _latin_name(text: str) -> str:
    found = _LATIN.findall(text)
    return found[-1].strip() if found else ""


def parse_supply_position(text: str) -> list[StateMonth]:
    """Parse the state-wise energy and peak table. Regional and national totals are checked."""
    m = _MONTH.search(text)
    if not m or m.group(1) not in MONTHS:
        raise ParseError("report month not found")
    month = date(int(m.group(2)), MONTHS[m.group(1)], 1)
    start = text.find("Energy Requirement & Met (MU/Day)")
    if start < 0:
        raise ParseError("supply position table not found")
    lines = text[start:].splitlines()
    rows: list[StateMonth] = []
    region_index = 0
    pending: list[tuple[str, list[Decimal]]] = []
    national: list[Decimal] | None = None
    name_line = -1  # the last line used as the name of a row above it
    for i, line in enumerate(lines):
        match = _ROW.match(line)
        if not match:
            continue
        nums = [Decimal(x) for x in match.group("nums").split()]
        name = _latin_name(match.group("name"))
        if not name:  # the English name is on the following line
            j = next((k for k in range(i + 1, min(i + 3, len(lines))) if lines[k].strip()), -1)
            if j >= 0 and not _ROW.match(lines[j]):
                name = _latin_name(lines[j])
                name_line = j if name else name_line
        if not name:  # or on the line before, when the one after holds only the Hindi name
            j = next((k for k in range(i - 1, max(i - 3, -1), -1) if lines[k].strip()), -1)
            if j > name_line and not _ROW.match(lines[j]):
                name = _latin_name(lines[j])
        if not name:
            raise ParseError(f"row without a name: {line.strip()[:60]}")
        if name == "ALL INDIA":
            national = nums
            break
        if name == "TOTAL":
            if region_index >= len(REGIONS):
                raise ParseError("more regional totals than regions")
            region = REGIONS[region_index]
            region_index += 1
            for state, n in pending:
                if len(n) < 10:
                    raise ParseError(f"row for {state} has {len(n)} numbers")
                rows.append(StateMonth(state, region, month, n[3], n[4], n[7], n[8]))
            got = sum(n[4] for _, n in pending)
            if abs(got - nums[4]) > max(Decimal(3), nums[4] * Decimal("0.001")):
                raise ParseError(f"{region}: states sum to {got} MU met, total says {nums[4]}")
            pending = []
        else:
            pending.append((name, nums))
    if national is None or region_index != len(REGIONS):
        raise ParseError("table ended before the all-India total")
    total = sum(r.energy_met_mu for r in rows)
    if abs(total - national[4]) > national[4] * Decimal("0.001"):
        raise ParseError(f"states sum to {total} MU met, all-India says {national[4]}")
    return rows


def assumed_available_at(month: date) -> datetime:
    """Reports appear in the following month; the first of the month after that is assumed."""
    following = (month.replace(day=28) + timedelta(days=40)).replace(day=1)
    return datetime.combine(following, datetime.min.time(), IST)


def ingest_report(conn: psycopg.Connection, pdf_path: Path) -> int:
    body = pdf_path.read_bytes()
    with conn.transaction():
        stored = raw.save(
            conn, "grid-india", f"file:{pdf_path.name}", body, f"monthly/{pdf_path.name}"
        )
    rows = parse_supply_position(pdf_to_text(raw.read(stored)))
    return load.load_state_month(conn, rows, assumed_available_at(rows[0].month), stored.id)


def ingest_report_url(conn: psycopg.Connection, url: str, fetcher: Fetcher | None = None) -> int:
    """Fetch a report PDF by its address (once: a stored copy is reused) and load it."""
    stored = raw.find(conn, url)
    if stored is None:
        body = (fetcher or Fetcher()).get(url)
        if not body.startswith(b"%PDF"):
            raise ParseError(f"{url} did not return a PDF")
        name = url.rsplit("/", 1)[-1]
        with conn.transaction():
            stored = raw.save(conn, "grid-india", url, body, f"monthly/{name}")
    rows = parse_supply_position(pdf_to_text(raw.read(stored)))
    return load.load_state_month(conn, rows, assumed_available_at(rows[0].month), stored.id)
