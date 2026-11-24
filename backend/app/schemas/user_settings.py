from datetime import UTC, datetime
from typing import Optional

from pydantic import BaseModel, field_serializer, field_validator, model_validator

from app.services.market_status import parse_hm
from app.services.reference import INSTRUMENT_CURRENCIES, VALID_UTC_OFFSETS


class TelegramUser(BaseModel):
    id: int
    username: Optional[str] = None
    first_name: Optional[str] = None


def validate_utc_offset(value: int) -> int:
    if value not in VALID_UTC_OFFSETS:
        raise ValueError("utc_offset must be one of the supported time zones (see /api/v1/reference)")
    return value


class UtcUpdate(BaseModel):
    utc_offset: int

    _check_utc = field_validator("utc_offset")(validate_utc_offset)


class UserSettingsUpdate(BaseModel):
    """Settings screen save. Only the fields that are sent are considered (model_fields_set)."""

    utc_offset: Optional[int] = None
    trading_from: Optional[str] = None
    trading_to: Optional[str] = None
    instruments: Optional[list[str]] = None
    news_notifications: Optional[bool] = None

    @field_validator("utc_offset")
    @classmethod
    def check_utc_offset(cls, value: Optional[int]) -> Optional[int]:
        return value if value is None else validate_utc_offset(value)

    @field_validator("instruments")
    @classmethod
    def check_instruments(cls, value: Optional[list[str]]) -> Optional[list[str]]:
        if value is None:
            raise ValueError("instruments must be a list")
        unknown = sorted(set(value) - set(INSTRUMENT_CURRENCIES))
        if unknown:
            raise ValueError(f"Unsupported instruments: {', '.join(unknown)}")
        return value

    @model_validator(mode="after")
    def check_fields(self) -> "UserSettingsUpdate":
        sent = self.model_fields_set
        for name in ("utc_offset", "instruments", "news_notifications"):
            if name in sent and getattr(self, name) is None:
                raise ValueError(f"{name} must not be null")

        if ("trading_from" in sent) != ("trading_to" in sent):
            raise ValueError("trading_from and trading_to must be sent together")

        if "trading_from" in sent:
            if (self.trading_from is None) != (self.trading_to is None):
                raise ValueError("trading_from and trading_to must both be set or both be null")
            if self.trading_from is not None:
                from_minute, to_minute = parse_hm(self.trading_from), parse_hm(self.trading_to)
                if from_minute is None or to_minute is None:
                    raise ValueError("trading_from and trading_to must be HH:MM (24h)")
                if from_minute == to_minute:
                    raise ValueError("trading_from and trading_to must differ")
        return self


class UserSettingsRead(BaseModel):
    telegram_id: int
    username: Optional[str] = None
    first_name: Optional[str] = None
    utc_offset: int
    trading_from: Optional[str] = None
    trading_to: Optional[str] = None
    instruments: list[str]
    news_notifications: bool
    custom_logic_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    @field_serializer("created_at", "updated_at", when_used="json")
    def serialize_utc_datetime(self, value: Optional[datetime]) -> Optional[str]:
        if value is None:
            return None

        if value.tzinfo is None:
            value = value.replace(tzinfo=UTC)

        return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


class StatusRead(BaseModel):
    text: str
    color: str
    code: str
    utc_offset: int
    custom_logic_active: bool
    session: dict
    server_time: str
