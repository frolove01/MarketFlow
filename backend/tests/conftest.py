"""Test environment: temporary SQLite database, never backend/.env."""
import os
import tempfile
from pathlib import Path

_tmp_dir = tempfile.mkdtemp(prefix="marketflow-tests-")

# Must be set before app.config is imported.
os.environ["MARKETFLOW_ENV_FILE"] = os.devnull
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_dir) / 'test.db'}"
os.environ["TELEGRAM_BOT_TOKEN"] = "123456:TEST-TOKEN"
os.environ["TELEGRAM_WEBHOOK_SECRET"] = ""
os.environ["TELEGRAM_WEBAPP_URL"] = "https://example.test"

import pytest  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import economic_event, user_settings  # noqa: E402,F401


@pytest.fixture()
def db():
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
