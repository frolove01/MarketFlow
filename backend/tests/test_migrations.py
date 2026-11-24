"""Alembic: fresh database, and the existing production schema (created before Alembic)."""
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic import command
from alembic.config import Config

BACKEND_DIR = Path(__file__).resolve().parents[1]

# Schema as create_all produced it before this change (without news_window on the oldest databases).
LEGACY_DDL = [
    """CREATE TABLE economic_events (
        id INTEGER PRIMARY KEY, title VARCHAR(256) NOT NULL, currency VARCHAR(8) NOT NULL,
        impact VARCHAR(32) NOT NULL, source VARCHAR(128) NOT NULL, source_event_id VARCHAR(128),
        event_hash VARCHAR(128) NOT NULL, datetime_utc DATETIME NOT NULL, event_date DATETIME,
        event_time VARCHAR(16), event_url VARCHAR(512), actual VARCHAR(64), forecast VARCHAR(64),
        previous VARCHAR(64), is_all_day BOOLEAN, created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)""",
    "CREATE UNIQUE INDEX ix_economic_events_event_hash ON economic_events (event_hash)",
    "CREATE INDEX ix_economic_events_id ON economic_events (id)",
    """CREATE TABLE user_settings (
        id INTEGER PRIMARY KEY, telegram_id INTEGER NOT NULL, username VARCHAR(128), first_name VARCHAR(128),
        utc_offset INTEGER NOT NULL, impacts VARCHAR(128) NOT NULL, currencies VARCHAR(256) NOT NULL,
        created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)""",
    "CREATE UNIQUE INDEX ix_user_settings_telegram_id ON user_settings (telegram_id)",
    "CREATE INDEX ix_user_settings_id ON user_settings (id)",
]


def alembic_config(url: str) -> Config:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    config.attributes["url"] = url
    return config


def columns(engine, table):
    return {column["name"]: column for column in sa.inspect(engine).get_columns(table)}


def test_upgrade_on_empty_database(tmp_path):
    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    command.upgrade(alembic_config(url), "head")
    engine = sa.create_engine(url)

    user_columns = columns(engine, "user_settings")
    assert {
        "trading_from", "trading_to", "instruments", "news_notifications", "custom_logic_active", "impacts", "news_window",
    } <= set(user_columns)
    indexes = {index["name"] for index in sa.inspect(engine).get_indexes("economic_events")}
    assert "ix_economic_events_datetime_utc" in indexes


def test_upgrade_keeps_data_of_existing_database(tmp_path):
    """The Render database already has the tables; the migration must keep rows and add the new columns."""
    url = f"sqlite:///{tmp_path / 'legacy.db'}"
    engine = sa.create_engine(url)
    with engine.begin() as connection:
        for statement in LEGACY_DDL:
            connection.execute(sa.text(statement))
        connection.execute(
            sa.text(
                "INSERT INTO user_settings (telegram_id, utc_offset, impacts, currencies, created_at, updated_at) "
                "VALUES (7000000001, 5, 'HIGH,LOW', 'USD,EUR', '2026-01-01', '2026-01-01')"
            )
        )

    command.upgrade(alembic_config(url), "head")

    with engine.connect() as connection:
        row = connection.execute(
            sa.text(
                "SELECT telegram_id, utc_offset, impacts, currencies, news_window, instruments, news_notifications, "
                "custom_logic_active, trading_from FROM user_settings"
            )
        ).one()
    assert tuple(row) == (7000000001, 5, "HIGH,LOW", "USD,EUR", "48H", "", 0, 0, None)


def test_upgrade_is_repeatable(tmp_path):
    url = f"sqlite:///{tmp_path / 'twice.db'}"
    config = alembic_config(url)
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    command.downgrade(config, "0001")
    command.upgrade(config, "head")
    assert "custom_logic_active" in columns(sa.create_engine(url), "user_settings")
