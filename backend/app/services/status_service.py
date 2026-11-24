from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.schemas.user_settings import StatusRead
from app.services.events_service import load_status_events
from app.services.market_status import compute_status
from app.services.reference import DEFAULT_SESSION_UTC_OFFSET


def build_status(
    db: Session,
    *,
    now: datetime,
    utc_offset: int = DEFAULT_SESSION_UTC_OFFSET,
    custom_logic_active: bool = False,
    trading_from: str | None = None,
    trading_to: str | None = None,
    instruments: list[str] | None = None,
) -> StatusRead:
    status = compute_status(
        now=now,
        utc_offset=utc_offset,
        custom_logic_active=custom_logic_active,
        trading_from=trading_from,
        trading_to=trading_to,
        instruments=instruments or [],
        events=load_status_events(db, now, utc_offset),
    )
    return StatusRead(
        text=status.definition.text,
        color=status.definition.color,
        code=status.definition.code,
        utc_offset=status.utc_offset,
        custom_logic_active=status.custom_logic_active,
        session={
            "from": status.session.from_,
            "to": status.session.to,
            "utc_offset": status.session.utc_offset,
            "is_default": status.session.is_default,
        },
        server_time=now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
