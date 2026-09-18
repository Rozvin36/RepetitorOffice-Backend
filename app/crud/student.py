from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import List, Optional

from sqlalchemy.orm import selectinload

from app.core.exceptions import StudentNotFoundError, GroupNotFoundError
from app.models.group import Group
from app.models.student import Student
from app.models.lesson import Lesson

from app.schemas.student import StudentCreate, StudentUpdate


async def _get_groups_by_ids(
    db: AsyncSession,
    group_ids: List[int],
    tutor_id: int,
) -> List[Group]:
    """Загрузить группы по id (только принадлежащие репетитору)."""
    if not group_ids:
        return []
    result = await db.execute(
        select(Group).where(
            Group.tutor_id == tutor_id,
            Group.id.in_(group_ids),
        )
    )
    return list(result.scalars().all())


async def get_student(db: AsyncSession, student_id: int, tutor_id: int) -> Optional[Student]:
    """Получить ученика по ID (только своего)"""
    result = await db.execute(
        select(Student)
        .options(selectinload(Student.groups))
        .where(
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
        group_id: Optional[int] = None,
) -> List[Student]:
    """Получить список учеников репетитора с фильтрами"""
    query = (
        select(Student)
        .options(selectinload(Student.groups))
        .where(Student.tutor_id == tutor_id)
    )

    if is_active is not None:
        query = query.where(Student.is_active == is_active)

    if group_id is not None:
        query = query.where(Student.groups.any(Group.id == group_id))

    query = query.offset(skip).limit(limit).order_by(Student.last_name, Student.first_name)

    result = await db.execute(query)
    return list(result.scalars().all())


async def create_student(db: AsyncSession, student_data: StudentCreate, tutor_id: int) -> Student:
    """Создать ученика"""
    student = Student(
        tutor_id=tutor_id,
        first_name=student_data.first_name,
        last_name=student_data.last_name,
        info=student_data.info,
        color=student_data.color
    )

    if student_data.group_ids:
        groups = await _get_groups_by_ids(db, student_data.group_ids, tutor_id)
        if len(groups) != len(set(student_data.group_ids)):
            raise GroupNotFoundError()
        student.groups = groups

    db.add(student)
    await db.flush()
    return await get_student(db, student.id, tutor_id)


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
    group_ids = update_data.pop("group_ids", None)

    for field, value in update_data.items():
        setattr(student, field, value)

    if group_ids is not None:
        groups = await _get_groups_by_ids(db, group_ids, tutor_id)
        if len(groups) != len(set(group_ids)):
            raise GroupNotFoundError()
        student.groups = groups

    await db.flush()
    return await get_student(db, student.id, tutor_id)


async def delete_student(db: AsyncSession, student_id: int, tutor_id: int):
    """Удалить ученика"""
    student = await get_student(db, student_id, tutor_id)
    if not student:
        raise StudentNotFoundError()

    await db.delete(student)
    await db.flush()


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
        raise StudentNotFoundError()

    query = (
        select(Lesson)
        .options(selectinload(Lesson.group))
        .where(
            and_(
                Lesson.student_id == student_id,
                Lesson.tutor_id == tutor_id
            )
        )
    )

    if not include_cancelled:
        query = query.where(Lesson.is_cancelled == False)

    query = query.order_by(Lesson.start_time.desc()).offset(skip).limit(limit)

    result = await db.execute(query)
    return list(result.scalars().all())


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