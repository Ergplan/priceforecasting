"""Extract the JSON objects IEX embeds in its server-rendered pages."""

from __future__ import annotations

import json
import re
from typing import Any

_PUSH = re.compile(r'self\.__next_f\.push\(\[1,("(?:[^"\\]|\\.)*")\]\)')


class ParseError(ValueError):
    """The page did not have the expected structure."""


def page_payload(html: str) -> str:
    """Concatenate the string chunks of the Next.js flight payload."""
    parts = _PUSH.findall(html)
    if not parts:
        raise ParseError("no embedded payload found in page")
    try:
        return "".join(json.loads(p) for p in parts)
    except json.JSONDecodeError as exc:
        raise ParseError(f"payload chunk is not valid JSON: {exc}") from exc


def flat_objects(payload: str, first_key: str) -> list[dict[str, Any]]:
    """All flat JSON objects in the payload whose first key is `first_key`."""
    out = []
    for m in re.finditer(r'\{"' + re.escape(first_key) + r'":[^{}]*\}', payload):
        try:
            out.append(json.loads(m.group(0)))
        except json.JSONDecodeError as exc:
            raise ParseError(f"malformed record: {m.group(0)[:80]}") from exc
    return out
