import os

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Trader Mini Backend"
    database_url: str = "sqlite:///./backend.db"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    environment: str = "development"
    telegram_bot_token: str = ""
    telegram_webapp_url: str = ""
    telegram_webhook_secret: str = ""
    # 7 days: the Mini App works like a clock and may stay open for a long time (owner decision).
    telegram_init_data_max_age_seconds: int = 7 * 24 * 60 * 60

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def sqlalchemy_database_url(self) -> str:
        if self.database_url.startswith("postgresql://"):
            return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return self.database_url

    model_config = {
        # MARKETFLOW_ENV_FILE lets tests run without reading backend/.env
        "env_file": os.getenv("MARKETFLOW_ENV_FILE", ".env"),
        "env_file_encoding": "utf-8",
    }


settings = Settings()
