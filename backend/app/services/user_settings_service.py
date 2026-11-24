from sqlalchemy.orm import Session

from app.models.user_settings import UserSettings
from app.schemas.user_settings import TelegramUser, UserSettingsRead, UserSettingsUpdate
from app.services.reference import normalize_instruments


def stored_instruments(settings: UserSettings) -> list[str]:
    return [item for item in (settings.instruments or "").split(",") if item]


def serialize_settings(settings: UserSettings) -> UserSettingsRead:
    return UserSettingsRead(
        telegram_id=settings.telegram_id,
        username=settings.username,
        first_name=settings.first_name,
        utc_offset=settings.utc_offset,
        trading_from=settings.trading_from,
        trading_to=settings.trading_to,
        instruments=stored_instruments(settings),
        news_notifications=bool(settings.news_notifications),
        custom_logic_active=bool(settings.custom_logic_active),
        created_at=settings.created_at,
        updated_at=settings.updated_at,
    )


def get_or_create_settings(db: Session, user: TelegramUser) -> UserSettings:
    settings = db.query(UserSettings).filter(UserSettings.telegram_id == user.id).first()
    if settings is None:
        settings = UserSettings(telegram_id=user.id, username=user.username, first_name=user.first_name)
        db.add(settings)
        db.commit()
        db.refresh(settings)
        return settings

    # Write only when the profile changed: reads must not touch the database every time.
    if settings.username != user.username or settings.first_name != user.first_name:
        settings.username = user.username
        settings.first_name = user.first_name
        db.commit()
        db.refresh(settings)
    return settings


def apply_settings_update(settings: UserSettings, update: UserSettingsUpdate) -> bool:
    """Apply the Settings screen save. Switches on custom logic only if a value really changed (TZ 4.1, 4.7)."""
    sent = update.model_fields_set
    changed = False

    if "utc_offset" in sent and update.utc_offset != settings.utc_offset:
        settings.utc_offset = update.utc_offset
        changed = True

    if "trading_from" in sent and (
        update.trading_from != settings.trading_from or update.trading_to != settings.trading_to
    ):
        settings.trading_from = update.trading_from
        settings.trading_to = update.trading_to
        changed = True

    if "instruments" in sent:
        instruments = normalize_instruments(update.instruments or [])
        if instruments != stored_instruments(settings):
            settings.instruments = ",".join(instruments)
            changed = True

    if "news_notifications" in sent and update.news_notifications != bool(settings.news_notifications):
        settings.news_notifications = update.news_notifications
        changed = True

    if changed:
        settings.custom_logic_active = True
    return changed
