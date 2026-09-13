from pydantic import BaseModel, Field, model_validator
from typing import Optional
from datetime import datetime

from app.models.exam import ExamType
from app.core.constants import EGE_SUBJECTS, OGE_SUBJECTS, OGE_MAX_SCORES, EGE_MAX_SCORE


class ExamCreate(BaseModel):
    """Создание экзамена"""
    student_id: int
    lesson_id: Optional[int] = None

    exam_type: ExamType
    subject: str = Field(max_length=100)
    discipline: Optional[str] = Field(None, max_length=100)
    name: Optional[str] = Field(None, max_length=100)
    max_score: Optional[int] = Field(None, gt=0)
    score: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = Field(None, max_length=500)
    date: Optional[datetime] = None

    @model_validator(mode='after')
    def validate_exam(self):
        # Для ЕГЭ
        if self.exam_type == ExamType.EGE:
            if self.subject not in EGE_SUBJECTS:
                raise ValueError('Для ЕГЭ subject должен быть из списка')
            if self.name is not None:
                raise ValueError('Для ЕГЭ name должен быть null')
            if self.max_score is not None:
                raise ValueError('Для ЕГЭ max_score должен быть null')
            if self.score is not None and self.score > EGE_MAX_SCORE:
                raise ValueError(f'Для ЕГЭ score не может быть больше {EGE_MAX_SCORE}')

        # Для ОГЭ
        elif self.exam_type == ExamType.OGE:
            if self.subject not in OGE_SUBJECTS:
                raise ValueError('Для ОГЭ subject должен быть из списка')
            if self.name is not None:
                raise ValueError('Для ОГЭ name должен быть null')
            if self.max_score is not None:
                raise ValueError('Для ОГЭ max_score должен быть null')
            if self.score is not None:
                max_score = OGE_MAX_SCORES.get(self.subject)
                if max_score and self.score > max_score:
                    raise ValueError(f'Для ОГЭ {self.subject} score не может быть больше {max_score}')

        # Для custom
        elif self.exam_type == ExamType.CUSTOM:
            if not self.name:
                raise ValueError('Для custom экзамена name обязателен')
            if self.max_score is None:
                raise ValueError('Для custom экзамена max_score обязателен')
            if self.score is not None and self.score > self.max_score:
                raise ValueError('score не может быть больше max_score')

        return self


class ExamUpdate(BaseModel):
    """Обновление экзамена (все поля опциональны)"""
    lesson_id: Optional[int] = None
    exam_type: Optional[ExamType] = None
    subject: Optional[str] = Field(None, max_length=100)
    discipline: Optional[str] = Field(None, max_length=100)
    name: Optional[str] = Field(None, max_length=100)
    max_score: Optional[int] = Field(None, gt=0)
    score: Optional[int] = Field(None, ge=0)
    notes: Optional[str] = Field(None, max_length=500)
    date: Optional[datetime] = None


class ExamResponse(BaseModel):
    """Ответ с данными экзамена"""
    id: int
    tutor_id: int
    student_id: int
    lesson_id: Optional[int]
    exam_type: ExamType
    subject: str
    discipline: Optional[str]
    name: Optional[str]
    max_score: int
    score: Optional[int]
    date: datetime
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True