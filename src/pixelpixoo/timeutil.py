"""Shared ISO datetime parsing, timezone helpers, and countdown formatting."""

from __future__ import annotations

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from pixelpixoo.renderer import GREEN, ORANGE, PURPLE, RED


def parse_iso_datetime(value: str) -> datetime:
    """Parse an ISO-8601 datetime; bare ``Z`` and naive values become UTC."""
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt


def parse_session_datetime(date_str: str, time_str: str | None = None) -> datetime | None:
    """Parse Jolpica-style date + optional time (default noon UTC)."""
    if not date_str:
        return None
    clock = time_str or "12:00:00Z"
    if clock.endswith("Z"):
        clock = clock[:-1] + "+00:00"
    try:
        return parse_iso_datetime(f"{date_str}T{clock}")
    except ValueError:
        return None


def resolve_zone(tz_name: str, *, fallback: str = "UTC") -> ZoneInfo:
    """Resolve a timezone name, falling back when the name is invalid."""
    try:
        return ZoneInfo(tz_name)
    except Exception:
        try:
            return ZoneInfo(fallback)
        except Exception:
            return ZoneInfo("UTC")


def local_now(
    tz_name: str,
    *,
    now: datetime | None = None,
    fallback: str = "UTC",
) -> datetime:
    """Current (or provided) instant expressed in ``tz_name``."""
    tz = resolve_zone(tz_name, fallback=fallback)
    if now is None:
        return datetime.now(tz)
    if now.tzinfo is None:
        return now.replace(tzinfo=tz)
    return now.astimezone(tz)


def local_today(
    tz_name: str,
    *,
    now: datetime | None = None,
    fallback: str = "UTC",
) -> date:
    """Calendar date for ``now`` in ``tz_name``."""
    return local_now(tz_name, now=now, fallback=fallback).date()


def format_remaining(
    delta_seconds: float,
    *,
    zero_label: str = "NOW",
    pad_hours: bool = True,
) -> str:
    """Compact remaining-time string (e.g. ``3D 02H``, ``LIVE``, ``NOW``)."""
    if delta_seconds <= 0:
        return zero_label
    total = int(delta_seconds)
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    if days >= 100:
        return f"{days}D"
    if days >= 1:
        if pad_hours:
            return f"{days}D {hours:02d}H"
        return f"{days}D {hours}H"
    if hours >= 1:
        if pad_hours:
            return f"{hours}H {minutes:02d}M"
        return f"{hours}H {minutes}M"
    return f"{max(1, minutes)}M"


def format_remaining_pair(delta_seconds: float) -> tuple[str, str]:
    """Countdown primary + secondary labels (``LEFT`` / ``DONE``)."""
    if delta_seconds <= 0:
        return "NOW", "DONE"
    return format_remaining(delta_seconds, zero_label="NOW", pad_hours=True), "LEFT"


def remaining_seconds(target: datetime, *, now: datetime | None = None) -> float:
    current = now or datetime.now(UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return (target - current).total_seconds()


def session_countdown(start: datetime, *, now: datetime | None = None) -> str:
    """F1-style remaining string (``LIVE`` when started; unpadded hours)."""
    current = now or datetime.now(UTC)
    return format_remaining(
        (start - current).total_seconds(),
        zero_label="LIVE",
        pad_hours=False,
    )


def when_short(start: datetime) -> str:
    """Compact local date/time for a 64px tile (``24 AUG 15:00``)."""
    local = start.astimezone()
    return local.strftime("%d %b").upper() + local.strftime(" %H:%M")


def when_date(start: datetime) -> str:
    return start.astimezone().strftime("%d %b").upper()


def when_time(start: datetime) -> str:
    return start.astimezone().strftime("%H:%M")


def urgency_color(
    remaining: float,
    *,
    use_week_band: bool = True,
) -> tuple[int, int, int]:
    """Accent by urgency: done → <1d → (<7d orange / else purple) or orange."""
    if remaining <= 0:
        return GREEN
    if remaining < 86400:
        return RED
    if not use_week_band:
        return ORANGE
    if remaining < 7 * 86400:
        return ORANGE
    return PURPLE


def compact_days(remaining: float) -> str | None:
    """If more than a day remains, return ``Nd`` for narrow tiles."""
    if remaining > 86400:
        return f"{int(remaining) // 86400}D"
    return None
