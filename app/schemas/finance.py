from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class FinanceSummary(BaseModel):
    """Сводка по финансам"""
    total_income: float
    total_debt: float
    future_income: float  # ← ДОБАВИТЬ
    paid_lessons: int
    unpaid_lessons: int
    total_lessons: int

class LessonPaymentInfo(BaseModel):
    """Информация о занятии для финансов"""
    id: int
    student_id: Optional[int]
    group_name: Optional[str]
    start_time: datetime
    price: float
    discipline: Optional[str]
    topic: Optional[str]
    is_cancelled: bool

    class Config:
        from_attributes = True

class LessonsPaymentResponse(BaseModel):
    """Список занятий с финансовой информацией"""
    total_count: int
    total_amount: float
    lessons: List[LessonPaymentInfo]

class BalanceOperation(BaseModel):
    """Операция с балансом ученика"""
    amount: float = Field(
        ...,
        description="Положительное число - пополнение, отрицательное - списание"
    )

class AutoPaidLesson(BaseModel):
    """Автоматически оплаченное занятие"""
    lesson_id: int
    start_time: datetime
    price: float

class BalanceResponse(BaseModel):
    """Ответ по операции с балансом"""
    student_id: int
    student_fullname: str
    balance: float
    operation: str  # "topup" | "withdraw"
    auto_paid_count: int = 0
    auto_paid_lessons: List[AutoPaidLesson] = []
    total_auto_paid: float = 0