from datetime import datetime, time, timedelta, timezone
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.economic_event import EconomicEvent
from app.services.market_status import HIGH, HOLIDAY, NEWS_NOW_WINDOW, NEWS_SOON_WINDOW, StatusEvent


def to_naive_utc(value: datetime) -> datetime:
    """Events are stored as naive UTC; query parameters may carry a timezone."""
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def get_events(
    db: Session,
    from_: Optional[datetime] = None,
    to: Optional[datetime] = None,
    currency: Optional[list[str]] = None,
    limit: int = 20,
):
    """High Impact events only: Bank Holiday is used for the status and never listed (owner decision 3)."""
    query = db.query(EconomicEvent).filter(EconomicEvent.impact == HIGH)

    if from_ is not None:
        query = query.filter(EconomicEvent.datetime_utc >= to_naive_utc(from_))
    if to is not None:
        query = query.filter(EconomicEvent.datetime_utc <= to_naive_utc(to))
    if currency:
        query = query.filter(EconomicEvent.currency.in_(currency))

    return query.order_by(EconomicEvent.datetime_utc.asc()).limit(limit).all()


def load_status_events(db: Session, now: datetime, utc_offset: int) -> list[StatusEvent]:
    """Only the events that can influence the status at `now`: News, News soon and today's Bank Holidays."""
    now_naive = to_naive_utc(now) if now.tzinfo else now

    news = (
        db.query(EconomicEvent)
        .filter(
            EconomicEvent.impact == HIGH,
            # All Day / Tentative events have no release time: they cannot open a News window.
            EconomicEvent.is_all_day.is_not(True),
            EconomicEvent.datetime_utc >= now_naive - NEWS_NOW_WINDOW,
            EconomicEvent.datetime_utc <= now_naive + NEWS_SOON_WINDOW,
        )
        .all()
    )

    today = (now_naive + timedelta(hours=utc_offset)).date()
    day_start = datetime.combine(today, time.min)
    day_end = day_start + timedelta(days=1)
    holiday_date = func.coalesce(EconomicEvent.event_date, EconomicEvent.datetime_utc)
    holidays = (
        db.query(EconomicEvent)
        .filter(EconomicEvent.impact == HOLIDAY, holiday_date >= day_start, holiday_date < day_end)
        .all()
    )

    return [
        StatusEvent(
            impact=event.impact,
            currency=event.currency,
            datetime_utc=event.datetime_utc,
            event_date=event.event_date.date() if event.event_date else None,
        )
        for event in [*news, *holidays]
    ]
