"""Market status service (TZ sections 5-7). Pure logic, no database access."""
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from app.services.reference import (
    DEFAULT_SESSION_FROM,
    DEFAULT_SESSION_TO,
    DEFAULT_SESSION_UTC_OFFSET,
    currencies_for_instruments,
)

NEWS_NOW_WINDOW = timedelta(minutes=5)
NEWS_SOON_WINDOW = timedelta(minutes=30)
# Bank Holiday in the default logic counts only these currencies (owner decision 7).
DEFAULT_HOLIDAY_CURRENCIES = frozenset({"USD", "EUR"})

HIGH = "HIGH"
HOLIDAY = "HOLIDAY"


@dataclass(frozen=True)
class StatusDefinition:
    code: str
    text: str
    color: str


# Strings are fixed by TZ 7.2.
WEEKEND = StatusDefinition("WEEKEND", "Market closed (weekend)", "red")
NEWS = StatusDefinition("NEWS", "Market — Not Tradable (News)", "red")
NEWS_SOON = StatusDefinition("NEWS_SOON", "Market — Not Tradable (News soon)", "red")
BANK_HOLIDAY = StatusDefinition("BANK_HOLIDAY", "Market — Caution (Bank Holiday)", "orange")
LOW_LIQUIDITY = StatusDefinition("LOW_LIQUIDITY", "Market — Not Tradable (Low liquidity)", "red")
NOT_YOUR_SESSION = StatusDefinition("NOT_YOUR_SESSION", "Market — Not your trading session", "red")
TRADABLE = StatusDefinition("TRADABLE", "Market — Tradable", "green")


@dataclass(frozen=True)
class StatusEvent:
    impact: str
    currency: str
    datetime_utc: datetime  # naive UTC, as stored
    event_date: date | None = None  # calendar date of a Bank Holiday


@dataclass(frozen=True)
class SessionInfo:
    from_: str
    to: str
    utc_offset: int
    is_default: bool


@dataclass(frozen=True)
class MarketStatus:
    definition: StatusDefinition
    utc_offset: int
    custom_logic_active: bool
    session: SessionInfo


def parse_hm(value: str | None) -> int | None:
    """'HH:MM' (24h) to minutes from midnight; None if the value is not valid."""
    if value is None or len(value) != 5 or value[2] != ":":
        return None
    hours, minutes = value[:2], value[3:]
    if not (hours.isdigit() and minutes.isdigit()):
        return None
    hours_int, minutes_int = int(hours), int(minutes)
    if hours_int > 23 or minutes_int > 59:
        return None
    return hours_int * 60 + minutes_int


def in_session(minute_of_day: int, from_minute: int, to_minute: int) -> bool:
    """Session is [from, to); from > to wraps over midnight; from == to is not a valid session."""
    if from_minute == to_minute:
        return False
    if from_minute < to_minute:
        return from_minute <= minute_of_day < to_minute
    return minute_of_day >= from_minute or minute_of_day < to_minute


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _local(now: datetime, utc_offset: int) -> datetime:
    return _as_utc(now) + timedelta(hours=utc_offset)


def compute_status(
    *,
    now: datetime,
    utc_offset: int,
    custom_logic_active: bool,
    trading_from: str | None,
    trading_to: str | None,
    instruments: Sequence[str],
    events: Sequence[StatusEvent],
) -> MarketStatus:
    now_utc = _as_utc(now)
    local_now = _local(now_utc, utc_offset)

    user_from, user_to = parse_hm(trading_from), parse_hm(trading_to)
    has_user_session = custom_logic_active and user_from is not None and user_to is not None and user_from != user_to

    if has_user_session:
        # The user's session is read in the selected UTC.
        session = SessionInfo(trading_from, trading_to, utc_offset, is_default=False)  # type: ignore[arg-type]
        session_clock = local_now
        from_minute, to_minute = user_from, user_to
    else:
        # The default window is absolute, 10:00-18:00 UTC+3 (owner decision 3).
        session = SessionInfo(DEFAULT_SESSION_FROM, DEFAULT_SESSION_TO, DEFAULT_SESSION_UTC_OFFSET, is_default=True)
        session_clock = _local(now_utc, DEFAULT_SESSION_UTC_OFFSET)
        from_minute, to_minute = parse_hm(DEFAULT_SESSION_FROM), parse_hm(DEFAULT_SESSION_TO)

    def result(definition: StatusDefinition) -> MarketStatus:
        return MarketStatus(definition, utc_offset, custom_logic_active, session)

    # 1. Weekend by the calendar day of the selected UTC; beats everything.
    if local_now.weekday() >= 5:
        return result(WEEKEND)

    inside = in_session(session_clock.hour * 60 + session_clock.minute, from_minute, to_minute)

    if custom_logic_active:
        currencies = currencies_for_instruments(list(instruments))
        holiday_currencies = currencies
    else:
        currencies = None  # the default logic does not filter news by currency
        holiday_currencies = DEFAULT_HOLIDAY_CURRENCIES

    def currency_ok(currency: str, allowed) -> bool:
        return allowed is None or currency in allowed

    now_naive = now_utc.replace(tzinfo=None)
    high_events = [e for e in events if e.impact == HIGH and currency_ok(e.currency, currencies)]
    is_news = any(e.datetime_utc <= now_naive <= e.datetime_utc + NEWS_NOW_WINDOW for e in high_events)
    is_news_soon = any(e.datetime_utc - NEWS_SOON_WINDOW <= now_naive < e.datetime_utc for e in high_events)

    # Bank Holiday is a calendar date compared with today's date in the selected UTC (owner decision 5).
    today = local_now.date()
    is_holiday = any(
        e.impact == HOLIDAY
        and (e.event_date or e.datetime_utc.date()) == today
        and currency_ok(e.currency, holiday_currencies)
        for e in events
    )

    if custom_logic_active:
        # Custom logic: outside the session News, News soon and Bank Holiday are hidden (TZ 5.3.3).
        if not inside:
            return result(NOT_YOUR_SESSION)
        if is_news:
            return result(NEWS)
        if is_news_soon:
            return result(NEWS_SOON)
        if is_holiday:
            return result(BANK_HOLIDAY)
        return result(TRADABLE)

    if is_news:
        return result(NEWS)
    if is_news_soon:
        return result(NEWS_SOON)
    if is_holiday and inside:
        return result(BANK_HOLIDAY)
    if not inside:
        return result(LOW_LIQUIDITY)
    return result(TRADABLE)
