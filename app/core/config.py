from pydantic_settings import BaseSettings
from typing import Optional, List


class Settings(BaseSettings):
    # Название проекта
    PROJECT_NAME: str = "Репетитор.Центр"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    # Настройки БД
    DATABASE_URL: str = "postgresql+asyncpg://repetitor:repetitor_password@localhost:5432/repetitor_db"

    # Секретный ключ для JWT
    SECRET_KEY: str = "your-secret-key-here"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # CORS - адреса фронтенда, которым разрешено обращаться к API
    CORS_ORIGINS: List[str] = ["*"]

    # Настройки Telegram
    TELEGRAM_BOT_TOKEN: Optional[str] = None


    class Config:
        env_file = ".env"
        case_sensitive = True

    '''@property
    def cors_origins_list(self) -> list[str]:
        """Преобразует строку в список для FastAPI"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]
'''
settings = Settings()