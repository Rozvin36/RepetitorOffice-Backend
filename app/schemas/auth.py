from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    """Запрос на регистрацию"""
    email: EmailStr
    password: str = Field(min_length=6, max_length=50)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)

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
    group_colors: Optional[dict] = None
    is_active: bool

    class Config:
        from_attributes = True