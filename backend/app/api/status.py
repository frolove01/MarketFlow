import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.user_settings import StatusRead, UserSettingsUpdate
from app.services.clock import get_now
from app.services.reference import DEFAULT_SESSION_UTC_OFFSET
from app.services.status_service import build_status

router = APIRouter()


@router.get("/", response_model=StatusRead, summary="Market status without a Telegram user")
def read_status(
    utc_offset: int = Query(DEFAULT_SESSION_UTC_OFFSET),
    custom_logic_active: bool = Query(False),
    trading_from: str | None = Query(None),
    trading_to: str | None = Query(None),
    instruments: str | None = Query(None, description="Comma-separated instrument ids"),
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
):
    """Stateless status. Without `custom_logic_active=true` it is the default logic; the other parameters
    let a client without Telegram authorization (development in a browser) see the custom logic too."""
    fields: dict = {"utc_offset": utc_offset}
    if trading_from is not None or trading_to is not None:
        fields.update(trading_from=trading_from, trading_to=trading_to)
    if instruments is not None:
        fields["instruments"] = [item.strip() for item in instruments.split(",") if item.strip()]

    # The same validation as the Settings save.
    try:
        checked = UserSettingsUpdate(**fields)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=json.loads(exc.json(include_url=False))) from exc

    return build_status(
        db,
        now=now,
        utc_offset=utc_offset,
        custom_logic_active=custom_logic_active,
        trading_from=checked.trading_from,
        trading_to=checked.trading_to,
        instruments=checked.instruments or [],
    )
