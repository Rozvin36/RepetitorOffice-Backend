from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List
from datetime import datetime


class LessonCreate(BaseModel):
    """Создание занятия"""
    student_id: Optional[int] = None
    group_name: Optional[str] = Field(None, max_length=100)
    start_time: datetime
    end_time: Optional[datetime] = None
    discipline: Optional[str] = Field(None, max_length=100)
    topic: Optional[str] = Field(None, max_length=100)
    homework: Optional[str] = Field(None, max_length=300)
    score: Optional[str] = Field(None, max_length=50)
    price: float = Field(0.0, ge=0)

    @model_validator(mode='after')
    def validate_target(self):
        """Проверяем, что указано ровно одно из: student_id или group_name"""
        if not self.student_id and not self.group_name:
            raise ValueError('Должен быть указан student_id или group_name')
        if self.student_id and self.group_name:
            raise ValueError('Нельзя указать одновременно student_id и group_name')
        return self

    @field_validator('group_name')
    @classmethod
    def validate_group_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError('Название группы не может быть пустым')
        return v

    @field_validator('discipline', 'topic', 'homework', 'score')
    @classmethod
    def validate_optional_strings(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator('end_time')
    @classmethod
    def validate_time(cls, end_time: Optional[datetime], info) -> Optional[datetime]:
        if end_time and end_time <= info.data['start_time']:
            raise ValueError('Время окончания должно быть позже начала')
        return end_time


class LessonUpdate(BaseModel):
    """Обновление занятия (все поля опциональны)"""
    student_id: Optional[int] = None
    group_name: Optional[str] = Field(None, max_length=100)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    is_cancelled: Optional[bool] = None
    is_paid: Optional[bool] = None
    discipline: Optional[str] = Field(None, max_length=100)
    topic: Optional[str] = Field(None, max_length=100)
    homework: Optional[str] = Field(None, max_length=300)
    score: Optional[str] = Field(None, max_length=50)
    price: Optional[float] = Field(None, ge=0)

    @model_validator(mode='after')
    def validate_target(self):
        """Проверяем, что не указаны оба поля одновременно"""
        if self.student_id and self.group_name:
            raise ValueError('Нельзя указать одновременно student_id и group_name')
        return self

    @field_validator('group_name')
    @classmethod
    def validate_group_name(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                raise ValueError('Название группы не может быть пустым')
        return v

    @field_validator('discipline', 'topic', 'homework', 'score')
    @classmethod
    def validate_optional_strings(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator('end_time')
    @classmethod
    def validate_time(cls, end_time: Optional[datetime], info) -> Optional[datetime]:
        start_time = info.data.get('start_time')
        if end_time and start_time and end_time <= start_time:
            raise ValueError('Время окончания должно быть позже начала')
        return end_time


class LessonResponse(BaseModel):
    """Ответ с данными занятия"""
    id: int
    tutor_id: int
    student_id: Optional[int]
    group_name: Optional[str]
    start_time: datetime
    end_time: Optional[datetime]
    is_cancelled: bool
    is_paid: bool
    discipline: Optional[str]
    topic: Optional[str]
    homework: Optional[str]
    score: Optional[str]
    price: float
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class LessonStatistics(BaseModel):
    """Статистика по занятиям"""
    total_lessons: int
    cancelled_lessons: int
    paid_lessons: int
    unpaid_lessons: int
    total_income: float
    total_debt: float


class LessonBatchCreate(BaseModel):
    """Создание нескольких занятий"""
    lessons: List[LessonCreate]

# schemas/lesson.py
class LessonBatchDelete(BaseModel):
    """Удаление нескольких занятий"""
    lesson_ids: List[int]
    delete_mode: str = "single"  # single, all_student, future_weekday, future_weekday_time