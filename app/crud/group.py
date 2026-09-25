from asyncpg import UniqueViolationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from typing import List, Optional

from app.core.exceptions import GroupNameConflictError, GroupNotFoundError, StudentNotFoundError, GroupHasLessonsError
from app.crud.student import get_student
from app.models import Lesson
from app.models.group import Group
from app.models.student import Student


async def create_group(db, tutor_id, name, color=None) -> Group:
    group = Group(tutor_id=tutor_id, name=name, color=color)
    db.add(group)
    try:
        async with db.begin_nested():   # ← savepoint
            await db.flush()
    except IntegrityError as exc:
        if _is_unique_violation(exc, "uq_groups_tutor_name"):
            raise GroupNameConflictError() from exc
        raise
    await db.refresh(group)
    return group


def _is_unique_violation(exc: IntegrityError, constraint_name: str) -> bool:
    """Проверяет, что IntegrityError — это unique violation по конкретному constraint."""
    orig = getattr(exc, "orig", None)
    if orig is None:
        return False

    # asyncpg-исключение внутри SQLAlchemy-обёртки
    # orig.__cause__ — оригинальный asyncpg.UniqueViolationError
    inner = getattr(orig, "__cause__", None) or orig

    if not isinstance(inner, UniqueViolationError):
        return False

    return getattr(inner, "constraint_name", None) == constraint_name


async def add_student_to_group(db: AsyncSession, tutor_id: int, student_id: int, group_id: int) -> None:
    """Добавление ученика в группу"""
    group = await get_group(db, group_id, tutor_id)
    if not group:
        raise GroupNotFoundError()

    student = await get_student(db, student_id, tutor_id)
    if not student:
        raise StudentNotFoundError()

    if not any(g.id == group.id for g in student.groups):
        student.groups.append(group)
        await db.flush()



async def remove_student_from_group(db: AsyncSession, tutor_id: int, student_id: int, group_id: int) -> None:
    """Убрать ученика из группы"""
    group = await get_group(db, group_id, tutor_id)
    if not group:
        raise GroupNotFoundError()

    student = await get_student(db, student_id, tutor_id)
    if not student:
        raise StudentNotFoundError()

    new_groups = [g for g in student.groups if g.id != group.id]
    if len(new_groups) != len(student.groups):
        student.groups = new_groups
        await db.flush()


async def get_group(
    db: AsyncSession,
    group_id: int,
    tutor_id: int,
) -> Optional[Group]:
    """Получить группу по ID (только свою)."""
    result = await db.execute(
        select(Group).where(
            Group.id == group_id,
            Group.tutor_id == tutor_id,
        )
    )
    return result.scalar_one_or_none()


async def get_groups(
    db: AsyncSession,
    tutor_id: int,
) -> List[Group]:
    """Получить все группы репетитора."""
    result = await db.execute(
        select(Group)
        .where(Group.tutor_id == tutor_id)
        .order_by(Group.name)
    )
    return list(result.scalars().all())


async def update_group(db, tutor_id, group_id, name=None, color=None) -> Group:
    group = await get_group(db, group_id, tutor_id)
    if not group:
        raise GroupNotFoundError()

    if name is not None and name != group.name:
        group.name = name
    if color is not None:
        group.color = color

    try:
        async with db.begin_nested():
            await db.flush()
    except IntegrityError as exc:
        if _is_unique_violation(exc, "uq_groups_tutor_name"):
            raise GroupNameConflictError() from exc
        raise

    await db.refresh(group)
    return group


async def delete_group(
    db: AsyncSession,
    tutor_id: int,
    group_id: int,
) -> None:
    """Удалить группу. 404, если не найдена. 409, если есть занятия."""
    group = await get_group(db, group_id, tutor_id)
    if not group:
        raise GroupNotFoundError()

    lessons_count = await db.execute(
        select(func.count(Lesson.id)).where(Lesson.group_id == group_id)
    )
    if (lessons_count.scalar() or 0) > 0:
        raise GroupHasLessonsError()

    await db.delete(group)
    await db.flush()


async def get_students_by_group(db: AsyncSession, tutor_id: int, group_id: int) -> List[Student]:
    """Получить учеников в конкретной группе"""
    group = await get_group(db, group_id, tutor_id)
    if not group:
        raise GroupNotFoundError()

    result = await db.execute(
        select(Student).where(
            and_(
                Student.tutor_id == tutor_id,
                Student.groups.any(Group.id == group_id),
            )
        ).order_by(Student.last_name, Student.first_name)
    )
    return list(result.scalars().all())