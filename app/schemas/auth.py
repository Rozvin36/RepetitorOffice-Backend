from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict


class RegisterRequest(BaseModel):
    """Запрос на регистрацию"""
    email: EmailStr
    password: str = Field(min_length=6, max_length=50)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    privacy_consent: bool = Field(
        ...,
        description="Согласие на обработку персональных данных"
    )

    @field_validator('privacy_consent')
    @classmethod
    def validate_privacy_consent(cls, v: bool) -> bool:
        if not v:
            raise ValueError('Необходимо согласие на обработку персональных данных')
        return v

    @field_validator('first_name', 'last_name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Обрезаем пробелы и проверяем, что строка не пустая"""
        v = v.strip()
        if not v:
            raise ValueError('Поле не может быть пустым')
        return v


class LoginRequest(BaseModel):
    """Запрос на вход"""
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Ответ с токеном"""
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    """Информация о пользователе"""
    id: int
    email: str
    first_name: str
    last_name: str
    is_active: bool
    privacy_consent_at: datetime
    privacy_policy_version: str

    model_config = ConfigDict(from_attributes=True)