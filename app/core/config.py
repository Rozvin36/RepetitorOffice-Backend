from pydantic import model_validator, field_validator
from pydantic_settings import BaseSettings
from typing import Optional, List


class Settings(BaseSettings):
    PROJECT_NAME: str = "Репетитор.Центр"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    # Postgres — для сборки DATABASE_URL
    POSTGRES_USER: Optional[str] = None
    POSTGRES_PASSWORD: Optional[str] = None
    POSTGRES_DB: Optional[str] = None

    # Собирается автоматически, если не задан явно
    DATABASE_URL: Optional[str] = None

    # JWT
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Yookassa
    YOOKASSA_SHOP_ID: Optional[str] = None
    YOOKASSA_SECRET_KEY: Optional[str] = None

    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalize_db_url(cls, v):
        if not v:
            return v
        # postgresql://... → postgresql+asyncpg://...
        # postgres://...    → postgresql+asyncpg://...
        if v.startswith("postgresql+asyncpg://"):
            return v
        if v.startswith("postgresql://"):
            return "postgresql+asyncpg://" + v[len("postgresql://"):]
        if v.startswith("postgres://"):
            return "postgresql+asyncpg://" + v[len("postgres://"):]
        return v

    @model_validator(mode="after")
    def build_database_url(self):
        # если URL всё ещё пуст — собираем из POSTGRES_*
        if not self.DATABASE_URL:
            if not (self.POSTGRES_USER and self.POSTGRES_PASSWORD and self.POSTGRES_DB):
                raise ValueError("Either DATABASE_URL or POSTGRES_* must be set")
            self.DATABASE_URL = (
                f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@localhost:5433/{self.POSTGRES_DB}"
            )
        return self

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"

settings = Settings()