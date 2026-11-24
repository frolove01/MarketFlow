from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Integer, String, false

from app.database import Base


class UserSettings(Base):
    __tablename__ = "user_settings"

    id = Column(Integer, primary_key=True, index=True)
    # Telegram user ids exceed 32 bits.
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(128), nullable=True)
    first_name = Column(String(128), nullable=True)
    utc_offset = Column(Integer, nullable=False, default=3)
    # Legacy columns: kept to avoid a destructive migration, not exposed by the API (owner decision 4).
    impacts = Column(String(128), nullable=False, default="HIGH")
    currencies = Column(String(256), nullable=False, default="")
    news_window = Column(String(32), nullable=False, default="48H")
    # Your Trading Session, "HH:MM" in the selected UTC; both null when not set.
    trading_from = Column(String(5), nullable=True)
    trading_to = Column(String(5), nullable=True)
    # Comma-separated instrument ids, same storage format as `currencies`.
    instruments = Column(String(256), nullable=False, default="", server_default="")
    news_notifications = Column(Boolean, nullable=False, default=False, server_default=false())
    # Switched on by the first real change in Settings and never switched off (TZ 4.1, 5.3.1).
    custom_logic_active = Column(Boolean, nullable=False, default=False, server_default=false())
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
