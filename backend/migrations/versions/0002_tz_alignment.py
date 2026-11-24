"""TZ alignment: BIGINT telegram_id, trading session, instruments, notifications, custom logic flag.

Idempotent and non-destructive: nothing is dropped, `impacts` and `news_window` stay.

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

NEW_COLUMNS = [
    ("trading_from", sa.Column("trading_from", sa.String(5), nullable=True)),
    ("trading_to", sa.Column("trading_to", sa.String(5), nullable=True)),
    ("instruments", sa.Column("instruments", sa.String(256), nullable=False, server_default="")),
    ("news_notifications", sa.Column("news_notifications", sa.Boolean(), nullable=False, server_default=sa.false())),
    ("custom_logic_active", sa.Column("custom_logic_active", sa.Boolean(), nullable=False, server_default=sa.false())),
]


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    existing = {column["name"] for column in inspector.get_columns("user_settings")}

    # telegram_id: Integer (32 bit) to BigInteger. On PostgreSQL this is ALTER COLUMN ... TYPE BIGINT.
    with op.batch_alter_table("user_settings") as batch:
        batch.alter_column("telegram_id", existing_type=sa.Integer(), type_=sa.BigInteger(), existing_nullable=False)
        for name, column in NEW_COLUMNS:
            if name not in existing:
                batch.add_column(column)

    indexes = {index["name"] for index in inspector.get_indexes("economic_events")}
    if "ix_economic_events_datetime_utc" not in indexes:
        op.create_index("ix_economic_events_datetime_utc", "economic_events", ["datetime_utc"])


def downgrade() -> None:
    op.drop_index("ix_economic_events_datetime_utc", table_name="economic_events")
    with op.batch_alter_table("user_settings") as batch:
        for name, _ in NEW_COLUMNS:
            batch.drop_column(name)
    # telegram_id stays BIGINT: narrowing it back could fail for real Telegram ids.
