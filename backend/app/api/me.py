from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.economic_event import EconomicEventsResponse
from app.schemas.user_settings import (
    StatusRead,
    TelegramUser,
    UserSettingsRead,
    UserSettingsUpdate,
    UtcUpdate,
)
from app.services.clock import get_now
from app.services.events_service import get_events
from app.services.reference import currencies_for_instruments
from app.services.status_service import build_status
from app.services.telegram_auth import get_current_telegram_user
from app.services.user_settings_service import (
    apply_settings_update,
    get_or_create_settings,
    serialize_settings,
    stored_instruments,
)

router = APIRouter()


@router.get("/settings", response_model=UserSettingsRead, summary="Get current Telegram user settings")
def read_settings(
    db: Session = Depends(get_db),
    user: TelegramUser = Depends(get_current_telegram_user),
):
    return serialize_settings(get_or_create_settings(db, user))


@router.put("/settings", response_model=UserSettingsRead, summary="Save the Settings screen")
def update_settings(
    payload: UserSettingsUpdate,
    db: Session = Depends(get_db),
    user: TelegramUser = Depends(get_current_telegram_user),
):
    settings = get_or_create_settings(db, user)
    if apply_settings_update(settings, payload):
        db.commit()
        db.refresh(settings)
    return serialize_settings(settings)


@router.put("/utc", response_model=UserSettingsRead, summary="Change UTC on the main screen")
def update_utc(
    payload: UtcUpdate,
    db: Session = Depends(get_db),
    user: TelegramUser = Depends(get_current_telegram_user),
):
    # Does not switch to custom logic (TZ 5.1).
    settings = get_or_create_settings(db, user)
    if settings.utc_offset != payload.utc_offset:
        settings.utc_offset = payload.utc_offset
        db.commit()
        db.refresh(settings)
    return serialize_settings(settings)


@router.get("/status", response_model=StatusRead, summary="Market status for the current user")
def read_status(
    db: Session = Depends(get_db),
    user: TelegramUser = Depends(get_current_telegram_user),
    now: datetime = Depends(get_now),
):
    settings = get_or_create_settings(db, user)
    return build_status(
        db,
        now=now,
        utc_offset=settings.utc_offset,
        custom_logic_active=bool(settings.custom_logic_active),
        trading_from=settings.trading_from,
        trading_to=settings.trading_to,
        instruments=stored_instruments(settings),
    )


@router.get("/events", response_model=EconomicEventsResponse, summary="High Impact events for the user's instruments")
def read_events(
    from_: Optional[datetime] = Query(None, alias="from"),
    to: Optional[datetime] = Query(None),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db),
    user: TelegramUser = Depends(get_current_telegram_user),
    now: datetime = Depends(get_now),
):
    settings = get_or_create_settings(db, user)
    start = from_ or now
    end = to or start + timedelta(hours=48)  # default news window, owner decision 4
    currencies = currencies_for_instruments(stored_instruments(settings))
    return {"events": get_events(db, start, end, currencies, limit)}
