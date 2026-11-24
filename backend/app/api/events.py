from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.economic_event import EconomicEventsResponse
from app.services.events_service import get_events

router = APIRouter()


@router.get("/", response_model=EconomicEventsResponse, summary="List High Impact economic events")
def list_events(
    from_: Optional[datetime] = Query(None, alias="from"),
    to: Optional[datetime] = Query(None),
    currency: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    currencies = [item.strip().upper() for item in currency.split(",") if item.strip()] if currency else None
    return {"events": get_events(db, from_, to, currencies, limit)}
