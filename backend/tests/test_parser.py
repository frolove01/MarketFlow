"""Parser: Bank Holiday recognition on the fixture, embedded JSON path and safe pruning."""
import json
from datetime import datetime, timezone
from pathlib import Path

from app.models.economic_event import EconomicEvent
from app.parser.forexfactory import parse_calendar_html
from app.parser.normalize import ParsedEvent, make_event_hash
from app.parser.upsert import upsert_events

FIXTURE = Path(__file__).parent / "fixtures" / "forexfactory_calendar_sample.html"
LIVE_FIXTURE = Path(__file__).parent / "fixtures" / "forexfactory_embedded_sample.html"
WANTED = {"HIGH", "HOLIDAY"}


def test_fixture_recognises_high_and_holiday_only():
    events = parse_calendar_html(FIXTURE.read_text(encoding="utf-8"), include_impacts=WANTED, current_year=2026)
    assert [(e.title, e.currency, e.impact) for e in events] == [
        ("Core Retail Sales m/m", "USD", "HIGH"),
        ("Unemployment Claims", "USD", "HIGH"),
        ("French Bank Holiday", "EUR", "HOLIDAY"),
    ]
    holiday = events[2]
    assert holiday.is_all_day and holiday.event_date == datetime(2026, 6, 17)


def test_medium_and_low_are_ignored():
    html = """<table><tr class="calendar__row">
      <td class="calendar__date">Tue Jun 16</td><td class="calendar__time">9:00am</td>
      <td class="calendar__currency">GBP</td><td class="calendar__impact"><span title="Medium Impact Expected"></span></td>
      <td class="calendar__event"><a href="/e">Medium thing</a></td></tr></table>"""
    assert parse_calendar_html(html, include_impacts=WANTED, current_year=2026) == []


def embedded_page(items: list[dict]) -> str:
    return f"<script>window.calendarComponentStates[1] = {{ days: {json.dumps([{'events': items}])} }};</script>"


def test_untimed_and_timed_gray_entries_like_the_live_calendar():
    """Shapes seen on the live ForexFactory calendar (2026-11-03): timeMasked rows have a meaningless dateline."""
    clock = int(datetime(2026, 11, 3, 3, 30, tzinfo=timezone.utc).timestamp())
    midnight = int(datetime(2026, 11, 3, tzinfo=timezone.utc).timestamp())
    bogus = int(datetime(2026, 11, 3, 15, 16, tzinfo=timezone.utc).timestamp())
    html = embedded_page(
        [
            {"id": 1, "name": "Cash Rate", "currency": "AUD", "impactName": "high", "impactClass": "icon--ff-impact-red",
             "dateline": clock, "timeLabel": "4:30am", "timeMasked": False},
            {"id": 2, "name": "Congressional Elections", "currency": "USD", "impactName": "high",
             "impactClass": "icon--ff-impact-red", "dateline": bogus, "timeLabel": "All Day", "timeMasked": True},
            {"id": 3, "name": "Bank Holiday", "currency": "JPY", "impactName": "holiday", "impactClass": "icon--ff-impact-gra",
             "dateline": midnight, "timeLabel": "All Day", "timeMasked": True},
            {"id": 4, "name": "Daylight Saving Time Shift", "currency": "USD", "impactName": "holiday",
             "impactClass": "icon--ff-impact-gra", "dateline": clock, "timeLabel": "8:00am", "timeMasked": False},
        ]
    )
    events = {e.title: e for e in parse_calendar_html(html, include_impacts=WANTED)}
    assert set(events) == {"Cash Rate", "Congressional Elections", "Bank Holiday"}  # DST shift is not a holiday
    assert not events["Cash Rate"].is_all_day
    assert events["Congressional Elections"].is_all_day and events["Congressional Elections"].event_time is None
    assert events["Bank Holiday"].event_date == datetime(2026, 11, 3)


def test_live_calendar_fragment():
    """Four real events from the live calendar (captured 2026-11-03), see the fixture header."""
    html = LIVE_FIXTURE.read_text(encoding="utf-8")
    assert "Daylight Saving Time Shift" in html  # the fragment really contains the timed gray entry

    events = {(e.title, e.currency): e for e in parse_calendar_html(html, include_impacts=WANTED)}

    # High with a clock time: dateline is the release time in UTC.
    cash_rate = events[("Cash Rate", "AUD")]
    assert cash_rate.impact == "HIGH" and not cash_rate.is_all_day
    assert cash_rate.datetime_utc == datetime(2026, 11, 3, 3, 30) and cash_rate.event_time == "03:30"

    # High with timeMasked (All Day): kept, but without a time (its dateline 15:16 UTC is not a release time).
    elections = events[("Congressional Elections", "USD")]
    assert elections.impact == "HIGH" and elections.is_all_day and elections.event_time is None

    # Holiday for the whole day: a Bank Holiday dated 2026-11-03.
    holiday = events[("Bank Holiday", "JPY")]
    assert holiday.impact == "HOLIDAY" and holiday.is_all_day and holiday.event_date == datetime(2026, 11, 3)

    # Gray entry with a clock time is not a Bank Holiday.
    assert ("Daylight Saving Time Shift", "USD") not in events
    assert len(events) == 3


def test_embedded_calendar_with_holiday():
    dateline = int(datetime(2026, 6, 17, 12, 30, tzinfo=timezone.utc).timestamp())
    midnight = int(datetime(2026, 6, 18, tzinfo=timezone.utc).timestamp())
    html = embedded_page(
        [
            {"id": 1, "name": "FOMC Meeting Minutes", "currency": "USD", "impactName": "high", "impactClass": "icon--ff-impact-red",
             "dateline": dateline, "timeLabel": "12:30pm"},
            {"id": 2, "name": "Bank Holiday", "currency": "EUR", "impactName": "holiday", "impactClass": "icon--ff-impact-gra",
             "dateline": midnight, "timeLabel": "All Day"},
            {"id": 3, "name": "Some medium event", "currency": "USD", "impactName": "medium", "impactClass": "icon--ff-impact-ora",
             "dateline": dateline, "timeLabel": "12:30pm"},
        ]
    )
    events = parse_calendar_html(html, include_impacts=WANTED)
    assert [(e.title, e.impact) for e in events] == [("FOMC Meeting Minutes", "HIGH"), ("Bank Holiday", "HOLIDAY")]
    assert events[0].datetime_utc == datetime(2026, 6, 17, 12, 30)
    assert events[1].event_date == datetime(2026, 6, 18) and events[1].is_all_day


def parsed(title: str, when: datetime, impact: str = "HIGH", currency: str = "USD") -> ParsedEvent:
    return ParsedEvent(
        source="forexfactory",
        title=title,
        currency=currency,
        impact=impact,
        event_hash=make_event_hash(title, currency, when),
        datetime_utc=when,
        event_date=datetime(when.year, when.month, when.day),
        event_time=when.strftime("%H:%M"),
        is_all_day=False,
    )


def week(day_from: int, count: int) -> list[ParsedEvent]:
    return [parsed(f"Event {day_from}-{i}", datetime(2026, 1, day_from, 10 + i % 8, 0)) for i in range(count)]


def titles(db) -> set[str]:
    return {row.title for row in db.query(EconomicEvent).all()}


def test_prune_removes_vanished_events_of_the_parsed_period_only(db):
    last_week = week(1, 6)
    this_week = week(8, 6)
    next_week = week(15, 6)
    upsert_events(db, last_week + this_week + next_week)

    result = upsert_events(db, this_week[:5], prune_source=True)  # one event of this week disappeared

    assert result.pruned == 1
    assert titles(db) == {e.title for e in last_week + this_week[:5] + next_week}


def test_prune_is_skipped_for_a_suspiciously_small_page(db):
    events = week(8, 6)
    upsert_events(db, events)

    result = upsert_events(db, events[:2], prune_source=True)

    assert result.pruned == 0 and result.prune_skipped_reason
    assert len(titles(db)) == 6


def test_prune_purges_stored_medium_and_low_events(db):
    db.add_all(
        [
            EconomicEvent(title="Old medium", currency="USD", impact="MEDIUM", source="forexfactory", event_hash="m",
                          datetime_utc=datetime(2025, 12, 1, 10, 0)),
            EconomicEvent(title="Old low", currency="USD", impact="LOW", source="forexfactory", event_hash="l",
                          datetime_utc=datetime(2025, 12, 2, 10, 0)),
        ]
    )
    db.commit()
    events = week(8, 6) + [parsed("Bank Holiday", datetime(2026, 1, 9), impact="HOLIDAY", currency="EUR")]

    result = upsert_events(db, events, prune_source=True, keep_impacts=WANTED)

    assert result.purged == 2
    assert {row.impact for row in db.query(EconomicEvent).all()} == WANTED


def test_changed_event_time_replaces_the_old_row(db):
    events = week(8, 6)
    upsert_events(db, events)
    moved = parsed(events[0].title, datetime(2026, 1, 8, 15, 30))

    upsert_events(db, [moved, *events[1:]], prune_source=True)

    rows = db.query(EconomicEvent).all()
    assert len(rows) == 6
    assert sorted(row.datetime_utc for row in rows if row.title == events[0].title) == [datetime(2026, 1, 8, 15, 30)]


def test_duplicate_rows_on_one_page_are_stored_once(db):
    event = week(8, 1)[0]
    result = upsert_events(db, [event, event])
    assert result.created == 1
    assert db.query(EconomicEvent).count() == 1
