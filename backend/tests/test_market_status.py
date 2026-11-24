"""TZ section 6 scenarios (A1-A6, B1-B6), the 7.3 example, priorities and boundaries. Times are fixed."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app.services.market_status import StatusEvent, compute_status


def local(utc_offset: int, day: str, hm: str) -> datetime:
    """Aware UTC datetime for a wall-clock time in UTC+utc_offset."""
    naive = datetime.fromisoformat(f"{day}T{hm}:00")
    return (naive - timedelta(hours=utc_offset)).replace(tzinfo=timezone.utc)


def high(currency: str, utc_offset: int, day: str, hm: str) -> StatusEvent:
    when = local(utc_offset, day, hm).replace(tzinfo=None)
    return StatusEvent(impact="HIGH", currency=currency, datetime_utc=when)


def holiday(currency: str, day: str) -> StatusEvent:
    d = date.fromisoformat(day)
    return StatusEvent(impact="HOLIDAY", currency=currency, datetime_utc=datetime(d.year, d.month, d.day), event_date=d)


MON, SAT, SUN = "2026-01-05", "2026-01-03", "2026-01-04"


def default_status(now, events=(), utc_offset=3):
    return compute_status(
        now=now,
        utc_offset=utc_offset,
        custom_logic_active=False,
        trading_from=None,
        trading_to=None,
        instruments=[],
        events=list(events),
    )


def custom_status(now, events=(), instruments=(), utc_offset=3, trading_from="10:00", trading_to="18:00"):
    return compute_status(
        now=now,
        utc_offset=utc_offset,
        custom_logic_active=True,
        trading_from=trading_from,
        trading_to=trading_to,
        instruments=list(instruments),
        events=list(events),
    )


def check(status, text, color):
    assert (status.definition.text, status.definition.color) == (text, color)


# ---- Scenario A: default logic ----------------------------------------------------------------


def test_a1_tradable():
    check(default_status(local(3, MON, "11:30")), "Market — Tradable", "green")


def test_a2_low_liquidity():
    check(default_status(local(3, MON, "19:30")), "Market — Not Tradable (Low liquidity)", "red")


def test_a3_news_soon():
    status = default_status(local(3, MON, "10:20"), [high("GBP", 3, MON, "10:45")])
    check(status, "Market — Not Tradable (News soon)", "red")


def test_a4_news_now():
    status = default_status(local(3, MON, "14:00"), [high("USD", 3, MON, "14:00")])
    check(status, "Market — Not Tradable (News)", "red")


@pytest.mark.parametrize("currency", ["USD", "EUR"])
def test_a5_bank_holiday_inside_window(currency):
    check(default_status(local(3, MON, "12:10"), [holiday(currency, MON)]), "Market — Caution (Bank Holiday)", "orange")


def test_a6_weekend():
    for day in (SAT, SUN):
        check(default_status(local(3, day, "12:00")), "Market closed (weekend)", "red")


# ---- Scenario B: custom logic ------------------------------------------------------------------


def test_b1_outside_session_hides_news_and_holiday():
    events = [high("USD", 3, MON, "19:40"), holiday("USD", MON)]
    check(custom_status(local(3, MON, "19:30"), events), "Market — Not your trading session", "red")


def test_b2_news_soon_for_selected_currency():
    status = custom_status(local(3, MON, "11:31"), [high("USD", 3, MON, "12:00")], instruments=["EUR/USD"])
    check(status, "Market — Not Tradable (News soon)", "red")


def test_b3_news_now_for_selected_currency():
    status = custom_status(local(3, MON, "16:00"), [high("USD", 3, MON, "16:00")], instruments=["GBP/USD"])
    check(status, "Market — Not Tradable (News)", "red")


def test_b4_bank_holiday_for_selected_currency():
    status = custom_status(local(3, MON, "10:41"), [holiday("USD", MON)], instruments=["XAU/USD"])
    check(status, "Market — Caution (Bank Holiday)", "orange")


def test_b5_tradable():
    check(custom_status(local(3, MON, "15:12"), instruments=["US100"]), "Market — Tradable", "green")


def test_b6_weekend():
    check(custom_status(local(3, SAT, "12:00"), instruments=["US100"]), "Market closed (weekend)", "red")


# ---- 7.3 and priorities ------------------------------------------------------------------------


def test_7_3_sunday_beats_news_soon():
    status = default_status(local(3, SUN, "12:00"), [high("USD", 3, SUN, "12:20")])
    check(status, "Market closed (weekend)", "red")


def test_news_beats_news_soon_and_holiday():
    events = [high("USD", 3, MON, "12:00"), high("USD", 3, MON, "12:20"), holiday("USD", MON)]
    check(default_status(local(3, MON, "12:01"), events), "Market — Not Tradable (News)", "red")


def test_news_soon_beats_holiday():
    events = [high("USD", 3, MON, "12:20"), holiday("USD", MON)]
    check(default_status(local(3, MON, "12:00"), events), "Market — Not Tradable (News soon)", "red")


def test_default_logic_shows_news_outside_window():
    # Priorities 2 and 3 of the default logic have no time condition.
    status = default_status(local(3, MON, "19:30"), [high("USD", 3, MON, "19:40")])
    check(status, "Market — Not Tradable (News soon)", "red")


def test_default_logic_holiday_outside_window_is_low_liquidity():
    check(default_status(local(3, MON, "19:30"), [holiday("USD", MON)]), "Market — Not Tradable (Low liquidity)", "red")


def test_default_logic_holiday_only_usd_and_eur():
    check(default_status(local(3, MON, "12:10"), [holiday("JPY", MON)]), "Market — Tradable", "green")


def test_custom_logic_news_outside_session_is_hidden():
    check(custom_status(local(3, MON, "19:00"), [high("USD", 3, MON, "19:10")]), "Market — Not your trading session", "red")


def test_custom_logic_ignores_other_currencies():
    status = custom_status(local(3, MON, "14:00"), [high("EUR", 3, MON, "14:00")], instruments=["XAU/USD"])
    check(status, "Market — Tradable", "green")


def test_custom_logic_without_instruments_takes_all_currencies():
    status = custom_status(local(3, MON, "14:00"), [high("NZD", 3, MON, "14:00")])
    check(status, "Market — Not Tradable (News)", "red")


def test_custom_logic_holiday_by_selected_currency_only():
    check(custom_status(local(3, MON, "12:00"), [holiday("EUR", MON)], instruments=["XAU/USD"]), "Market — Tradable", "green")


# ---- Boundaries --------------------------------------------------------------------------------


def test_news_window_boundaries():
    event = high("USD", 3, MON, "14:00")
    start = local(3, MON, "14:00")
    check(default_status(start - timedelta(seconds=1), [event]), "Market — Not Tradable (News soon)", "red")
    check(default_status(start, [event]), "Market — Not Tradable (News)", "red")
    check(default_status(start + timedelta(minutes=5), [event]), "Market — Not Tradable (News)", "red")
    check(default_status(start + timedelta(minutes=5, seconds=1), [event]), "Market — Tradable", "green")


def test_news_soon_window_boundaries():
    event = high("USD", 3, MON, "14:00")
    start = local(3, MON, "14:00")
    check(default_status(start - timedelta(minutes=30), [event]), "Market — Not Tradable (News soon)", "red")
    check(default_status(start - timedelta(minutes=30, seconds=1), [event]), "Market — Tradable", "green")


def test_default_window_is_half_open():
    check(default_status(local(3, MON, "10:00")), "Market — Tradable", "green")
    check(default_status(local(3, MON, "09:59")), "Market — Not Tradable (Low liquidity)", "red")
    check(default_status(local(3, MON, "17:59")), "Market — Tradable", "green")
    check(default_status(local(3, MON, "18:00")), "Market — Not Tradable (Low liquidity)", "red")


def test_custom_session_is_half_open():
    check(custom_status(local(3, MON, "18:00")), "Market — Not your trading session", "red")
    check(custom_status(local(3, MON, "17:59")), "Market — Tradable", "green")


def test_session_across_midnight():
    kwargs = {"trading_from": "22:00", "trading_to": "06:00"}
    check(custom_status(local(3, MON, "23:00"), **kwargs), "Market — Tradable", "green")
    check(custom_status(local(3, MON, "05:59"), **kwargs), "Market — Tradable", "green")
    check(custom_status(local(3, MON, "06:00"), **kwargs), "Market — Not your trading session", "red")
    check(custom_status(local(3, MON, "12:00"), **kwargs), "Market — Not your trading session", "red")


# ---- Time zones (owner decisions 3 and 5) -------------------------------------------------------


def test_default_window_is_absolute_utc_plus_3():
    # Figma frame 203:1663: UTC+2, 09:41 local is 10:41 in UTC+3, indicator is green.
    check(default_status(local(2, MON, "09:41"), utc_offset=2), "Market — Tradable", "green")
    # 10:41 local at UTC+2 is 11:41 in UTC+3, still inside; 17:30 local at UTC+2 is 18:30 in UTC+3, outside.
    check(default_status(local(2, MON, "17:30"), utc_offset=2), "Market — Not Tradable (Low liquidity)", "red")


def test_custom_session_is_read_in_selected_utc():
    status = custom_status(local(-5, MON, "11:00"), utc_offset=-5, trading_from="10:00", trading_to="18:00")
    check(status, "Market — Tradable", "green")
    assert status.session.utc_offset == -5 and not status.session.is_default


def test_custom_without_session_uses_default_window():
    status = compute_status(
        now=local(3, MON, "11:00"),
        utc_offset=3,
        custom_logic_active=True,
        trading_from=None,
        trading_to=None,
        instruments=[],
        events=[],
    )
    check(status, "Market — Tradable", "green")
    assert status.session.is_default and (status.session.from_, status.session.to) == ("10:00", "18:00")


def test_weekend_follows_calendar_day_of_selected_utc():
    instant = datetime(2026, 1, 5, 3, 0, tzinfo=timezone.utc)  # Monday 03:00 UTC
    check(default_status(instant, utc_offset=0), "Market — Not Tradable (Low liquidity)", "red")
    check(default_status(instant, utc_offset=-4), "Market closed (weekend)", "red")  # Sunday 23:00
    check(default_status(instant, utc_offset=10), "Market — Not Tradable (Low liquidity)", "red")


def test_weekend_beats_user_session():
    check(custom_status(local(3, SAT, "12:00"), trading_from="00:00", trading_to="23:59"), "Market closed (weekend)", "red")


def test_holiday_is_compared_by_date_in_selected_utc():
    event = holiday("USD", MON)
    now = datetime(2026, 1, 5, 10, 0, tzinfo=timezone.utc)  # Monday 10:00 UTC = 13:00 in UTC+3
    check(default_status(now, [event], utc_offset=0), "Market — Caution (Bank Holiday)", "orange")
    # At UTC-5 it is still Monday (05:00), but the holiday of Tuesday does not match.
    check(default_status(now, [holiday("USD", "2026-01-06")], utc_offset=-5), "Market — Tradable", "green")
