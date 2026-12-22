from datetime import UTC, datetime, timedelta


def utcnow() -> datetime:
    return datetime.now(UTC)


def as_utc(dt: datetime | None) -> datetime | None:
    """SQLite returns naive datetimes; treat them as UTC so comparisons are safe."""
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def add_days(dt: datetime, days: int) -> datetime:
    return dt + timedelta(days=days)


def humanize_age(dt: datetime | None, now: datetime | None = None) -> str:
    if dt is None:
        return "never"
    delta = (now or utcnow()) - as_utc(dt)
    days = max(delta.days, 0)
    if days < 1:
        return "today"
    if days < 30:
        return f"{days} days ago"
    months = days // 30
    return f"{months} months ago" if months < 24 else f"{months // 12} years ago"
