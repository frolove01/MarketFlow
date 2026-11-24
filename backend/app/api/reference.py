from fastapi import APIRouter

from app.services.reference import (
    DEFAULT_SESSION_FROM,
    DEFAULT_SESSION_TO,
    DEFAULT_SESSION_UTC_OFFSET,
    INSTRUMENT_GROUPS,
    TIMEZONES,
)

router = APIRouter()


@router.get("/", summary="Time zones and instruments")
def read_reference() -> dict:
    return {
        "timezones": [{"offset": offset, "label": label} for offset, label in TIMEZONES],
        "instrument_groups": [
            {
                "name": group,
                "instruments": [{"id": instrument_id, "currencies": list(currencies)} for instrument_id, currencies in items],
            }
            for group, items in INSTRUMENT_GROUPS
        ],
        "default_session": {
            "from": DEFAULT_SESSION_FROM,
            "to": DEFAULT_SESSION_TO,
            "utc_offset": DEFAULT_SESSION_UTC_OFFSET,
        },
    }
