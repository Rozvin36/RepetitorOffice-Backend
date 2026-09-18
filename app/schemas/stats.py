from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

from app.schemas.shorts import GroupShort


class StatsStudentInfo(BaseModel):
    """Информация об ученике"""
    id: int
    full_name: str
    groups: List[GroupShort] = []
    balance: float
    is_active: bool


class StatsOverall(BaseModel):
    """Общая успеваемость"""
    total_lessons: int
    completed_lessons: int
    cancelled_lessons: int
    average_score: Optional[float] = None  # null если нет оценок
    homework_completion_rate: Optional[float] = None  # null если нет ДЗ
    first_lesson_date: Optional[datetime] = None
    last_lesson_date: Optional[datetime] = None


class HomeworkByMonth(BaseModel):
    """Статистика ДЗ по месяцам"""
    month: str  # "2026-01"
    completion_rate: float


class StatsHomework(BaseModel):
    """Статистика по домашним заданиям"""
    assigned: int  # всего занятий с ДЗ
    completed: int  # percent = 100
    partial: int  # 0 < percent < 100
    not_done: int  # percent = 0
    average_percent: Optional[float] = None
    by_month: List[HomeworkByMonth] = []


class ScoreByTopic(BaseModel):
    """Средний балл по теме"""
    topic: str
    average: float
    count: int


class ScoreByDiscipline(BaseModel):
    """Средний балл по дисциплине"""
    discipline: str
    average: float
    count: int


class ScoreOverTime(BaseModel):
    """Оценка по дате (для графика)"""
    date: datetime
    score: int  # 1-5
    topic: Optional[str] = None


class StatsScores(BaseModel):
    """Статистика по оценкам"""
    distribution: Dict[str, int] = {}  # {"5": 10, "4": 5, ...}
    by_topic: List[ScoreByTopic] = []
    by_discipline: List[ScoreByDiscipline] = []
    over_time: List[ScoreOverTime] = []


class ExamInfo(BaseModel):
    """Информация об экзамене"""
    id: int
    exam_type: str  # "егэ" | "огэ" | "другое"
    subject: str
    discipline: Optional[str]
    name: Optional[str]
    score: Optional[int]
    max_score: int
    percent: Optional[float]  # score / max_score * 100
    date: datetime
    notes: Optional[str]

    class Config:
        from_attributes = True


class StudentStatsResponse(BaseModel):
    """Полная статистика ученика"""
    student: StatsStudentInfo
    overall: StatsOverall
    homework: StatsHomework
    scores: StatsScores
    exams: List[ExamInfo] = []