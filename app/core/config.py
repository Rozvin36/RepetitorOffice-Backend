from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Название проекта
    PROJECT_NAME: str = "Репетитор.Центр"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    # Настройки БД
    DATABASE_URL: str = "postgresql://repetitor:repetitor_password@localhost:5432/repetitor_db"

    # Секретный ключ для JWT
    SECRET_KEY: str = "your-secret-key-here"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Настройки Telegram
    TELEGRAM_BOT_TOKEN: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()