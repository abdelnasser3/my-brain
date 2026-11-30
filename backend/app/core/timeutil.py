"""All date/time logic. Store UTC, think in Africa/Cairo."""
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.config import settings

TZ = ZoneInfo(settings.timezone)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def now_local() -> datetime:
    return datetime.now(TZ)


def today_local() -> date:
    return now_local().date()


def to_local(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(TZ)


def local_to_utc(dt: datetime) -> datetime:
    """Interpret a naive datetime as Cairo local time and convert to UTC."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=TZ)
    return dt.astimezone(timezone.utc)


def week_start(d: date) -> date:
    """Egyptian week runs Saturday -> Friday."""
    # Monday=0 ... Saturday=5, Sunday=6
    return d - timedelta(days=(d.weekday() - 5) % 7)


def month_start(d: date) -> date:
    return d.replace(day=1)


def month_end(d: date) -> date:
    nxt = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    return nxt - timedelta(days=1)


def add_months(d: date, n: int) -> date:
    m = d.month - 1 + n
    y = d.year + m // 12
    m = m % 12 + 1
    day = min(d.day, month_end(date(y, m, 1)).day)
    return date(y, m, day)


PERIODS = (
    "today", "yesterday", "this_week", "last_week", "this_month", "last_month",
    "last_30_days", "this_year", "all_time",
)


def period_range(period: str, ref: date | None = None) -> tuple[date, date]:
    """Inclusive (start, end) local dates for a named period."""
    d = ref or today_local()
    if period == "today":
        return d, d
    if period == "yesterday":
        y = d - timedelta(days=1)
        return y, y
    if period == "this_week":
        s = week_start(d)
        return s, s + timedelta(days=6)
    if period == "last_week":
        s = week_start(d) - timedelta(days=7)
        return s, s + timedelta(days=6)
    if period == "this_month":
        return month_start(d), month_end(d)
    if period == "last_month":
        prev = month_start(d) - timedelta(days=1)
        return month_start(prev), month_end(prev)
    if period == "last_30_days":
        return d - timedelta(days=29), d
    if period == "this_year":
        return date(d.year, 1, 1), date(d.year, 12, 31)
    if period == "all_time":
        return date(2000, 1, 1), date(2100, 12, 31)
    raise ValueError(f"Unknown period '{period}'. Use one of: {', '.join(PERIODS)}")
