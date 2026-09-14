from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import datetime
from typing import Optional

from app.core.exceptions import StudentNotFoundError, InsufficientFundsError
from app.crud.student import get_student
from app.crud.lesson import get_date_range

from app.models.lesson import Lesson


async def get_finance_summary(
        db: AsyncSession,
        tutor_id: int,
        period: Optional[str] = None,
        date: Optional[datetime] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
) -> dict:
    """Сводка по финансам"""

    conditions = [Lesson.tutor_id == tutor_id, Lesson.is_cancelled == False]

    # Фильтры по датам
    if period:
        current_date = date or datetime.now()
        date_range = get_date_range(period, current_date)
        if date_range:
            start, end = date_range
            conditions.append(Lesson.start_time >= start)
            conditions.append(Lesson.start_time < end)
    elif start_date and end_date:
        conditions.append(Lesson.start_time >= start_date)
        conditions.append(Lesson.start_time < end_date)
    elif start_date:
        conditions.append(Lesson.start_time >= start_date)
    elif end_date:
        conditions.append(Lesson.start_time < end_date)

    # Всего занятий
    total_result = await db.execute(
        select(func.count(Lesson.id)).where(and_(*conditions))
    )
    total_lessons = total_result.scalar() or 0

    # Оплаченные
    paid_result = await db.execute(
        select(func.count(Lesson.id)).where(
            and_(*conditions, Lesson.is_paid == True)
        )
    )
    paid_lessons = paid_result.scalar() or 0

    # Неоплаченные (все)
    unpaid_result = await db.execute(
        select(func.count(Lesson.id)).where(
            and_(*conditions, Lesson.is_paid == False)
        )
    )
    unpaid_lessons = unpaid_result.scalar() or 0

    # Доход (оплаченные)
    income_result = await db.execute(
        select(func.sum(Lesson.price)).where(
            and_(*conditions, Lesson.is_paid == True)
        )
    )
    total_income = float(income_result.scalar() or 0)

    # Долг (прошедшие неоплаченные)
    debt_result = await db.execute(
        select(func.sum(Lesson.price)).where(
            and_(
                *conditions,
                Lesson.is_paid == False,
                Lesson.start_time < datetime.now()
            )
        )
    )
    total_debt = float(debt_result.scalar() or 0)

    # Будущие поступления (будущие неоплаченные)
    future_income_result = await db.execute(
        select(func.sum(Lesson.price)).where(
            and_(
                *conditions,
                Lesson.is_paid == False,
                Lesson.start_time >= datetime.now()
            )
        )
    )
    future_income = float(future_income_result.scalar() or 0)

    return {
        "total_income": total_income,
        "total_debt": total_debt,
        "future_income": future_income,
        "paid_lessons": paid_lessons,
        "unpaid_lessons": unpaid_lessons,
        "total_lessons": total_lessons
    }


async def get_lessons_by_payment_status(
        db: AsyncSession,
        tutor_id: int,
        status: str = "all",
        skip: int = 0,
        limit: int = 100,
        period: Optional[str] = None,
        date: Optional[datetime] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
) -> dict:
    """Занятия по статусу оплаты"""

    conditions = [Lesson.tutor_id == tutor_id, Lesson.is_cancelled == False]

    # Фильтр по статусу оплаты
    if status == "paid":
        conditions.append(Lesson.is_paid == True)
    elif status == "unpaid":
        conditions.append(Lesson.is_paid == False)
    # status == "all" - без фильтра

    # Фильтры по датам
    if period:
        current_date = date or datetime.now()
        date_range = get_date_range(period, current_date)
        if date_range:
            start, end = date_range
            conditions.append(Lesson.start_time >= start)
            conditions.append(Lesson.start_time < end)
    elif start_date and end_date:
        conditions.append(Lesson.start_time >= start_date)
        conditions.append(Lesson.start_time < end_date)
    elif start_date:
        conditions.append(Lesson.start_time >= start_date)
    elif end_date:
        conditions.append(Lesson.start_time < end_date)

    # Получаем занятия
    result = await db.execute(
        select(Lesson)
        .where(and_(*conditions))
        .order_by(Lesson.start_time.desc())
        .offset(skip)
        .limit(limit)
    )
    lessons = result.scalars().all()

    # Общее количество
    count_result = await db.execute(
        select(func.count(Lesson.id)).where(and_(*conditions))
    )
    total_count = count_result.scalar() or 0

    # Общая сумма
    amount_result = await db.execute(
        select(func.sum(Lesson.price)).where(and_(*conditions))
    )
    total_amount = float(amount_result.scalar() or 0)

    return {
        "total_count": total_count,
        "total_amount": total_amount,
        "lessons": lessons
    }


async def auto_pay_overdue_lessons(db: AsyncSession, student_id: int, tutor_id: int) -> list[dict]:
    """Автоматически оплатить просроченные занятия с баланса. Возвращает список оплаченных занятий."""
    student = await get_student(db, student_id, tutor_id)
    if not student or student.balance <= 0:
        return []

    # Получаем неоплаченные прошедшие занятия (старые первые)
    result = await db.execute(
        select(Lesson).where(
            and_(
                Lesson.student_id == student_id,
                Lesson.tutor_id == tutor_id,
                Lesson.is_paid == False,
                Lesson.is_cancelled == False,
                Lesson.start_time < datetime.now()
            )
        ).order_by(Lesson.start_time.asc())
    )
    unpaid_lessons = result.scalars().all()

    auto_paid = []
    for lesson in unpaid_lessons:
        if student.balance >= lesson.price:
            student.balance -= lesson.price
            lesson.is_paid = True
            auto_paid.append({
                "lesson_id": lesson.id,
                "start_time": lesson.start_time,
                "price": lesson.price
            })
        else:
            break

    if auto_paid:
        await db.commit()
        await db.refresh(student)

    return auto_paid


async def update_balance(db: AsyncSession, student_id: int, tutor_id: int, amount: float) -> dict:
    """Пополнение/списание баланса с автооплатой долгов

    TODO: Решить проблему двух коммитов
    """
    student = await get_student(db, student_id, tutor_id)
    if not student:
        raise StudentNotFoundError()

    if amount < 0 and student.balance + amount < 0:
        raise InsufficientFundsError()
    student.balance += amount

    # Автооплата долгов при пополнении
    auto_paid_lessons = []
    if amount > 0:
        auto_paid_lessons = await auto_pay_overdue_lessons(db, student_id, tutor_id)
    await db.commit()
    await db.refresh(student)

    return {
        "student_id": student.id,
        "student_fullname": f"{student.first_name} {student.last_name}",
        "balance": student.balance,
        "operation": "topup" if amount > 0 else "withdraw",
        "auto_paid_count": len(auto_paid_lessons),
        "auto_paid_lessons": auto_paid_lessons,
        "total_auto_paid": sum(l["price"] for l in auto_paid_lessons)
    }