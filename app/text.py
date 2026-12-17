import html
import re
from datetime import datetime, timezone

_TAG = re.compile(r"<[^>]+>")


def strip_html(raw: str | None) -> str:
    s = html.unescape(raw or "")   # Greenhouse sends escaped HTML
    s = _TAG.sub(" ", s)
    s = html.unescape(s)
    return re.sub(r"\s+", " ", s).strip()


def parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
