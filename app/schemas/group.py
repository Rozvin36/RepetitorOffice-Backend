from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from app.schemas.student import StudentResponse


class GroupCreate(BaseModel):
    """Создание группы"""
    name: str = Field(min_length=1, max_length=100)
    color: Optional[str] = Field(None, pattern="^#[0-9A-Fa-f]{6}$")

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError('Название группы не может быть пустым')
        return v


class GroupUpdate(BaseModel):
    """Обновление группы (переименование или смена цвета)"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    color: Optional[str] = Field(None, pattern="^#[0-9A-Fa-f]{6}$")

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError('Название группы не может быть пустым')
        return v


class GroupResponse(BaseModel):
    """Информация о группе"""
    name: str
    color: Optional[str]
    students_count: int = 0


class GroupListResponse(BaseModel):
    """Список групп"""
    groups: List[GroupResponse]


class GroupStudentsResponse(BaseModel):
    """Ученики в группе"""
    group_name: str
    students: List[StudentResponse]
    total: int


class StudentToGroupRequest(BaseModel):
    """Добавление/удаление ученика из группы"""
    student_id: int