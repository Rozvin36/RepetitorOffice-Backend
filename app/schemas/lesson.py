from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List, Dict, Literal
from datetime import datetime

from app.models.lesson import ScoreType
from app.schemas.shorts import GroupShort


class LessonCreate(BaseModel):
    """Создание занятия"""
    student_id: Optional[int] = None
    group_id: Optional[int] = None
    start_time: datetime
    end_time: Optional[datetime] = None
    discipline: Optional[str] = Field(None, max_length=100)
    topic: Optional[str] = Field(None, max_length=100)
    homework: Optional[str] = Field(None, max_length=300)
    homework_progress: Optional[Dict[str, int]] = Field(default_factory=dict)
    score: Optional[Dict[str, ScoreType]] = Field(default_factory=dict)
    price: float = Field(0.0, ge=0)

    @model_validator(mode='after')
    def validate_target(self):
        if not self.student_id and not self.group_id:
            raise ValueError('Должен быть указан student_id или group_id')
        if self.student_id and self.group_id:
            raise ValueError('Нельзя указать одновременно student_id и group_id')
        return self

    @field_validator('discipline', 'topic', 'homework')
    @classmethod
    def validate_optional_strings(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator('homework_progress')
    @classmethod
    def validate_homework_progress(cls, v: Optional[Dict[str, int]]) -> Dict[str, int]:
        if v:
            for student_id, percent in v.items():
                if not isinstance(percent, int) or percent < 0 or percent > 100:
                    raise ValueError(f'homework_progress для {student_id} должен быть от 0 до 100')
        return v or {}

    @model_validator(mode='after')
    def validate_time(self):
        if self.end_time and self.end_time <= self.start_time:
            raise ValueError('Время окончания должно быть позже начала')
        return self


class LessonUpdate(BaseModel):
    """Обновление занятия (все поля опциональны)"""
    student_id: Optional[int] = None
    group_id: Optional[int] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    is_cancelled: Optional[bool] = None
    is_paid: Optional[bool] = None
    discipline: Optional[str] = Field(None, max_length=100)
    topic: Optional[str] = Field(None, max_length=100)
    homework: Optional[str] = Field(None, max_length=300)
    homework_progress: Optional[Dict[str, int]] = None
    score: Optional[Dict[str, ScoreType]] = None
    price: Optional[float] = Field(None, ge=0)

    @model_validator(mode='after')
    def validate_target(self):
        if self.student_id and self.group_id:
            raise ValueError('Нельзя указать одновременно student_id и group_id')
        if (
                "student_id" in self.model_fields_set or
                "group_id" in self.model_fields_set
        ) and self.student_id is None and self.group_id is None:
            raise ValueError('Нельзя обнулить цель занятия')
        return self

    @field_validator('discipline', 'topic', 'homework')
    @classmethod
    def validate_optional_strings(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if not v:
                return None
        return v

    @field_validator('homework_progress')
    @classmethod
    def validate_homework_progress(cls, v: Optional[Dict[str, int]]) -> Optional[Dict[str, int]]:
        if v is not None:
            for student_id, percent in v.items():
                if not isinstance(percent, int) or percent < 0 or percent > 100:
                    raise ValueError(f'homework_progress для {student_id} должен быть от 0 до 100')
        return v

    @model_validator(mode='after')
    def validate_time(self):
        if self.end_time and self.start_time and self.end_time <= self.start_time:
            raise ValueError('Время окончания должно быть позже начала')
        return self


class LessonResponse(BaseModel):
    """Ответ с данными занятия"""
    id: int
    tutor_id: int
    student_id: Optional[int]
    group: Optional[GroupShort] = None
    start_time: datetime
    end_time: Optional[datetime]
    is_cancelled: bool
    is_paid: bool
    discipline: Optional[str]
    topic: Optional[str]
    homework: Optional[str]
    homework_progress: Optional[Dict[str, int]] = None
    score: Optional[Dict[str, ScoreType]] = None
    price: float
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class LessonStatistics(BaseModel):
    total_lessons: int
    cancelled_lessons: int
    paid_lessons: int
    unpaid_lessons: int
    total_income: float
    total_debt: float


class BatchError(BaseModel):
    index: int
    detail: str


class LessonBatchCreateResponse(BaseModel):
    created: List[LessonResponse]
    errors: List[BatchError]


class LessonBatchDelete(BaseModel):
    lesson_ids: List[int]
    delete_mode: Literal["single", "future_all", "future_weekday", "future_weekday_time"] = "single"