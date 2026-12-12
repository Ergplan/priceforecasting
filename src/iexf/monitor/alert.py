"""Alerts: recorded in the `alert` table always, emailed when SMTP is configured.

SMTP_URL has the form smtp://user:password@host:port (or smtps://); ALERT_EMAIL_TO is
a comma-separated list. Both come from the environment only.
"""

from __future__ import annotations

import os
import re
import smtplib
from email.message import EmailMessage
from urllib.parse import unquote, urlparse

import psycopg


def _send_email(subject: str, body: str) -> bool:
    url, to = os.environ.get("SMTP_URL"), os.environ.get("ALERT_EMAIL_TO")
    if not url or not to:
        return False
    u = urlparse(url)
    msg = EmailMessage()
    msg["Subject"] = f"[iexf] {subject}"
    msg["From"] = os.environ.get("ALERT_EMAIL_FROM", unquote(u.username or "iexf"))
    msg["To"] = to
    msg.set_content(body)
    cls = smtplib.SMTP_SSL if u.scheme == "smtps" else smtplib.SMTP
    with cls(u.hostname or "localhost", u.port or (465 if u.scheme == "smtps" else 587)) as s:
        if u.scheme != "smtps":
            s.starttls()
        if u.username:
            s.login(unquote(u.username), unquote(u.password or ""))
        s.send_message(msg)
    return True


_SECRET = re.compile(r"(?i)((?:apikey|api_key|token|password)=)[^&\s]+|(://[^/\s:@]+:)[^@\s]+(@)")


def redact(text: str) -> str:
    """Remove credentials from text that will be stored, mailed or shown."""
    return _SECRET.sub(lambda m: f"{m.group(1) or m.group(2)}***{m.group(3) or ''}", text)


def raise_alert(conn: psycopg.Connection, kind: str, subject: str, body: str) -> bool:
    """Record an alert and try to email it. Returns whether the email went out."""
    subject, body = redact(subject), redact(body)
    try:
        emailed = _send_email(subject, body)
    except Exception as exc:  # an alert that cannot be mailed must not stop the job
        emailed = False
        body += f"\n\n(email not sent: {type(exc).__name__})"
    conn.execute(
        "INSERT INTO alert (kind, subject, body, emailed) VALUES (%s, %s, %s, %s)",
        (kind, subject, body, emailed),
    )
    return emailed
