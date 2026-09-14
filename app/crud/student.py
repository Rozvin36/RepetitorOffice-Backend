from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional

from app.core.exceptions import StudentNotFoundError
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
) -> Student:
    """Обновить ученика (только переданные поля)"""
    student = await get_student(db, student_id, tutor_id)
    if not student:
        raise StudentNotFoundError()

    update_data = student_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(student, field, value)

    await db.commit()
    await db.refresh(student)
    return student


async def delete_student(db: AsyncSession, student_id: int, tutor_id: int):
    """Удалить ученика"""
    student = await get_student(db, student_id, tutor_id)
    if not student:
        raise StudentNotFoundError()

    await db.delete(student)
    await db.commit()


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


def _build_stats_query(tutor_id: int, student_id: Optional[int] = None):
    now = datetime.now(timezone.utc)

    stmt = (
        select(
            Student.id.label("student_id"),
            Student.first_name,
            Student.last_name,
            Student.is_active,
            func.count(Lesson.id).filter(
                Lesson.is_cancelled == False
            ).label("total_lessons"),
            func.count(Lesson.id).filter(
                and_(Lesson.is_paid == True, Lesson.is_cancelled == False)
            ).label("paid_lessons"),
            func.count(Lesson.id).filter(
                and_(Lesson.is_paid == False, Lesson.is_cancelled == False)
            ).label("unpaid_lessons"),
            func.coalesce(func.sum(Lesson.price).filter(
                and_(Lesson.is_paid == True, Lesson.is_cancelled == False)
            ), 0).label("total_paid"),
            func.coalesce(func.sum(Lesson.price).filter(
                and_(Lesson.is_paid == False, Lesson.is_cancelled == False,
                     Lesson.start_time < now)
            ), 0).label("total_debt"),
            func.coalesce(func.sum(Lesson.price).filter(
                and_(Lesson.is_paid == False, Lesson.is_cancelled == False,
                     Lesson.start_time >= now)
            ), 0).label("future_income"),
        )
        .outerjoin(Lesson, and_(
            Lesson.student_id == Student.id,
            Lesson.tutor_id == tutor_id,
        ))
        .where(Student.tutor_id == tutor_id)
        .group_by(Student.id)
        .order_by(Student.last_name, Student.first_name)
    )

    if student_id is not None:
        stmt = stmt.where(Student.id == student_id)

    return stmt


def _row_to_stats(row) -> dict:
    """Привести строку запроса к контракту статистики."""
    d = dict(row._mapping)
    d["full_name"] = f"{d['first_name']} {d['last_name']}"
    return d


async def get_students_statistics(
    db: AsyncSession,
    tutor_id: int,
    student_id: Optional[int] = None,
) -> List[dict]:
    stmt = _build_stats_query(tutor_id, student_id)
    result = await db.execute(stmt)
    return [_row_to_stats(row) for row in result.all()]


async def get_student_statistics(
    db: AsyncSession,
    student_id: int,
    tutor_id: int,
) -> Optional[dict]:
    """Статистика одного ученика. Контракт: как StudentStatistics + full_name + is_active."""
    rows = await get_students_statistics(db, tutor_id, student_id=student_id)
    return rows[0] if rows else None


async def get_all_students_statistics(
    db: AsyncSession,
    tutor_id: int,
) -> List[dict]:
    """Статистика всех учеников. Контракт: как StudentStatisticsWithName."""
    return await get_students_statistics(db, tutor_id)