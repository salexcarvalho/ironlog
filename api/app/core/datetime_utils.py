"""Date/time helpers to keep DB timestamps consistent."""

from datetime import datetime, timezone


def utc_now_naive() -> datetime:
    """Return current UTC datetime without tzinfo for TIMESTAMP WITHOUT TIME ZONE columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def utc_now_iso() -> str:
    """Return current UTC datetime as ISO-8601 string with timezone info."""
    return datetime.now(timezone.utc).isoformat()


def parse_iso_to_naive_utc(value: str) -> datetime:
    """Parse ISO datetime and normalize to naive UTC for DB storage/querying."""
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = f"{normalized[:-1]}+00:00"

    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed

    return parsed.astimezone(timezone.utc).replace(tzinfo=None)
