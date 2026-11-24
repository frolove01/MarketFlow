"""Baseline: the schema that create_all and ensure_user_settings_columns produced before Alembic.

Idempotent: on the existing Render database the tables are already there, only a missing
`news_window` column (old ensure_user_settings_columns) is added.

Revision ID: 0001
Revises:
"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    if "economic_events" not in tables:
        op.create_table(
            "economic_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("title", sa.String(256), nullable=False),
            sa.Column("currency", sa.String(8), nullable=False),
            sa.Column("impact", sa.String(32), nullable=False),
            sa.Column("source", sa.String(128), nullable=False),
            sa.Column("source_event_id", sa.String(128), nullable=True),
            sa.Column("event_hash", sa.String(128), nullable=False),
            sa.Column("datetime_utc", sa.DateTime(), nullable=False),
            sa.Column("event_date", sa.DateTime(), nullable=True),
            sa.Column("event_time", sa.String(16), nullable=True),
            sa.Column("event_url", sa.String(512), nullable=True),
            sa.Column("actual", sa.String(64), nullable=True),
            sa.Column("forecast", sa.String(64), nullable=True),
            sa.Column("previous", sa.String(64), nullable=True),
            sa.Column("is_all_day", sa.Boolean(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_economic_events_id", "economic_events", ["id"])
        op.create_index("ix_economic_events_event_hash", "economic_events", ["event_hash"], unique=True)

    if "user_settings" not in tables:
        op.create_table(
            "user_settings",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("telegram_id", sa.Integer(), nullable=False),
            sa.Column("username", sa.String(128), nullable=True),
            sa.Column("first_name", sa.String(128), nullable=True),
            sa.Column("utc_offset", sa.Integer(), nullable=False),
            sa.Column("impacts", sa.String(128), nullable=False),
            sa.Column("currencies", sa.String(256), nullable=False),
            sa.Column("news_window", sa.String(32), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
        )
        op.create_index("ix_user_settings_id", "user_settings", ["id"])
        op.create_index("ix_user_settings_telegram_id", "user_settings", ["telegram_id"], unique=True)
    elif "news_window" not in {column["name"] for column in inspector.get_columns("user_settings")}:
        op.add_column(
            "user_settings",
            sa.Column("news_window", sa.String(32), nullable=False, server_default="48H"),
        )


def downgrade() -> None:
    op.drop_table("user_settings")
    op.drop_table("economic_events")
