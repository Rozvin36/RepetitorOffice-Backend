from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime


class StudentCreate(BaseModel):
    """Создание ученика"""
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    info: Optional[str] = Field(None, max_length=600)
    groups: List[str] = Field(default_factory=list)
    color: Optional[str] = Field(None, pattern="^#[0-9A-Fa-f]{6}$")

    @field_validator('first_name', 'last_name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Обрезаем пробелы и проверяем, что строка не пустая"""
        v = v.strip()
        if not v:
            raise ValueError('Поле не может быть пустым')
        return v

    @field_validator('groups')
    @classmethod
    def validate_groups(cls, groups: List[str]) -> List[str]:
        """Проверяем группы: убираем пустые, дубликаты, ограничиваем длину и количество"""
        if len(groups) > 10:
            raise ValueError('Максимум 10 групп')

        cleaned = []
        for group in groups:
            group = group.strip()
            if group:
                if len(group) > 100:
                    raise ValueError(f'Название группы "{group}" слишком длинное (максимум 100 символов)')
                if group not in cleaned:
                    cleaned.append(group)
        return cleaned


class StudentUpdate(BaseModel):
    """Обновление ученика (все поля опциональны)"""
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    info: Optional[str] = Field(None, max_length=600)
    groups: Optional[List[str]] = None
    color: Optional[str] = Field(None, pattern="^#[0-9A-Fa-f]{6}$")
    is_active: Optional[bool] = None

    @field_validator('first_name', 'last_name')
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        """Обрезаем пробелы и проверяем, что строка не пустая"""
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError('Поле не может быть пустым')
        return v

    @field_validator('groups')
    @classmethod
    def validate_groups(cls, groups: Optional[List[str]]) -> Optional[List[str]]:
        """Проверяем группы: убираем пустые, дубликаты, ограничиваем длину и количество"""
        if groups is not None:
            if len(groups) > 10:
                raise ValueError('Максимум 10 групп')

            cleaned = []
            for group in groups:
                group = group.strip()
                if group:
                    if len(group) > 100:
                        raise ValueError(f'Название группы "{group}" слишком длинное (максимум 100 символов)')
                    if group not in cleaned:
                        cleaned.append(group)
            return cleaned
        return groups


class StudentResponse(BaseModel):
    """Ответ с данными ученика"""
    id: int
    tutor_id: int
    first_name: str
    last_name: str
    info: Optional[str]
    groups: List[str]
    color: Optional[str] = Field(None, pattern="^#[0-9A-Fa-f]{6}$")
    balance: float = 0.0
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class StudentStatistics(BaseModel):
    """Статистика ученика"""
    student_id: int
    total_lessons: int
    paid_lessons: int
    unpaid_lessons: int
    total_paid: float
    total_debt: float
    future_income: float


class StudentStatisticsWithName(StudentStatistics):
    """Статистика ученика с именем (для списка)"""
    full_name: str
    is_active: bool