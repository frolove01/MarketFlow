from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.events import router as events_router
from app.api.health import router as health_router
from app.api.me import router as me_router
from app.api.reference import router as reference_router
from app.api.status import router as status_router
from app.api.telegram import router as telegram_router
from app.config import settings

app = FastAPI(title="Trader Mini Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# The schema is managed by Alembic (`alembic upgrade head`), the app does not create tables.
app.include_router(health_router, prefix="/health", tags=["health"])
app.include_router(events_router, prefix="/api/v1/events", tags=["events"])
app.include_router(me_router, prefix="/api/v1/me", tags=["me"])
app.include_router(status_router, prefix="/api/v1/status", tags=["status"])
app.include_router(reference_router, prefix="/api/v1/reference", tags=["reference"])
app.include_router(telegram_router, prefix="/api/v1/telegram", tags=["telegram"])
