from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional

from app.models.student import Student
from app.models.lesson import Lesson

from app.schemas.student import StudentCreate, StudentUpdate


async def get_student(db: AsyncSession, student_id: int, tutor_id: int) -> Optional[Student]:
    """Получить ученика по ID (только своего)"""
    result = await db.execute(
        select(Student).where(
            and_(
                Student.id == student_id,
                Student.tutor_id == tutor_id
            )
        )
    )
    return result.scalar_one_or_none()


async def get_students(
        db: AsyncSession,
        tutor_id: int,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        group: Optional[str] = None
) -> List[Student]:
    """Получить список учеников репетитора с фильтрами"""
    query = select(Student).where(Student.tutor_id == tutor_id)

    if is_active is not None:
        query = query.where(Student.is_active == is_active)

    if group:
        query = query.where(Student.groups.any(group))  # PostgreSQL ARRAY

    query = query.offset(skip).limit(limit).order_by(Student.last_name, Student.first_name)

    result = await db.execute(query)
    return result.scalars().all()


async def create_student(db: AsyncSession, student_data: StudentCreate, tutor_id: int) -> Student:
    """Создать ученика"""
    student = Student(
        tutor_id=tutor_id,
        first_name=student_data.first_name,
        last_name=student_data.last_name,
        info=student_data.info,
        groups=student_data.groups,
        color=student_data.color
    )
    db.add(student)
    await db.commit()
    await db.refresh(student)
    return student


async def update_student(
        db: AsyncSession,
        student_id: int,
        tutor_id: int,
        student_update: StudentUpdate
) -> Optional[Student]:
    """Обновить ученика (только переданные поля)"""
    student = await get_student(db, student_id, tutor_id)
    if not student:
        return None

    update_data = student_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(student, field, value)

    await db.commit()
    await db.refresh(student)
    return student


async def delete_student(db: AsyncSession, student_id: int, tutor_id: int) -> bool:
    """Удалить ученика (возвращает True если удален)"""
    student = await get_student(db, student_id, tutor_id)
    if not student:
        return False

    await db.delete(student)
    await db.commit()
    return True


async def get_student_lessons(
        db: AsyncSession,
        student_id: int,
        tutor_id: int,
        skip: int = 0,
        limit: int = 100,
        include_cancelled: bool = True
) -> List[Lesson]:
    """Получить занятия ученика"""
    # Проверяем, что ученик принадлежит репетитору
    student = await get_student(db, student_id, tutor_id)
    if not student:
        return []

    query = select(Lesson).where(
        and_(
            Lesson.student_id == student_id,
            Lesson.tutor_id == tutor_id
        )
    )

    if not include_cancelled:
        query = query.where(Lesson.is_cancelled == False)

    query = query.order_by(Lesson.start_time.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    return result.scalars().all()


async def get_student_statistics(db: AsyncSession, student_id: int, tutor_id: int) -> Optional[dict]:
    """Получить статистику ученика"""
    student = await get_student(db, student_id, tutor_id)
    if not student:
        return None

    # Общее количество занятий (без отмененных)
    total_result = await db.execute(
        select(func.count(Lesson.id)).where(
            and_(
                Lesson.student_id == student_id,
                Lesson.tutor_id == tutor_id,
                Lesson.is_cancelled == False
            )
        )
    )
    total_lessons = total_result.scalar() or 0

    # Оплаченные занятия (без отмененных)
    paid_result = await db.execute(
        select(func.count(Lesson.id)).where(
            and_(
                Lesson.student_id == student_id,
                Lesson.tutor_id == tutor_id,
                Lesson.is_paid == True,
                Lesson.is_cancelled == False
            )
        )
    )
    paid_lessons = paid_result.scalar() or 0

    # Неоплаченные занятия (все, без отмененных)
    unpaid_result = await db.execute(
        select(func.count(Lesson.id)).where(
            and_(
                Lesson.student_id == student_id,
                Lesson.tutor_id == tutor_id,
                Lesson.is_paid == False,
                Lesson.is_cancelled == False
            )
        )
    )
    unpaid_lessons = unpaid_result.scalar() or 0

    # Сумма оплат
    total_paid_result = await db.execute(
        select(func.sum(Lesson.price)).where(
            and_(
                Lesson.student_id == student_id,
                Lesson.tutor_id == tutor_id,
                Lesson.is_paid == True,
                Lesson.is_cancelled == False
            )
        )
    )
    total_paid = float(total_paid_result.scalar() or 0)

    # Долг (прошедшие неоплаченные)
    total_debt_result = await db.execute(
        select(func.sum(Lesson.price)).where(
            and_(
                Lesson.student_id == student_id,
                Lesson.tutor_id == tutor_id,
                Lesson.is_paid == False,
                Lesson.is_cancelled == False,
                Lesson.start_time < datetime.now()
            )
        )
    )
    total_debt = float(total_debt_result.scalar() or 0)

    # Будущие поступления (будущие неоплаченные)
    future_income_result = await db.execute(
        select(func.sum(Lesson.price)).where(
            and_(
                Lesson.student_id == student_id,
                Lesson.tutor_id == tutor_id,
                Lesson.is_paid == False,
                Lesson.is_cancelled == False,
                Lesson.start_time >= datetime.now()
            )
        )
    )
    future_income = float(future_income_result.scalar() or 0)

    return {
        "student_id": student_id,
        "total_lessons": total_lessons,
        "paid_lessons": paid_lessons,
        "unpaid_lessons": unpaid_lessons,
        "total_paid": total_paid,
        "total_debt": total_debt,
        "future_income": future_income
    }


async def get_all_students_statistics(db: AsyncSession, tutor_id: int) -> List[dict]:
    """Получить статистику всех учеников репетитора"""
    students = await get_students(db, tutor_id, limit=1000)

    statistics = []
    for student in students:
        stats = await get_student_statistics(db, student.id, tutor_id)
        if stats:
            stats["full_name"] = f"{student.first_name} {student.last_name}"
            stats["is_active"] = student.is_active
            statistics.append(stats)

    return statistics