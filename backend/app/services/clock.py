from datetime import UTC, datetime


def get_now() -> datetime:
    """Current UTC time; a FastAPI dependency so tests can fix the clock."""
    return datetime.now(UTC)
